"""The control connection to the server: commands in, status out.

Beside the camera's connection, the robot keeps a second WebSocket open to
the server. Through it the server passes on what the person driving does,
and the robot reports how it is doing:

- in:  ``{"type": "drive", "x": 0.0, "y": 1.0}``  the joystick position
- in:  ``{"type": "honk"}``
- in:  ``{"type": "driver", "connected": true}``  whether anyone has the page open
- out: ``{"type": "status", "battery": {...}, ...}``
"""

from __future__ import annotations

import asyncio
import json
import logging
import random
import time

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidStatus

from . import system
from .battery import Battery, BatteryError
from .config import Settings
from .drive import Drive

log = logging.getLogger("microcat.control")

CLOSE_NAME_TAKEN = 4409
MAX_BACKOFF = 30.0
# Status goes out often while someone has the page open, so that the moment
# the robot touches the dock's contacts shows at once. Otherwise it goes out
# rarely, just to keep the server's copy from going stale.
WATCHED_INTERVAL = 0.2
UNWATCHED_INTERVAL = 10.0


class ControlLink:
    settings: Settings
    drive: Drive
    battery: Battery
    started: float
    _watched: asyncio.Event
    _battery_failing: bool

    def __init__(self, settings: Settings, drive: Drive, battery: Battery) -> None:
        self.settings = settings
        self.drive = drive
        self.battery = battery
        self.started = time.monotonic()
        self._watched = asyncio.Event()
        self._battery_failing = False

    async def run(self) -> None:
        """Stay connected forever, reconnecting with a growing pause."""
        backoff = 1.0
        while True:
            connected_at = time.monotonic()
            try:
                await self._connect_once()
            except InvalidStatus as error:
                # Not fatal, unlike for the camera's connection. A server from
                # before robots answers 403 here too, and the video should
                # still work against it. A wrong secret stops the program
                # anyway, through the camera's connection.
                log.warning(
                    "The server at %s answered %s to the control connection. Either "
                    "STREAM_SECRET is wrong, or the server is too old to know robots.",
                    self.settings.stream.server,
                    error.response.status_code,
                )
            except (OSError, TimeoutError, InvalidHandshake, ConnectionClosed) as error:
                log.warning("Control connection lost: %s", error or type(error).__name__)
            if time.monotonic() - connected_at > 60:
                backoff = 1.0
            pause = backoff + random.uniform(0, backoff / 2)
            log.info("Reconnecting the control connection in %.0f s.", pause)
            await asyncio.sleep(pause)
            backoff = min(backoff * 2, MAX_BACKOFF)

    async def _connect_once(self) -> None:
        stream = self.settings.stream
        async with connect(
            self.settings.control_url,
            additional_headers={"Authorization": f"Bearer {stream.secret}"},
            open_timeout=15,
            ping_interval=20,
            ping_timeout=20,
            close_timeout=3,
            max_size=4096,
        ) as socket:
            log.info("Control connected to %s as '%s'.", stream.server, stream.name)
            self._watched.clear()
            reporter = asyncio.create_task(self._report(socket))
            try:
                async for message in socket:
                    if isinstance(message, str):
                        self._handle(message)
            finally:
                self.drive.stop()
                reporter.cancel()
                await asyncio.gather(reporter, return_exceptions=True)
            if socket.close_code == CLOSE_NAME_TAKEN:
                log.error(
                    "Another robot named '%s' is already connected. Give this one a "
                    "different STREAM_NAME.",
                    stream.name,
                )

    def _handle(self, text: str) -> None:
        try:
            message = json.loads(text)
            kind = message.get("type")
        except (ValueError, AttributeError):
            return
        if kind == "drive":
            self.drive.command(message.get("x", 0.0), message.get("y", 0.0))
        elif kind == "honk":
            self.drive.honk()
        elif kind == "driver":
            if message.get("connected"):
                self._watched.set()
            else:
                self._watched.clear()
                self.drive.stop()

    async def _report(self, socket: ClientConnection) -> None:
        """Send the status again and again, for as long as the connection lasts."""
        try:
            while True:
                await socket.send(json.dumps(await self.status()))
                if self._watched.is_set():
                    await asyncio.sleep(WATCHED_INTERVAL)
                    continue
                try:
                    async with asyncio.timeout(UNWATCHED_INTERVAL):
                        await self._watched.wait()  # report at once when someone arrives
                except TimeoutError:
                    pass
        except ConnectionClosed:
            pass
        except Exception:
            log.exception("Reporting status failed.")

    async def status(self) -> dict[str, object]:
        """What the robot knows about itself right now."""
        status: dict[str, object] = {
            "type": "status",
            "battery": None,
            "uptime_s": round(time.monotonic() - self.started),
        }
        try:
            # Off the event loop: a stuck I2C bus must not hold up the driving.
            reading = await asyncio.to_thread(self.battery.read)
        except BatteryError as error:
            status["battery_error"] = str(error)
            if not self._battery_failing:
                log.warning("%s", error)
            self._battery_failing = True
        else:
            status["battery"] = reading.as_dict()
            self._battery_failing = False
        for key, value in (
            ("cpu_temp_c", system.cpu_temperature()),
            ("wifi_dbm", system.wifi_signal()),
        ):
            if value is not None:
                status[key] = value
        return status
