"""Settings from the environment and ``.env``. Only the stream secret is required."""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass

from tiny_http_streamer.config import (
    DEFAULT_SERVER,
    DEVICE_PATH,
    NAME_PATTERN,
    SOURCES,
    ConfigError,
    parse_size,
)
from tiny_http_streamer.config import Config as StreamConfig

ROBOT_PATH = "/api/devices/robot"
DEFAULT_NAME = "microcat"


@dataclass(frozen=True)
class Settings:
    stream: StreamConfig
    """The server, the secret, the name and the camera settings."""
    fake: bool = False
    """Run without the robot's hardware: pretend motors and battery."""
    left_pins: tuple[int, int] = (12, 13)
    right_pins: tuple[int, int] = (18, 19)
    left_trim: float = 1.0
    right_trim: float = 1.0
    pwm_hz: int = 200
    min_duty: float = 0.0
    turn_gain: float = 0.5
    drive_timeout: float = 0.3
    honk_duty: float = 0.2
    i2c_bus: int = 1
    battery_address: int = 0x43
    shunt_ohms: float = 0.01

    @property
    def control_url(self) -> str:
        """The WebSocket address for driving commands and status."""
        return self.stream.url.replace(DEVICE_PATH, ROBOT_PATH, 1)


def load(argv: list[str] | None = None) -> tuple[Settings, argparse.Namespace]:
    """Build the settings. Returns them with the parsed flags."""
    parser = argparse.ArgumentParser(
        prog="microcat",
        description="Run the robot. Settings come from the environment or a .env file.",
    )
    parser.add_argument(
        "--fake",
        action="store_true",
        help="run without the robot's hardware: pretend motors and battery, and a "
        "test picture unless STREAM_SOURCE says otherwise",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="print the settings and one battery reading, then exit",
    )
    parser.add_argument("--verbose", action="store_true", help="log more")
    args = parser.parse_args(argv)

    env = os.environ
    name = env.get("STREAM_NAME") or DEFAULT_NAME
    if not NAME_PATTERN.fullmatch(name):
        raise ConfigError(
            f"STREAM_NAME '{name}' is not valid. Use up to 64 letters, digits, "
            "'-', '_' or '.', starting with a letter or digit."
        )
    source = env.get("STREAM_SOURCE") or ("test" if args.fake else "auto")
    if source not in SOURCES:
        raise ConfigError(f"STREAM_SOURCE must be one of: {', '.join(SOURCES)}.")
    secret = env.get("STREAM_SECRET") or ""
    if not secret and not args.check:
        raise ConfigError(
            "No stream secret. Set STREAM_SECRET in the environment or a .env file "
            "to the server's STREAM_SECRET."
        )
    width, height = parse_size(env.get("STREAM_SIZE") or "640x480")

    stream = StreamConfig(
        secret=secret,
        server=env.get("STREAM_SERVER") or DEFAULT_SERVER,
        name=name,
        source=source,
        device=env.get("STREAM_DEVICE") or None,
        width=width,
        height=height,
        fps=int(_number("STREAM_FPS", 10, 1, 60)),
        quality=int(_number("STREAM_QUALITY", 75, 1, 100)),
    )
    stream.url  # fail now if the server address is unusable

    settings = Settings(
        stream=stream,
        fake=args.fake,
        left_pins=_pins("MOTOR_LEFT_PINS", Settings.left_pins),
        right_pins=_pins("MOTOR_RIGHT_PINS", Settings.right_pins),
        left_trim=_number("MOTOR_LEFT_TRIM", Settings.left_trim, 0.1, 1),
        right_trim=_number("MOTOR_RIGHT_TRIM", Settings.right_trim, 0.1, 1),
        pwm_hz=int(_number("MOTOR_PWM_HZ", Settings.pwm_hz, 10, 10_000)),
        min_duty=_number("MOTOR_MIN_DUTY", Settings.min_duty, 0, 0.9),
        turn_gain=_number("TURN_GAIN", Settings.turn_gain, 0.1, 1),
        drive_timeout=_number("DRIVE_TIMEOUT_MS", Settings.drive_timeout * 1000, 50, 5000) / 1000,
        honk_duty=_number("HONK_DUTY", Settings.honk_duty, 0.01, 1),
        i2c_bus=_whole("BATTERY_I2C_BUS", Settings.i2c_bus, 0, 255),
        battery_address=_whole("BATTERY_I2C_ADDRESS", Settings.battery_address, 0x03, 0x77),
        shunt_ohms=_number("BATTERY_SHUNT_OHMS", Settings.shunt_ohms, 0.0001, 10),
    )
    if set(settings.left_pins) & set(settings.right_pins):
        raise ConfigError("MOTOR_LEFT_PINS and MOTOR_RIGHT_PINS share a pin.")
    return settings, args


def _number(name: str, default: float, low: float, high: float) -> float:
    text = os.environ.get(name)
    if text is None or text.strip() == "":
        return default
    try:
        value = float(text)
    except ValueError:
        raise ConfigError(f"{name} must be a number.") from None
    if not low <= value <= high:
        raise ConfigError(f"{name} must be between {low:g} and {high:g}.")
    return value


def _whole(name: str, default: int, low: int, high: int) -> int:
    """A whole number. ``0x43`` style is accepted, for I2C addresses."""
    text = os.environ.get(name)
    if text is None or text.strip() == "":
        return default
    try:
        value = int(text.strip(), 0)
    except ValueError:
        raise ConfigError(f"{name} must be a whole number.") from None
    if not low <= value <= high:
        raise ConfigError(f"{name} must be between {low} and {high}.")
    return value


def _pins(name: str, default: tuple[int, int]) -> tuple[int, int]:
    text = os.environ.get(name)
    if text is None or text.strip() == "":
        return default
    parts = text.split(",")
    try:
        forward, backward = (int(part) for part in parts)
    except ValueError:
        raise ConfigError(
            f"{name} must be two GPIO numbers, forward then backward, for example 12,13."
        ) from None
    if forward == backward or not all(0 <= pin <= 27 for pin in (forward, backward)):
        raise ConfigError(f"{name} must be two different GPIO numbers from 0 to 27.")
    return forward, backward
