"""From joystick positions to wheel speeds, and the honk.

A joystick position is ``x`` (right is positive) and ``y`` (forward is
positive), each from -1 to 1. Straight up is full speed ahead, straight
sideways spins on the spot, and anything in between is a curve.
"""

from __future__ import annotations

import asyncio
import logging
import math
import time

from .config import Settings
from .motors import Motors

log = logging.getLogger("microcat.drive")

# The honk: two short blasts of a two-note chord, one note per motor.
HONK_NOTES_HZ = (392, 494)
HONK_PATTERN = ((0.12, True), (0.07, False), (0.30, True))  # (seconds, sounding)
# While sounding, the nudge on a standing wheel changes direction this often,
# so that the robot stays where it is.
HONK_FLIP_SECONDS = 0.03


def mix(x: float, y: float, turn_gain: float) -> tuple[float, float]:
    """Turn a joystick position into (left, right) wheel speeds from -1 to 1.

    ``turn_gain`` is how much of the sideways axis becomes a speed difference.
    At 0.5, a joystick pushed diagonally forward gives a gentle curve (the
    inner wheel at a third of the outer one), and pushed straight sideways it
    spins the robot at half speed.
    """
    x, y = _axis(x), _axis(y)
    left = y + x * turn_gain
    right = y - x * turn_gain
    biggest = max(abs(left), abs(right), 1.0)
    return left / biggest, right / biggest


def shape(speed: float, trim: float, min_duty: float) -> float:
    """Turn a wanted wheel speed into the duty to give its motor.

    ``min_duty`` is the duty where the motor just starts to turn. The speed
    is fitted into the range above it, so the whole joystick travel does
    something. ``trim`` then slows the faster side of the robot.
    """
    if speed == 0:
        return 0.0
    duty = (min_duty + (1 - min_duty) * abs(speed)) * trim
    return math.copysign(min(1.0, duty), speed)


def _axis(value: float) -> float:
    if not isinstance(value, (int, float)) or not math.isfinite(value):
        return 0.0
    return max(-1.0, min(1.0, float(value)))


class Drive:
    """Drives the motors from joystick commands, and stops them when the commands stop."""

    motors: Motors
    settings: Settings
    _moving: bool
    _last_command: float
    _honk: asyncio.Task[None] | None

    def __init__(self, motors: Motors, settings: Settings) -> None:
        self.motors = motors
        self.settings = settings
        self._moving = False
        self._last_command = 0.0
        self._honk = None

    def command(self, x: float, y: float) -> None:
        """Drive as the joystick says. Must be repeated to keep moving, see ``watch``."""
        settings = self.settings
        left, right = mix(x, y, settings.turn_gain)
        left = shape(left, settings.left_trim, settings.min_duty)
        right = shape(right, settings.right_trim, settings.min_duty)
        self.motors.drive(left, right)
        self._moving = left != 0 or right != 0
        self._last_command = time.monotonic()

    def stop(self) -> None:
        self.motors.drive(0.0, 0.0)
        self._moving = False

    async def watch(self) -> None:
        """Stop the motors whenever no command has arrived for ``drive_timeout``.

        A robot that lost its driver, to a dropped connection or a closed
        browser, must not carry on into the wall.
        """
        timeout = self.settings.drive_timeout
        while True:
            await asyncio.sleep(timeout / 4)
            if self._moving and time.monotonic() - self._last_command > timeout:
                log.info("No drive command for %.0f ms. Stopping.", timeout * 1000)
                self.stop()

    def honk(self) -> None:
        """Sound the horn. A honk asked for during a honk is ignored."""
        if self._honk is None or self._honk.done():
            self._honk = asyncio.create_task(self._play_honk())

    async def _play_honk(self) -> None:
        direction = 1
        try:
            for seconds, sounding in HONK_PATTERN:
                if not sounding:
                    self.motors.quiet()
                    await asyncio.sleep(seconds)
                    continue
                end = time.monotonic() + seconds
                while (remaining := end - time.monotonic()) > 0:
                    self.motors.buzz(*HONK_NOTES_HZ, direction)
                    direction = -direction
                    await asyncio.sleep(min(HONK_FLIP_SECONDS, remaining))
        finally:
            self.motors.quiet()

    def close(self) -> None:
        """Stop everything and let go of the motors."""
        if self._honk is not None:
            self._honk.cancel()
        self.motors.close()
