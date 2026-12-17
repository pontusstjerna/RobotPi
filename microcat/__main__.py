"""Command-line entry point: run the robot."""

from __future__ import annotations

import asyncio
import logging
import signal
import sys

from dotenv import find_dotenv, load_dotenv

try:
    import tiny_http_streamer  # noqa: F401
except ImportError:
    sys.exit(
        "microcat: tiny-http-streamer is not installed. It is installed from its own "
        "checkout, for example: pip install -e ../tiny-http-streamer"
    )

from tiny_http_streamer.client import EXIT_REJECTED, Rejected, Streamer
from tiny_http_streamer.sources import CameraError, FrameSource

from . import battery as batteries
from . import camera as cameras
from . import config as configuration
from . import motors as motor_drivers
from .battery import Battery, BatteryError
from .config import ConfigError, Settings
from .control import ControlLink
from .drive import Drive
from .motors import MotorError

log = logging.getLogger("microcat")


def main() -> None:
    load_dotenv(find_dotenv(usecwd=True))
    try:
        settings, args = configuration.load()
    except ConfigError as error:
        sys.exit(f"microcat: {error}")
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    # Also when verbose: at debug level websockets logs every video frame, and
    # the stream secret with each connection.
    logging.getLogger("websockets").setLevel(logging.WARNING)

    battery = batteries.create(settings)
    if args.check:
        sys.exit(check(settings, battery))
    try:
        motors = motor_drivers.create(settings)
        source = cameras.create(settings.stream)
    except (MotorError, CameraError) as error:
        sys.exit(f"microcat: {error}")
    stream = settings.stream
    log.info(
        "Camera: %s, %dx%d at %d fps, quality %d.",
        source.description, stream.width, stream.height, stream.fps, stream.quality,
    )
    if settings.fake:
        log.info("Running with pretend motors and battery (--fake).")
    else:
        log.info(
            "Motors: left on GPIO %d and %d, right on GPIO %d and %d.",
            *settings.left_pins, *settings.right_pins,
        )

    drive = Drive(motors, settings)
    try:
        asyncio.run(serve(settings, drive, battery, source))
    except Rejected:
        log.error(
            "The server at %s refused this robot. Check that STREAM_SECRET matches the server's.",
            stream.server,
        )
        sys.exit(EXIT_REJECTED)
    except KeyboardInterrupt:
        pass
    finally:
        drive.close()


async def serve(settings: Settings, drive: Drive, battery: Battery, source: FrameSource) -> None:
    """Run the video stream, the control connection and the motor watchdog together."""
    parts = [
        asyncio.create_task(Streamer(settings.stream, source).run(), name="video"),
        asyncio.create_task(ControlLink(settings, drive, battery).run(), name="control"),
        asyncio.create_task(drive.watch(), name="watchdog"),
    ]
    stopping = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signal_number in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(signal_number, stopping.set)
        except NotImplementedError:  # Windows
            pass
    stopped = asyncio.create_task(stopping.wait())
    try:
        # None of the parts returns. The first to fail ends the program.
        done, _ = await asyncio.wait([*parts, stopped], return_when=asyncio.FIRST_COMPLETED)
    finally:
        drive.stop()
        for task in (*parts, stopped):
            task.cancel()
        await asyncio.gather(*parts, stopped, return_exceptions=True)
    if stopped in done:
        log.info("Stopped.")
    for task in done:
        if task is not stopped and not task.cancelled() and task.exception() is not None:
            raise task.exception()  # type: ignore[misc]


def check(settings: Settings, battery: Battery) -> int:
    """Print the settings and one battery reading. Returns the process exit code."""
    stream = settings.stream
    print(f"Server:   {stream.server} as '{stream.name}'")
    print(f"Camera:   {stream.source}, {stream.width}x{stream.height} at {stream.fps} fps")
    print(f"Motors:   left on GPIO {settings.left_pins}, right on GPIO {settings.right_pins}")
    try:
        reading = battery.read()
    except BatteryError as error:
        print(f"Battery:  {error}")
        return 1
    print(
        f"Battery:  {reading.voltage:.2f} V, {reading.percent} %, {reading.current_ma:+.0f} mA, "
        f"{'charging' if reading.charging else 'not charging'}"
    )
    return 0


if __name__ == "__main__":
    main()
