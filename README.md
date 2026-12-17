# RobotPi: Microcat

The software on Microcat, a small camera robot that lives in a charging dock
and is driven from a phone at nocroft.se. It is the successor of the cat
hunter, whose code is in this repo's history.

One Python process on a Raspberry Pi Zero 2 W does everything:

- sends the camera to the server as JPEG frames, using [tiny-http-streamer](../tiny-http-streamer) as a library,
- takes joystick commands from the server and drives the two motors,
- reports the battery (Waveshare UPS HAT, read over I2C),
- honks, by making the motors hum.

The server is [nocroft-backend](../nocroft-backend) and the page with the
joystick is in [nocroft-se](../nocroft-se). The robot only makes outbound
connections, so it works from behind any home router.

The 3D models are in [design/](design/).

> Tested on a Raspberry Pi Zero W with the UPS HAT: the connection to the
> server, the battery reading, the signals on the motor pins and the stop when
> commands end. Not tested yet: the camera (none was plugged in properly at
> the time), real motors on the pins, and how the honk sounds.

## Install on the Pi

Raspberry Pi OS Bookworm or newer.

```sh
sudo raspi-config nonint do_i2c 0        # turn I2C on, for the battery monitor
sudo apt install -y python3-picamera2 python3-gpiozero python3-lgpio i2c-tools git
sudo reboot
```

Then check that the UPS HAT answers. One address should show, normally `43`:

```sh
i2cdetect -y 1
```

An empty grid means the HAT's spring pins are not touching the Pi. Tighten
the screws. (Over ssh the command may need its full path, `/usr/sbin/i2cdetect`.)

Check that the camera is found too:

```sh
rpicam-hello --list-cameras
```

"No cameras available" means the ribbon cable is not seated, or is the wrong
way round. The Pi only looks for a camera when it starts, so reboot after
fixing it. The robot runs without a camera, and the page then shows no video.

Check out this repo and tiny-http-streamer next to each other, and install
both into one virtualenv. `--system-site-packages` lets it use the camera and
GPIO libraries that `apt` installed.

```sh
git clone git@github.com:pontusstjerna/tiny-http-streamer.git
git clone git@github.com:pontusstjerna/RobotPi.git
cd RobotPi
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -e ../tiny-http-streamer -e ".[pi]"
echo "STREAM_SECRET=<the server's STREAM_SECRET>" > .env && chmod 600 .env
```

Try it:

```sh
.venv/bin/microcat --check     # prints the settings and one battery reading
.venv/bin/microcat             # runs the robot
```

To run it at boot, see the comment at the top of [microcat.service](microcat.service).

## Wiring

GPIO numbers, not pin numbers. All of them can be changed in `.env`.

| Signal | GPIO | Setting |
|---|---|---|
| Left motor forward (H-bridge IN1) | 12 | `MOTOR_LEFT_PINS=12,13` |
| Left motor backward (IN2) | 13 | |
| Right motor forward (IN3) | 18 | `MOTOR_RIGHT_PINS=18,19` |
| Right motor backward (IN4) | 19 | |
| Battery monitor (INA219, I2C address 0x43) | 2 and 3 | through the HAT's spring pins |

A wheel that turns the wrong way: swap its two numbers in `.env`. The robot
turning the wrong way: swap the two lines.

## Settings

In the environment or in `.env`. Only `STREAM_SECRET` is required.
[example.env](example.env) lists them all with their defaults. The ones that
will need tuning on the real robot:

| Setting | Default | |
|---|---|---|
| `MOTOR_LEFT_TRIM`, `MOTOR_RIGHT_TRIM` | `1.0` | Lower the faster side until the robot drives straight. |
| `MOTOR_MIN_DUTY` | `0.0` | The duty where the wheels just start to turn. The joystick's travel is fitted above it. |
| `TURN_GAIN` | `0.5` | How hard the joystick's sideways axis turns. |
| `DRIVE_TIMEOUT_MS` | `300` | The motors stop if no drive command arrives for this long. |
| `HONK_DUTY` | `0.2` | Loudness of the honk. Too high and the robot twitches. |
| `BATTERY_SHUNT_OHMS` | `0.01` | The measuring resistor on the UPS HAT. If the current reads ten times off, this is why. |

## How it drives

The page sends the joystick position about 15 times a second while it is
off-centre: `x` (right is positive) and `y` (forward is positive), each from
-1 to 1.

- Straight up is full speed ahead.
- Straight sideways spins on the spot, at half speed with the default `TURN_GAIN`.
- A diagonal is a gentle curve: the outer wheel at full speed and the inner at a third.
- Left is always anticlockwise, also in reverse, so the picture pans the way the joystick points.

The motors stop when the commands stop coming, whatever the reason: the
joystick let go, the browser closed, the connection lost.

## The battery

The INA219 on the UPS HAT measures the battery's voltage and the current in
or out of it. The robot reports, five times a second while someone has the
page open:

| | |
|---|---|
| `voltage` | Battery voltage. |
| `percent` | Estimated from the voltage, for one lithium polymer cell. It reads high while charging and low while driving. |
| `charging` | Current is flowing into the battery. This is how the page shows that the dock's contacts touch. |
| `docked` | Charging, or full and not draining: the dock carries the load. |
| `current_ma`, `power_w`, `shunt_mv` | The rest of what the INA219 measures. |

The processor temperature and the WiFi signal strength go along.

## The camera and OpenCV

The camera belongs to this process, not to a separate streamer, so that code
here can look at the frames too. [microcat/camera.py](microcat/camera.py) asks
the camera for two pictures at once: the JPEG stream for the server, and a
small uncompressed one for vision code.

```python
camera.hold()                 # keep the camera open, watched or not
gray = camera.capture()       # 320x240 grayscale numpy array, ready for OpenCV
camera.release()
```

Nothing uses this yet.

## Develop without the robot

On any machine with Python 3.11 or newer:

```sh
python3 -m venv .venv
.venv/bin/pip install -e "../tiny-http-streamer[usb]" -e ".[dev]"
.venv/bin/pytest
```

To drive a pretend robot from the real page, run nocroft-backend locally and
point the robot at it:

```sh
STREAM_SECRET=<the local backend's> STREAM_SERVER=http://127.0.0.1:8080 \
  .venv/bin/microcat --fake --verbose
```

`--fake` uses pretend motors and battery, and a generated test picture as
the camera. `--verbose` logs every change of wheel speed.

## Protocol

The robot opens `wss://<server>/api/devices/robot?name=microcat` with the
header `Authorization: Bearer <STREAM_SECRET>`, beside the camera connection
that tiny-http-streamer documents. All messages are JSON text.

| Direction | Message | |
|---|---|---|
| to robot | `{"type": "drive", "x": 0.0, "y": 1.0}` | Joystick position. |
| to robot | `{"type": "honk"}` | |
| to robot | `{"type": "driver", "connected": true}` | Whether anyone has the page open. Decides how often status is sent. |
| from robot | `{"type": "status", "battery": {...}, "uptime_s": 12, ...}` | `battery` is null, with a `battery_error`, when the monitor does not answer. |
