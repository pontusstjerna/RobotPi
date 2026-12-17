"""The control connection against a stand-in server, and the settings."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from http import HTTPStatus

import pytest
from tiny_http_streamer.config import Config as StreamConfig
from tiny_http_streamer.config import ConfigError
from websockets.asyncio.server import ServerConnection, serve

from microcat import config as configuration
from microcat import control
from microcat.battery import Battery, BatteryError, FakeBattery, Reading
from microcat.config import Settings
from microcat.control import ControlLink
from microcat.drive import Drive
from microcat.motors import FakeMotors

SECRET = "s" * 48
Script = Callable[[ServerConnection, FakeMotors], Awaitable[None]]


def run_against_server(
    script: Script, battery: Battery | None = None, refusals: int = 0
) -> list[BaseException]:
    """Run a control link against a server that plays ``script``. Returns what the link raised.

    The server refuses the first ``refusals`` connections.
    """
    raised: list[BaseException] = []
    refused = 0

    async def scenario() -> None:
        finished = asyncio.Event()
        motors = FakeMotors()

        async def handler(connection: ServerConnection) -> None:
            assert connection.request is not None
            assert connection.request.path == "/api/devices/robot?name=microcat"
            assert connection.request.headers["Authorization"] == f"Bearer {SECRET}"
            try:
                await script(connection, motors)
            finally:
                finished.set()

        def refuse(connection: ServerConnection, request: object) -> object:
            nonlocal refused
            if refused >= refusals:
                return None
            refused += 1
            return connection.respond(HTTPStatus.FORBIDDEN, "no")

        async with serve(handler, "127.0.0.1", 0, process_request=refuse) as server:
            port = server.sockets[0].getsockname()[1]
            settings = Settings(
                stream=StreamConfig(secret=SECRET, server=f"http://127.0.0.1:{port}", name="microcat"),
                fake=True,
            )
            link = ControlLink(settings, Drive(motors, settings), battery or FakeBattery())
            task = asyncio.create_task(link.run())
            try:
                async with asyncio.timeout(5):
                    await asyncio.wait(
                        [task, asyncio.create_task(finished.wait())],
                        return_when=asyncio.FIRST_COMPLETED,
                    )
            finally:
                if task.done() and task.exception() is not None:
                    raised.append(task.exception())  # type: ignore[arg-type]
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    asyncio.run(scenario())
    return raised


async def status(connection: ServerConnection) -> dict[str, object]:
    message = json.loads(await asyncio.wait_for(connection.recv(), 2))
    assert message["type"] == "status"
    return message


async def settle() -> None:
    await asyncio.sleep(0.05)


def test_commands_drive_the_motors() -> None:
    async def script(connection: ServerConnection, motors: FakeMotors) -> None:
        await connection.send(json.dumps({"type": "drive", "x": 0, "y": 1}))
        await settle()
        assert (motors.left, motors.right) == (1, 1)
        await connection.send(json.dumps({"type": "drive", "x": -1, "y": 0}))
        await settle()
        assert (motors.left, motors.right) == (-0.5, 0.5)
        await connection.send(json.dumps({"type": "honk"}))
        await settle()
        assert motors.buzzing is not None
        for junk in ["not json", "[]", '{"type": "self-destruct"}', '{"type": "drive", "x": "a"}']:
            await connection.send(junk)
        await settle()
        assert (motors.left, motors.right) == (0, 0)  # a drive without usable numbers is a stop

    assert run_against_server(script) == []


def test_status_is_sent_at_once_and_often_while_someone_watches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(control, "WATCHED_INTERVAL", 0.02)

    async def script(connection: ServerConnection, motors: FakeMotors) -> None:
        first = await status(connection)
        battery = first["battery"]
        assert isinstance(battery, dict)
        assert {"voltage", "percent", "charging", "current_ma"} <= set(battery)
        assert "battery_error" not in first
        with pytest.raises(TimeoutError):  # nobody is watching: no stream of reports
            await asyncio.wait_for(connection.recv(), 0.3)

        await connection.send(json.dumps({"type": "driver", "connected": True}))
        for _ in range(5):
            await status(connection)

        await connection.send(json.dumps({"type": "driver", "connected": False}))
        await asyncio.sleep(0.1)
        while True:  # whatever was already on its way
            try:
                await asyncio.wait_for(connection.recv(), 0.2)
            except TimeoutError:
                break

    assert run_against_server(script) == []


def test_the_motors_stop_when_the_driver_or_the_connection_goes() -> None:
    async def script(connection: ServerConnection, motors: FakeMotors) -> None:
        await connection.send(json.dumps({"type": "drive", "x": 0, "y": 1}))
        await settle()
        assert motors.left == 1
        await connection.send(json.dumps({"type": "driver", "connected": False}))
        await settle()
        assert motors.left == 0

        await connection.send(json.dumps({"type": "drive", "x": 0, "y": 1}))
        await settle()
        assert motors.left == 1
        await connection.close()
        await settle()
        assert motors.left == 0

    assert run_against_server(script) == []


def test_a_battery_that_cannot_be_read_is_reported_not_fatal() -> None:
    class DeadBattery(Battery):
        def read(self) -> Reading:
            raise BatteryError("No answer from the battery monitor.")

    async def script(connection: ServerConnection, motors: FakeMotors) -> None:
        report = await status(connection)
        assert report["battery"] is None
        assert report["battery_error"] == "No answer from the battery monitor."
        await connection.send(json.dumps({"type": "drive", "x": 0, "y": 1}))
        await settle()
        assert motors.left == 1  # still drivable

    assert run_against_server(script, battery=DeadBattery()) == []


def test_a_refused_control_connection_is_tried_again(monkeypatch: pytest.MonkeyPatch) -> None:
    # A server from before robots refuses this connection. The video must go
    # on working against it, so the program carries on and keeps trying.
    monkeypatch.setattr(control.random, "uniform", lambda low, high: -0.95)  # no long pause

    async def script(connection: ServerConnection, motors: FakeMotors) -> None:
        await status(connection)  # connected at the second try

    assert run_against_server(script, refusals=1) == []


def load(monkeypatch: pytest.MonkeyPatch, argv: list[str], **env: str) -> Settings:
    for name in list(configuration.os.environ):
        if name.startswith(("STREAM_", "MOTOR_", "BATTERY_", "TURN_", "DRIVE_", "HONK_")):
            monkeypatch.delenv(name)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return configuration.load(argv)[0]


def test_defaults_need_only_the_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(monkeypatch, [], STREAM_SECRET=SECRET)
    assert settings.stream.name == "microcat"
    assert settings.stream.url == "wss://nocroft.se/api/devices/camera?name=microcat"
    assert settings.control_url == "wss://nocroft.se/api/devices/robot?name=microcat"
    assert (settings.left_pins, settings.right_pins) == ((12, 13), (18, 19))
    assert settings.drive_timeout == 0.3
    assert settings.battery_address == 0x43
    assert not settings.fake and settings.stream.source == "auto"

    with pytest.raises(ConfigError, match="STREAM_SECRET"):
        load(monkeypatch, [])


def test_settings_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load(
        monkeypatch,
        ["--fake"],
        STREAM_SECRET=SECRET,
        STREAM_SERVER="http://localhost:8080",
        MOTOR_LEFT_PINS="13, 12",
        MOTOR_RIGHT_TRIM="0.9",
        DRIVE_TIMEOUT_MS="500",
        BATTERY_I2C_ADDRESS="0x40",
    )
    assert settings.control_url == "ws://localhost:8080/api/devices/robot?name=microcat"
    assert settings.left_pins == (13, 12)  # swapped, to reverse a wheel
    assert settings.right_trim == 0.9
    assert settings.drive_timeout == 0.5
    assert settings.battery_address == 0x40
    assert settings.fake and settings.stream.source == "test"


@pytest.mark.parametrize(
    "env",
    [
        {"MOTOR_LEFT_PINS": "12"},
        {"MOTOR_LEFT_PINS": "12,12"},
        {"MOTOR_LEFT_PINS": "12,40"},
        {"MOTOR_RIGHT_PINS": "12,20"},  # 12 is already the left motor's
        {"MOTOR_LEFT_TRIM": "1.5"},
        {"TURN_GAIN": "fast"},
        {"BATTERY_I2C_ADDRESS": "0x99"},
        {"STREAM_NAME": "micro cat"},
        {"STREAM_SOURCE": "webcam"},
    ],
)
def test_unusable_settings_are_refused(monkeypatch: pytest.MonkeyPatch, env: dict[str, str]) -> None:
    with pytest.raises(ConfigError):
        load(monkeypatch, [], STREAM_SECRET=SECRET, **env)
