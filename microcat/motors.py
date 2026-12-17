"""The two drive motors, on an MX1508 H-bridge.

The bridge has two inputs per motor and no enable pin. PWM on one input with
the other held low turns the motor one way, and the reverse turns it the other
way.

The motors are also the robot's loudspeaker. A motor fed PWM at an audible
frequency hums at that pitch, and at a low enough duty it hums without turning.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

from .config import Settings

log = logging.getLogger("microcat.motors")


class MotorError(RuntimeError):
    """The motor pins could not be set up."""


class Motors(ABC):
    @abstractmethod
    def drive(self, left: float, right: float) -> None:
        """Set the wheel speeds, each from -1 (full backward) to 1 (full forward)."""

    @abstractmethod
    def buzz(self, left_hz: int, right_hz: int, direction: int) -> None:
        """Hum at these pitches until ``quiet``.

        A wheel that is standing still is nudged in ``direction`` (1 or -1),
        too weakly to turn. Alternate the direction to cancel what little it
        moves. A wheel that is turning keeps its speed and hums as it goes.
        """

    @abstractmethod
    def quiet(self) -> None:
        """Stop humming."""

    @abstractmethod
    def close(self) -> None:
        """Stop the motors and let go of the pins."""


class FakeMotors(Motors):
    """Motors that only remember what they were told. For running without the robot."""

    left: float
    right: float
    buzzing: tuple[int, int, int] | None
    closed: bool

    def __init__(self) -> None:
        self.left = 0.0
        self.right = 0.0
        self.buzzing = None
        self.closed = False

    def drive(self, left: float, right: float) -> None:
        if (left, right) != (self.left, self.right):
            log.debug("Wheels: left %+.2f, right %+.2f.", left, right)
        self.left = left
        self.right = right

    def buzz(self, left_hz: int, right_hz: int, direction: int) -> None:
        if self.buzzing is None:
            log.debug("Honk!")
        self.buzzing = (left_hz, right_hz, direction)

    def quiet(self) -> None:
        self.buzzing = None

    def close(self) -> None:
        self.drive(0.0, 0.0)
        self.quiet()
        self.closed = True


class _Wheel:
    """One motor on two PWM pins."""

    forward: Any
    backward: Any
    drive_hz: int
    buzz_duty: float
    speed: float
    buzz_hz: int | None
    buzz_direction: int

    def __init__(self, pins: tuple[int, int], drive_hz: int, buzz_duty: float) -> None:
        from gpiozero import PWMOutputDevice  # type: ignore[import-not-found]

        self.forward = PWMOutputDevice(pins[0], frequency=drive_hz)
        self.backward = PWMOutputDevice(pins[1], frequency=drive_hz)
        self.drive_hz = drive_hz
        self.buzz_duty = buzz_duty
        self.speed = 0.0
        self.buzz_hz = None
        self.buzz_direction = 1

    def update(self) -> None:
        """Put the current speed and hum on the pins."""
        hz = self.buzz_hz or self.drive_hz
        value = self.speed
        if value == 0 and self.buzz_hz:
            value = self.buzz_duty * self.buzz_direction
        active, idle = (self.forward, self.backward) if value >= 0 else (self.backward, self.forward)
        idle.value = 0  # first, so that both inputs are never driven at once
        if active.frequency != hz:
            active.frequency = hz
        active.value = min(1.0, abs(value))

    def close(self) -> None:
        for pin in (self.forward, self.backward):
            pin.value = 0
            pin.close()


class GpioMotors(Motors):
    """The real motors, through gpiozero."""

    _left: _Wheel
    _right: _Wheel

    def __init__(self, settings: Settings) -> None:
        try:
            self._left = _Wheel(settings.left_pins, settings.pwm_hz, settings.honk_duty)
            self._right = _Wheel(settings.right_pins, settings.pwm_hz, settings.honk_duty)
        except ImportError:
            raise MotorError(
                "gpiozero is not installed. On Raspberry Pi OS: sudo apt install "
                "python3-gpiozero python3-lgpio, and create the virtualenv with "
                "--system-site-packages. To run without the robot's hardware, use --fake."
            ) from None
        except Exception as error:
            raise MotorError(f"Could not set up the motor pins: {error}") from error

    def drive(self, left: float, right: float) -> None:
        self._left.speed = left
        self._right.speed = right
        self._update()

    def buzz(self, left_hz: int, right_hz: int, direction: int) -> None:
        self._left.buzz_hz = left_hz
        self._right.buzz_hz = right_hz
        self._left.buzz_direction = self._right.buzz_direction = direction
        self._update()

    def quiet(self) -> None:
        self._left.buzz_hz = self._right.buzz_hz = None
        self._update()

    def close(self) -> None:
        self._left.close()
        self._right.close()

    def _update(self) -> None:
        self._left.update()
        self._right.update()


def create(settings: Settings) -> Motors:
    if settings.fake:
        return FakeMotors()
    return GpioMotors(settings)
