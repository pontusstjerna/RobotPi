"""Joystick mixing, the motor watchdog and the honk, with pretend motors."""

from __future__ import annotations

import asyncio

import pytest
from tiny_http_streamer.config import Config as StreamConfig

from microcat.config import Settings
from microcat.drive import HONK_NOTES_HZ, Drive, mix, shape
from microcat.motors import FakeMotors


def settings(**changes: object) -> Settings:
    return Settings(stream=StreamConfig(secret="s" * 48), fake=True, **changes)  # type: ignore[arg-type]


def test_straight_ahead_and_back_drive_both_wheels_alike() -> None:
    assert mix(0, 1, 0.5) == (1, 1)
    assert mix(0, -1, 0.5) == (-1, -1)
    assert mix(0, 0.4, 0.5) == (0.4, 0.4)
    assert mix(0, 0, 0.5) == (0, 0)


def test_sideways_spins_on_the_spot() -> None:
    assert mix(-1, 0, 0.5) == (-0.5, 0.5)
    assert mix(1, 0, 0.5) == (0.5, -0.5)
    assert mix(1, 0, 1.0) == (1, -1)


def test_a_diagonal_is_a_gentle_curve_at_full_speed() -> None:
    diagonal = 2**-0.5
    left, right = mix(-diagonal, diagonal, 0.5)
    assert right == 1  # the outer wheel runs flat out
    assert left == pytest.approx(1 / 3)  # and the inner one at a third
    left, right = mix(diagonal, diagonal, 0.5)
    assert (left, right) == (1, pytest.approx(1 / 3))


def test_the_joystick_turns_the_same_way_in_reverse() -> None:
    diagonal = 2**-0.5
    left, right = mix(-diagonal, -diagonal, 0.5)
    assert left == -1 and right == pytest.approx(-1 / 3)
    assert right > left  # still turning anticlockwise, as joystick-left does going forward


def test_values_that_are_not_sane_numbers_count_as_centred() -> None:
    assert mix(float("nan"), float("inf"), 0.5) == (0, 0)
    assert mix("1", None, 0.5) == (0, 0)  # type: ignore[arg-type]
    assert mix(5, 5, 0.5) == mix(1, 1, 0.5)


def test_shape_fits_speed_above_the_stall_duty_and_applies_trim() -> None:
    assert shape(0, 1, 0.3) == 0  # stopped stays stopped
    assert shape(1, 1, 0.3) == 1
    assert shape(0.5, 1, 0.3) == pytest.approx(0.65)
    assert shape(-0.5, 1, 0.3) == pytest.approx(-0.65)
    assert shape(1, 0.9, 0) == pytest.approx(0.9)
    assert shape(-1, 0.9, 0) == pytest.approx(-0.9)


def test_commands_reach_the_motors_trimmed() -> None:
    motors = FakeMotors()
    drive = Drive(motors, settings(left_trim=0.8))
    drive.command(0, 1)
    assert (motors.left, motors.right) == (pytest.approx(0.8), 1)
    drive.stop()
    assert (motors.left, motors.right) == (0, 0)


def test_the_motors_stop_when_commands_stop_coming() -> None:
    async def scenario() -> None:
        motors = FakeMotors()
        drive = Drive(motors, settings(drive_timeout=0.08))
        watchdog = asyncio.create_task(drive.watch())
        try:
            for _ in range(8):  # a held joystick repeats its position
                drive.command(0, 1)
                await asyncio.sleep(0.03)
                assert motors.left == 1
            await asyncio.sleep(0.2)  # and then the connection dies
            assert (motors.left, motors.right) == (0, 0)
        finally:
            watchdog.cancel()

    asyncio.run(scenario())


def test_honk_plays_both_notes_and_ends_quiet() -> None:
    async def scenario() -> None:
        motors = FakeMotors()
        heard: list[tuple[int, int, int]] = []
        buzz = motors.buzz

        def listen(left_hz: int, right_hz: int, direction: int) -> None:
            heard.append((left_hz, right_hz, direction))
            buzz(left_hz, right_hz, direction)

        motors.buzz = listen  # type: ignore[method-assign]
        drive = Drive(motors, settings())
        drive.honk()
        drive.honk()  # ignored: already honking
        await asyncio.sleep(0.05)
        assert motors.buzzing is not None
        drive.command(0, 1)  # driving goes on during a honk
        assert motors.left == 1
        await asyncio.sleep(0.7)
        assert motors.buzzing is None
        assert {(left, right) for left, right, _ in heard} == {HONK_NOTES_HZ}
        directions = [direction for _, _, direction in heard]
        # The nudge flips every time, so a standing robot stays put.
        assert all(a == -b for a, b in zip(directions, directions[1:]))
        assert 10 <= len(heard) <= 16  # one honk, not two

    asyncio.run(scenario())


def test_closing_stops_a_honk_and_the_motors() -> None:
    async def scenario() -> None:
        motors = FakeMotors()
        drive = Drive(motors, settings())
        drive.command(1, 1)
        drive.honk()
        await asyncio.sleep(0.02)
        drive.close()
        await asyncio.sleep(0.02)
        assert motors.closed and motors.buzzing is None
        assert (motors.left, motors.right) == (0, 0)

    asyncio.run(scenario())
