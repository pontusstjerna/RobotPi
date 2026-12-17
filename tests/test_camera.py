"""The shared camera, with a pretend picamera2."""

from __future__ import annotations

import sys
import types
from typing import Any

import pytest
from tiny_http_streamer.config import Config as StreamConfig
from tiny_http_streamer.sources import CameraError
from tiny_http_streamer.sources.pattern import TestPattern

from microcat import camera as cameras
from microcat.camera import Camera

JPEG = b"\xff\xd8 fake jpeg \xff\xd9"


class PretendArray:
    """A picture that can be cropped the way a numpy array can: ``array[:rows, :columns]``."""

    shape: tuple[int, int]

    def __init__(self, rows: int, columns: int) -> None:
        self.shape = (rows, columns)

    def __getitem__(self, crop: tuple[slice, slice]) -> PretendArray:
        rows, columns = (len(range(*part.indices(size))) for part, size in zip(crop, self.shape))
        return PretendArray(rows, columns)


class PretendPicamera2:
    """Just enough of picamera2.Picamera2 to run the camera code."""

    opened: list[PretendPicamera2] = []
    plugged_in: bool = True
    camera_controls: dict[str, Any] = {"AfMode": (0, 2, 0), "FrameRate": (1, 120, 30)}
    broken: bool = False

    configuration: dict[str, Any] | None
    output: Any
    closed: bool

    def __init__(self) -> None:
        if PretendPicamera2.broken:
            raise RuntimeError("Camera __init__ sequence did not complete.")
        self.configuration = None
        self.output = None
        self.closed = False
        PretendPicamera2.opened.append(self)

    @staticmethod
    def global_camera_info() -> list[dict[str, str]]:
        return [{"Model": "imx708", "Id": "/base/soc/i2c0mux/i2c@1/imx708@1a"}] * PretendPicamera2.plugged_in

    def create_video_configuration(self, **streams: Any) -> dict[str, Any]:
        return streams

    def configure(self, configuration: dict[str, Any]) -> None:
        self.configuration = configuration

    def start_recording(self, encoder: Any, output: Any, quality: Any = None) -> None:
        self.output = output

    def deliver(self) -> None:
        """What the hardware encoder does for every frame."""
        self.output.file.write(JPEG)

    def capture_array(self, name: str) -> PretendArray:
        assert name == "lores" and self.configuration is not None
        width, height = self.configuration["lores"]["size"]
        # YUV420: the brightness rows, then half as many rows of colour, padded wider.
        return PretendArray(height * 3 // 2, width + 64)

    def stop_recording(self) -> None:
        pass

    def close(self) -> None:
        self.closed = True


class PretendOutput:
    file: Any

    def __init__(self, file: Any) -> None:
        self.file = file


@pytest.fixture
def picamera2(monkeypatch: pytest.MonkeyPatch) -> type[PretendPicamera2]:
    PretendPicamera2.opened = []
    PretendPicamera2.broken = False
    PretendPicamera2.plugged_in = True
    quality = types.SimpleNamespace(VERY_LOW=0, LOW=1, MEDIUM=2, HIGH=3, VERY_HIGH=4)
    modules = {
        "picamera2": types.SimpleNamespace(Picamera2=PretendPicamera2),
        "picamera2.encoders": types.SimpleNamespace(MJPEGEncoder=object, Quality=quality),
        "picamera2.outputs": types.SimpleNamespace(FileOutput=PretendOutput),
    }
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)
    return PretendPicamera2


def config(**changes: Any) -> StreamConfig:
    return StreamConfig(secret="s" * 48, source="picamera", **changes)


def ignore(error: Exception) -> None:
    pass


def test_the_camera_delivers_a_stream_and_a_small_picture(picamera2: type[PretendPicamera2]) -> None:
    camera = Camera(config(fps=15))
    frames: list[bytes] = []
    camera.start(frames.append, ignore)

    (device,) = picamera2.opened
    assert device.configuration == {
        "main": {"size": (640, 480)},
        "lores": {"size": (320, 240), "format": "YUV420"},
        "controls": {"FrameRate": 15, "AfMode": 2},  # continuous autofocus, where there is one
    }
    device.deliver()
    assert frames == [JPEG]

    assert camera.capture().shape == (240, 320)  # the brightness part only, without padding

    camera.stop()
    assert device.closed
    with pytest.raises(CameraError, match="hold"):
        camera.capture()


def test_a_camera_without_a_focus_motor_is_not_asked_to_focus(
    picamera2: type[PretendPicamera2], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(picamera2, "camera_controls", {"FrameRate": (1, 120, 30)})
    camera = Camera(config())
    camera.start(lambda frame: None, ignore)
    assert picamera2.opened[0].configuration["controls"] == {"FrameRate": 10}  # type: ignore[index]
    camera.stop()


def test_a_small_stream_gets_a_small_picture_too(picamera2: type[PretendPicamera2]) -> None:
    camera = Camera(config(width=160, height=120))
    camera.hold()
    assert picamera2.opened[0].configuration["lores"]["size"] == (160, 120)  # type: ignore[index]
    assert camera.capture().shape == (120, 160)
    camera.release()


def test_the_camera_stays_open_while_anything_needs_it(picamera2: type[PretendPicamera2]) -> None:
    camera = Camera(config())
    frames: list[bytes] = []

    camera.hold()  # vision code starts looking
    (device,) = picamera2.opened
    device.deliver()
    assert frames == []  # nobody is watching the stream

    camera.start(frames.append, ignore)  # a viewer arrives: same open camera
    assert len(picamera2.opened) == 1
    device.deliver()
    assert frames == [JPEG]

    camera.stop()  # the viewer leaves, vision code carries on
    assert not device.closed
    device.deliver()
    assert frames == [JPEG]
    assert camera.capture().shape == (240, 320)

    camera.release()
    assert device.closed

    camera.start(frames.append, ignore)  # and it opens again when wanted
    assert len(picamera2.opened) == 2
    camera.stop()


def test_a_camera_that_will_not_open_leaves_nothing_held(picamera2: type[PretendPicamera2]) -> None:
    picamera2.broken = True
    camera = Camera(config())
    with pytest.raises(CameraError, match="Could not start the Pi camera"):
        camera.hold()
    with pytest.raises(CameraError):
        camera.start(lambda frame: None, ignore)

    picamera2.broken = False
    camera.start(lambda frame: None, ignore)  # a later try works
    (device,) = picamera2.opened
    camera.stop()
    assert device.closed  # with no hold left over from the failed one


def test_an_unplugged_camera_says_so_and_does_not_stop_the_robot(
    picamera2: type[PretendPicamera2],
) -> None:
    picamera2.plugged_in = False
    # On a Pi (picamera2 is installed), the camera module is still what is meant.
    camera = cameras.create(StreamConfig(secret="s" * 48, source="auto"))
    assert isinstance(camera, Camera)
    with pytest.raises(CameraError, match="ribbon cable"):
        camera.start(lambda frame: None, ignore)
    assert picamera2.opened == []


def test_off_a_pi_the_streamers_own_sources_are_used(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cameras, "has_pi_camera", lambda: False)
    monkeypatch.setattr(cameras, "_has_picamera2", lambda: False)
    assert isinstance(cameras.create(StreamConfig(secret="s" * 48, source="test")), TestPattern)
    assert not isinstance(cameras.create(StreamConfig(secret="s" * 48, source="auto")), Camera)
    monkeypatch.setattr(cameras, "has_pi_camera", lambda: True)
    assert isinstance(cameras.create(StreamConfig(secret="s" * 48, source="auto")), Camera)
    assert isinstance(cameras.create(config()), Camera)
