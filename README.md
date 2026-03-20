# Topotek Command Library

A complete Python library for controlling Topotek camera products (gimbal, lens, image processing, tracking, telemetry, thermal measurement). All commands are fully implemented based on the official protocol documentation.

## Features

- Gimbal Control – PTZ, speed mode, absolute angle (magnetic/gyro), pose acquisition, motor control, serial read.
- Lens Control – Zoom/focus (position and incremental), aperture, ATE, magnification, digital zoom.
- Image Enhancements – Day/night, picture‑in‑picture, false color, fog penetration.
- Video Stream Settings – Resolution, bitrate, encoding (H.264/H.265), flip/mirror.
- System Management – Memory card capacity, local/UTC time, system version.
- Recording & Capture – Video recording, photo capture with file index parsing.
- Tracking – Target location, tracker status, heartbeat, object detection output, ODR parsing.
- Telemetry – GPS (individual and combined), UAV attitude, laser ranging, target solution parsing.
- Thermal – Point/region temperature query, two‑speed range, response parsers.

All functions return the command string ready to be sent over UART or UDP. Parsers are included for all responses.

## Installation

Simply copy the module files into your project. No external dependencies beyond Python standard library.

~~~bash
git clone https://github.com/yourusername/topotek-cmd.git
cd topotek-cmd
~~~

## Usage

All modules import `build_command` and `signed_to_hex` from `topotek_protocol.py`.

### Example: Gimbal speed control

~~~python
from topotek_cmd import cmd_gimbal

# Yaw right at 4.5°/s over network
cmd = cmd_gimbal.build_set_gimbal_speed('P', 'Y', 4.5)
print(cmd)
# Output: #TP P G 2 w GSY 2D ??   (CRC added automatically)
~~~

### Example: Lens focus and zoom

~~~python
from topotek_cmd import cmd_lens

# Set zoom to -76, focus to 50
cmd = cmd_lens.build_set_zoom_focus_position('P', zoom_pos=-76, focus_pos=50)
print(cmd)
# Output: #tp P M 8 w ZFP FFB40032 ??
~~~

### Example: Tracking target at center

~~~python
from topotek_cmd import cmd_tracking

# Click at center of 1920x1080 screen, box 128x128, fuzzy click enabled
cmd = cmd_tracking.build_set_target_tracking('P', 960, 540, 128, 128, fuzzy_click=True)
print(cmd)
# Output: #tp P D 10 w LOC 00 00 00 00 00 80 00 80 00 08 ??
~~~

### Example: Parse ODR response

~~~python
import struct
from topotek_cmd import cmd_tracking

# Simulate ODR data
raw = struct.pack("<Bhhhhhh", 1, 100, 200, 50, 60, 1, 9500)
detections = cmd_tracking.parse_object_detection_results(raw)
print(detections)
# Output: [{'x': 100, 'y': 200, 'w': 50, 'h': 60, 'label_id': 1, 'confidence': 0.95}]
~~~

### Example: Thermal temperature query

~~~python
from topotek_cmd import cmd_thermal

# Query region 60x60 at display center (1920x1080)
cmd = cmd_thermal.build_query_temperature_region('P', 960, 540, 60, 60, 1920, 1080)
print(cmd)
# Output: #tp P D 12 r TMP 300 300 03 03 ??
~~~

## Modules

|Module|Description|
|-|-|
|`topotek_protocol.py`|Core command builder and utilities|
|`cmd_gimbal.py`|Gimbal control (PTZ, speed, angle, pose, motor)|
|`cmd_lens.py`|Lens functions (zoom, focus, aperture, magnification)|
|`cmd_image.py`|Image enhancements (day/night, PIP, colormap, fog)|
|`cmd_settings.py`|Video stream settings (resolution, bitrate, encoding)|
|`cmd_system.py`|System management (memory, time, version)|
|`cmd_recording.py`|Video recording and photo capture|
|`cmd_tracking.py`|Tracking control, target location, ODR parser|
|`cmd_telemetry.py`|GPS, UAV attitude, laser ranging|
|`cmd_thermal.py`|Thermal temperature query and range control|

## API Conventions

- Set commands: `build_set_*` – write configuration.
- Read commands: `build_read_*` – query current value (ASCII response).
- Query commands: `build_query_*` – for status reads (e.g., `build_query_tracker_heartbeat`).
- Enable commands: `build_enable_*` – turn features on/off (e.g., `build_enable_gimbal_motor`).
- Parse functions: `parse_*` – extract data from device responses.

All command functions accept a *source* parameter (*'P'* for network, *'U'* for UART). Destination addresses are hard‑coded per module.

## Response Parsing

Most modules include dedicated parsers:

- `parse_sd_card_response`
- `parse_version_response`
- `parse_resolution_response`
- `parse_bitrate_response`
- `parse_encoding_response`
- `parse_rotation_response`
- `parse_pip_response`
- `parse_colormap_response`
- `parse_fog_response`
- `parse_target_longitude` / `parse_target_latitude`
- `parse_laser_ranging_result`
- `parse_temperature_response_1`/`2`/`3`
- `parse_tracking_status`
- `parse_tracker_heartbeat`
- `parse_object_detection_results`

## License

MIT

## Contributing

Issues and pull requests are welcome. Ensure new commands follow the established naming and docstring conventions.
