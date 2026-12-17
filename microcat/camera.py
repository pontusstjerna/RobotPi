"""The robot's camera.

The camera belongs to this program instead of a separate streamer, so that
the same frames can go to two places: the video stream to the server, and
code here that looks at them (finding the dock, for example).

The stream gets JPEGs from the Pi's hardware encoder. Vision code gets a
second, small, uncompressed picture that the camera delivers alongside.
"""

from __future__ import annotations

import logging
import threading
from typing import Any

from tiny_http_streamer.config import Config as StreamConfig
from tiny_http_streamer.sources import CameraError, FrameSource, OnFailure, OnFrame
from tiny_http_streamer.sources import create as create_other_source
from tiny_http_streamer.sources.picamera import PiCamera, has_pi_camera

log = logging.getLogger("microcat.camera")

VISION_SIZE = (320, 240)
AUTOFOCUS_CONTINUOUS = 2  # libcamera's AfModeEnum.Continuous


def vision_size(config: StreamConfig) -> tuple[int, int]:
    """The size of the picture for vision code. It cannot be larger than the stream's."""
    return min(VISION_SIZE[0], config.width), min(VISION_SIZE[1], config.height)


class _TwoStreamPiCamera(PiCamera):
    """The streamer's Pi camera, with a small second stream for vision code."""

    def _video_configuration(self, camera: Any) -> Any:
        config = self.config
        controls: dict[str, Any] = {"FrameRate": config.fps}
        # Camera Module 3 has a focus motor. Let it follow the scene, so that
        # both the room and the dock a few centimetres away come out sharp.
        if "AfMode" in camera.camera_controls:
            controls["AfMode"] = AUTOFOCUS_CONTINUOUS
        return camera.create_video_configuration(
            main={"size": (config.width, config.height)},
            lores={"size": vision_size(config), "format": "YUV420"},
            controls=controls,
        )


class Camera(FrameSource):
    """The Pi camera, open while the stream or any vision code needs it.

    The streamer uses it through ``start`` and ``stop``, like any frame
    source. Vision code brackets its work with ``hold`` and ``release`` and
    calls ``capture`` in between.
    """

    description = "Raspberry Pi camera"

    _pi: _TwoStreamPiCamera
    _lock: threading.Lock
    _sink: OnFrame | None
    _on_failure: OnFailure | None
    _holders: int
    _open: bool

    def __init__(self, config: StreamConfig) -> None:
        self._pi = _TwoStreamPiCamera(config)
        self._lock = threading.Lock()
        self._sink = None
        self._on_failure = None
        self._holders = 0
        self._open = False

    def start(self, on_frame: OnFrame, on_failure: OnFailure) -> None:
        with self._lock:
            self._sink = on_frame
            self._on_failure = on_failure
            self._ensure_open()

    def stop(self) -> None:
        with self._lock:
            self._sink = None
            self._on_failure = None
            self._close_if_unused()

    def hold(self) -> None:
        """Keep the camera open, whether or not anyone is watching the stream."""
        with self._lock:
            self._holders += 1
            try:
                self._ensure_open()
            except CameraError:
                self._holders -= 1
                raise

    def release(self) -> None:
        """Undo one ``hold``."""
        with self._lock:
            self._holders = max(0, self._holders - 1)
            self._close_if_unused()

    def capture(self) -> Any:
        """The newest small picture, as a grayscale numpy array (normally 240 rows by 320).

        That is what OpenCV's detectors take. Only works while the camera is open.
        """
        camera = self._pi.camera
        if camera is None:
            raise CameraError("The camera is closed. Call hold() before capture().")
        width, height = vision_size(self._pi.config)
        # The camera delivers brightness first, then colour at half size. The
        # brightness part alone is the grayscale picture.
        return camera.capture_array("lores")[:height, :width]

    def _ensure_open(self) -> None:
        if not self._open:
            self._pi.start(self._forward, self._failed)
            self._open = True

    def _close_if_unused(self) -> None:
        if self._open and self._sink is None and self._holders == 0:
            self._open = False
            self._pi.stop()

    # The two callbacks below run on the camera's thread.

    def _forward(self, frame: bytes) -> None:
        sink = self._sink
        if sink is not None:
            sink(frame)

    def _failed(self, error: Exception) -> None:
        on_failure = self._on_failure
        if on_failure is not None:
            on_failure(error)


def _has_picamera2() -> bool:
    """True on a Raspberry Pi set up for camera modules."""
    try:
        import picamera2  # type: ignore[import-not-found]  # noqa: F401
    except Exception:
        return False
    return True


def create(config: StreamConfig) -> FrameSource:
    """The camera for this machine, as the stream settings say.

    On a Raspberry Pi that is the camera module, also when none is found. The
    robot then still runs and can be driven, and whoever opens the video is
    told what is wrong, instead of the robot being unreachable over a loose cable.
    """
    if config.source == "picamera":
        return Camera(config)
    if config.source == "auto":
        if has_pi_camera():
            return Camera(config)
        if _has_picamera2():
            log.warning(
                "No camera module was found, so there will be no video. Check the "
                "ribbon cable and restart the Pi."
            )
            return Camera(config)
    return create_other_source(config)
