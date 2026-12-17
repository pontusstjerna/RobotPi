"""Decoding the battery monitor, with a pretend I2C bus."""

from __future__ import annotations

import sys
import types

import pytest
from tiny_http_streamer.config import Config as StreamConfig

from microcat import battery
from microcat.battery import BatteryError, FakeBattery, Ina219, percent_of, reading_from
from microcat.config import Settings
from microcat.system import parse_wifi_signal


def bus_register(volts: float) -> int:
    """The bus voltage register for a voltage: 4 mV per bit, above three status bits."""
    return (round(volts / 0.004) << 3) | 0b010  # with "conversion ready" set


def shunt_register(milliamps: float, shunt_ohms: float = 0.01) -> int:
    """The shunt voltage register for a current: 10 uV per bit, two's complement."""
    return round(milliamps * shunt_ohms / 0.01) & 0xFFFF


def test_percent_follows_the_cell_curve() -> None:
    assert percent_of(4.2) == 100
    assert percent_of(4.35) == 100
    assert percent_of(3.84) == 50
    assert percent_of(3.83) == 48  # between two points of the curve
    assert percent_of(3.27) == 0
    assert percent_of(2.5) == 0
    assert [percent_of(v / 100) for v in range(320, 425)] == sorted(
        percent_of(v / 100) for v in range(320, 425)
    )


def test_a_discharging_battery() -> None:
    reading = reading_from(bus_register(3.9), shunt_register(-182), 0.01)
    assert reading.voltage == 3.9
    assert reading.current_ma == -182
    assert reading.shunt_mv == -1.82
    assert reading.power_w == pytest.approx(0.71, abs=0.001)
    assert reading.percent == percent_of(3.9)
    assert not reading.charging and not reading.docked


def test_a_charging_battery() -> None:
    reading = reading_from(bus_register(4.1), shunt_register(450), 0.01)
    assert reading.current_ma == 450
    assert reading.charging and reading.docked


def test_a_full_battery_on_the_dock_is_docked_but_not_charging() -> None:
    reading = reading_from(bus_register(4.18), shunt_register(3), 0.01)
    assert not reading.charging and reading.docked


def test_the_shunt_value_scales_the_current() -> None:
    assert reading_from(bus_register(3.9), shunt_register(-200, 0.1), 0.1).current_ma == -200


def test_a_reading_is_plain_data_for_the_status_report() -> None:
    assert set(reading_from(bus_register(3.9), 0, 0.01).as_dict()) == {
        "voltage", "percent", "charging", "docked", "current_ma", "power_w", "shunt_mv",
    }  # fmt: skip


class PretendBus:
    """Stands in for smbus2.SMBus with one INA219 on it."""

    registers: dict[int, int]
    written: list[tuple[int, int, list[int]]]
    broken: bool
    closed: bool

    def __init__(self, number: int) -> None:
        self.number = number
        self.registers = {
            battery.REG_BUS_VOLTAGE: bus_register(3.76),
            battery.REG_SHUNT_VOLTAGE: shunt_register(-250),
        }
        self.written = []
        self.broken = False
        self.closed = False

    def write_i2c_block_data(self, address: int, register: int, data: list[int]) -> None:
        self.written.append((address, register, data))

    def read_i2c_block_data(self, address: int, register: int, length: int) -> list[int]:
        if self.broken:
            raise OSError(121, "Remote I/O error")
        value = self.registers[register]
        return [value >> 8, value & 0xFF]

    def close(self) -> None:
        self.closed = True


def test_the_monitor_is_configured_and_read_over_i2c(monkeypatch: pytest.MonkeyPatch) -> None:
    buses: list[PretendBus] = []

    def open_bus(number: int) -> PretendBus:
        buses.append(PretendBus(number))
        return buses[-1]

    monkeypatch.setitem(sys.modules, "smbus2", types.SimpleNamespace(SMBus=open_bus))
    monitor = Ina219(Settings(stream=StreamConfig(secret="s" * 48), i2c_bus=1, battery_address=0x43))

    reading = monitor.read()
    assert (reading.voltage, reading.current_ma) == (3.76, -250)
    assert buses[0].number == 1
    assert buses[0].written == [(0x43, battery.REG_CONFIG, [0x0E, 0xEF])]
    monitor.read()
    assert len(buses) == 1  # opened and configured once

    buses[0].broken = True
    with pytest.raises(BatteryError, match="0x43"):
        monitor.read()
    assert buses[0].closed
    assert monitor.read().voltage == 3.76  # recovers by starting over
    assert len(buses) == 2


def test_the_pretend_battery_reads_like_a_real_one() -> None:
    reading = FakeBattery().read()
    assert 3.3 <= reading.voltage <= 4.2
    assert reading.current_ma == -180 and not reading.charging


def test_wifi_signal_is_read_from_the_kernel_table() -> None:
    table = (
        "Inter-| sta-|   Quality        |   Discarded packets               | Missed | WE\n"
        " face | tus | link level noise |  nwid  crypt   frag  retry   misc | beacon | 22\n"
        " wlan0: 0000   54.  -56.  -256        0      0      0      0      0        0\n"
    )
    assert parse_wifi_signal(table) == -56
    assert parse_wifi_signal(table.rsplit("\n", 2)[0] + "\n") is None  # no interface up
    assert parse_wifi_signal("") is None
