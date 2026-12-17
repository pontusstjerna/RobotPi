"""The battery, read from the INA219 on the Waveshare UPS HAT (C).

The INA219 measures the battery voltage and, as a small voltage across a
resistor in the battery's lead (the shunt), the current in or out of the
battery. Current into the battery is positive, so a positive current means
the robot is charging.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any

from .config import Settings

REG_CONFIG = 0x00
REG_SHUNT_VOLTAGE = 0x01
REG_BUS_VOLTAGE = 0x02

# 16 V range, shunt range +-80 mV, both measurements averaged over 32 samples
# (17 ms each), measuring continuously.
CONFIG = 0x0EEF

BUS_VOLT_PER_BIT = 0.004
SHUNT_MILLIVOLT_PER_BIT = 0.01

# The battery only charges on the dock, and off the dock it always feeds the
# Pi with far more than this. In between, the dock is carrying the load.
CHARGING_ABOVE_MA = 20.0
DISCHARGING_BELOW_MA = -20.0

# Resting voltage of one lithium polymer cell against how full it is.
CELL_CURVE = [
    (3.27, 0), (3.61, 5), (3.69, 10), (3.71, 15), (3.73, 20), (3.75, 25), (3.77, 30),
    (3.79, 35), (3.80, 40), (3.82, 45), (3.84, 50), (3.85, 55), (3.87, 60), (3.91, 65),
    (3.95, 70), (3.98, 75), (4.02, 80), (4.08, 85), (4.11, 90), (4.15, 95), (4.20, 100),
]  # fmt: skip


class BatteryError(RuntimeError):
    """The battery monitor could not be read."""


@dataclass(frozen=True)
class Reading:
    voltage: float
    """Battery voltage in volts."""
    percent: int
    """How full the battery is, estimated from the voltage."""
    charging: bool
    docked: bool
    """True when the dock seems to power the robot: charging, or full and not draining."""
    current_ma: float
    """Current into the battery in mA. Negative when the battery feeds the robot."""
    power_w: float
    shunt_mv: float
    """The raw voltage across the shunt in mV, which the current is worked out from."""

    def as_dict(self) -> dict[str, object]:
        return asdict(self)


def percent_of(voltage: float) -> int:
    """How full one lithium polymer cell is at this voltage, 0 to 100.

    The voltage sags under load and rises while charging, so the figure reads
    low while driving and high on the dock.
    """
    if voltage <= CELL_CURVE[0][0]:
        return 0
    for (low_volt, low_percent), (high_volt, high_percent) in zip(CELL_CURVE, CELL_CURVE[1:]):
        if voltage <= high_volt:
            share = (voltage - low_volt) / (high_volt - low_volt)
            return round(low_percent + share * (high_percent - low_percent))
    return 100


def reading_from(bus_register: int, shunt_register: int, shunt_ohms: float) -> Reading:
    """Turn the INA219's two measurement registers into a reading."""
    voltage = (bus_register >> 3) * BUS_VOLT_PER_BIT
    signed = shunt_register - 0x10000 if shunt_register & 0x8000 else shunt_register
    shunt_mv = signed * SHUNT_MILLIVOLT_PER_BIT
    current_ma = shunt_mv / shunt_ohms
    return Reading(
        voltage=round(voltage, 3),
        percent=percent_of(voltage),
        charging=current_ma > CHARGING_ABOVE_MA,
        docked=current_ma > DISCHARGING_BELOW_MA,
        current_ma=round(current_ma, 1),
        power_w=round(voltage * abs(current_ma) / 1000, 3),
        shunt_mv=round(shunt_mv, 2),
    )


class Battery(ABC):
    @abstractmethod
    def read(self) -> Reading:
        """Measure now. Raises BatteryError if the monitor does not answer."""


class Ina219(Battery):
    """The INA219 on the Pi's I2C bus."""

    bus_number: int
    address: int
    shunt_ohms: float
    _bus: Any

    def __init__(self, settings: Settings) -> None:
        self.bus_number = settings.i2c_bus
        self.address = settings.battery_address
        self.shunt_ohms = settings.shunt_ohms
        self._bus = None

    def read(self) -> Reading:
        try:
            if self._bus is None:
                self._bus = self._open()
            return reading_from(
                self._register(REG_BUS_VOLTAGE), self._register(REG_SHUNT_VOLTAGE), self.shunt_ohms
            )
        except OSError as error:
            # Start over next time: the HAT may have lost contact for a moment.
            self._close()
            raise BatteryError(
                f"No answer from the battery monitor at address 0x{self.address:02x} on "
                f"I2C bus {self.bus_number}: {error}. Is I2C enabled, and does "
                f"'i2cdetect -y {self.bus_number}' show it?"
            ) from error

    def _open(self) -> Any:
        try:
            from smbus2 import SMBus  # type: ignore[import-not-found]
        except ImportError:
            raise BatteryError(
                'smbus2 is not installed. Install it with: pip install ".[pi]"'
            ) from None
        bus = SMBus(self.bus_number)
        bus.write_i2c_block_data(self.address, REG_CONFIG, [CONFIG >> 8, CONFIG & 0xFF])
        time.sleep(0.05)  # until the first averaged measurement is ready
        return bus

    def _register(self, register: int) -> int:
        high, low = self._bus.read_i2c_block_data(self.address, register, 2)
        return (high << 8) | low

    def _close(self) -> None:
        bus, self._bus = self._bus, None
        if bus is not None:
            try:
                bus.close()
            except OSError:
                pass


class FakeBattery(Battery):
    """A battery that drains slowly. For running without the robot."""

    started: float

    def __init__(self) -> None:
        self.started = time.monotonic()

    def read(self) -> Reading:
        drained = (time.monotonic() - self.started) / 3600  # empty after an hour
        voltage = max(3.3, 4.1 - 0.8 * drained)
        # Drawing 180 mA: -1.8 mV across a 0.01 ohm shunt, as the register holds it.
        return reading_from(round(voltage / BUS_VOLT_PER_BIT) << 3, 0x10000 - 180, 0.01)


def create(settings: Settings) -> Battery:
    if settings.fake:
        return FakeBattery()
    return Ina219(settings)
