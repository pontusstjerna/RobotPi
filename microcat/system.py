"""A few facts about the Pi itself, for the status report."""

from __future__ import annotations

from pathlib import Path

CPU_TEMPERATURE = Path("/sys/class/thermal/thermal_zone0/temp")
WIRELESS = Path("/proc/net/wireless")


def cpu_temperature() -> float | None:
    """The processor's temperature in degrees Celsius, where it can be read."""
    try:
        return round(int(CPU_TEMPERATURE.read_text()) / 1000, 1)
    except (OSError, ValueError):
        return None


def wifi_signal() -> int | None:
    """The WiFi signal strength in dBm (closer to zero is stronger), where it can be read."""
    try:
        text = WIRELESS.read_text()
    except OSError:
        return None
    return parse_wifi_signal(text)


def parse_wifi_signal(text: str) -> int | None:
    """Pick the signal level out of ``/proc/net/wireless``.

    After two header lines there is one line per interface::

        wlan0: 0000   54.  -56.  -256        0      0      0      0      0        0
    """
    for line in text.splitlines()[2:]:
        fields = line.split()
        try:
            return round(float(fields[3]))
        except (IndexError, ValueError):
            continue
    return None
