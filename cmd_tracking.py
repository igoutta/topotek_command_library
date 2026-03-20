"""Tracking and object detection commands for Topotek.

This module provides functions to control target tracking and object detection:
- Enable/disable tracking (TRC)
- Stop tracking (TRC)
- Read tracker status (TRC read)
- Tracker heartbeat (TRA read)
- Send target location (LOC) - binary command
- Enable/disable object detection UDP output (FED)
- Parse ODR (Object Detection Result) responses
- Parse tracking status and heartbeat responses

Protocol sections:
- 1 (Enable Tracking Function - TRC write 02)
- 2 (Target Tracking Function - LOC)
- 3 (Get Tracker Status - TRC read)
- 4 (Get Tracker Heartbeat - TRA read)
- 5 (Stop Tracking - TRC write 01)
- 6 (Exit Tracking Function - TRC write 00)
- 7 (Tracking Result Sent to External - OFT) - not implemented yet
- 8 (Object Detection Result Sent to External - ODR)
- 9 (Enable/Disable Object Detection Output - FED)

Important notes:
- LOC command uses binary data in big-endian format.
- All coordinates are converted to a normalized 2000-unit space with origin at image center.
- ODR responses are binary with little-endian fields.

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
import struct
from typing import Any, Dict, List, Optional, Tuple

from topotek_protocol import build_command

# ----------------------------------------------------------------------
# TRC - Tracking control (sections 1, 5, 6)
# ----------------------------------------------------------------------
TRC_ENABLE = "02"  # Start detection (tracking ready)
TRC_STOP = "01"  # Stop tracking but keep detection
TRC_EXIT = "00"  # Disable tracking completely


def build_enable_tracking(source: str) -> str:
    """Enable tracking function (start detection)."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_ENABLE,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_stop_current_tracking(source: str) -> str:
    """Stop current tracking but keep detection active (wait for target)."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_STOP,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_disable_tracking(source: str) -> str:
    """Exit tracking function completely (stop detection)."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_EXIT,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_tracking_status(source: str) -> str:
    """
    Query tracker status.

    Response data: two ASCII digits:
        first digit = tracking mode (0 = point tracking)
        second digit = status:
            0 - Tracking off
            1 - Waiting to select target
            2 - Tracking in progress
            3 - Tracking temporarily lost
            4 - This camera does not support tracking

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TRC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# TRA - Tracker heartbeat (section 4)
# ----------------------------------------------------------------------
def build_query_tracker_heartbeat(source: str) -> str:
    """
    Send heartbeat to check if tracker is alive.

    Should be sent every 1-3 seconds during tracking.
    Response "11" indicates normal operation. (e.g. #TPDP2rTRA1148)

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TRA",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# LOC - Target location (section 2) - binary command
# ----------------------------------------------------------------------
def convert_to_loc_parameters(
    center_x: int,
    center_y: int,
    box_w: int,
    box_h: int,
    image_w: int = 1920,
    image_h: int = 1080,
    fuzzy_click: bool = True,
) -> Tuple[int, int, int, int, int]:
    """
    Convert pixel coordinates to LOC protocol parameters.

    The protocol uses a normalized coordinate system:
    - Image center is origin (0,0)
    - X range [-1000, 1000] (right positive)
    - Y range [-1000, 1000] (down positive)

    Args:
        center_x, center_y: Pixel coordinates of the box center.
        box_w, box_h: Box width and height in pixels.
        image_w, image_h: Image dimensions (default 1920x1080).
        fuzzy_click: Enable fuzzy click (system checks nearby detections).

    Returns:
        Tuple (x, y, w, h, descriptor) ready for packing.
    """
    x = round(2000 * center_x / image_w - 1000)
    y = round(2000 * center_y / image_h - 1000)
    w = round(2000 * box_w / image_w)
    h = round(2000 * box_h / image_h)
    descriptor = 8 if fuzzy_click else 0
    return x, y, w, h, descriptor


def build_set_target_tracking(
    source: str,
    center_x: int,
    center_y: int,
    box_w: int,
    box_h: int,
    image_w: Optional[int] = None,
    image_h: Optional[int] = None,
    main_w: int = 1920,
    main_h: int = 1080,
    fuzzy_click: bool = True,
    output_space_separated: bool = True,
) -> str:
    """
    Send a target location to start tracking (LOC command).

    The data is packed as 5 big-endian signed shorts (x, y, w, h, descriptor)
    and sent as binary data. The command uses header "#tp".

    If the input coordinates come from a display with a different resolution than
    the camera, you can provide the display dimensions (image_w, image_h).
    The coordinates will be scaled to the camera's native resolution before conversion.
    If no display dimensions are given, the inputs are assumed to be already in
    camera pixel coordinates.

    Args:
        source: Source address.
        center_x, center_y: Pixel coordinates of the box center (in display or camera space).
        box_w, box_h: Box width and height in pixels (in display or camera space).
        image_w, iamge_h: Optional display resolution to scale from.
        main_width, main_h: Camera's native resolution (default 1920x1080).
        fuzzy_click: Enable fuzzy click (check for nearby detections).
        output_space_separated: If True, hex output has spaces.

    Returns:
        Hex command string (space-separated by default).

    Example:
        >>> # Coordinates from a 1920x1080 display, camera also 1920x1080
        >>> build_set_target_tracking('P', 960, 540, 128, 128, fuzzy_click=True)
        '#tp P D 10 w LOC 00 00 00 00 00 80 00 80 00 08 ??'

        >>> # Coordinates from a 1280x720 display, camera is 1920x1080
        >>> build_set_target_tracking('P', 640, 360, 64, 64,
        ...                           image_w=1280, image_h=720,
        ...                           main_w=1920, main_h=1080)
    """
    # Scale from display to camera if display dimensions are given
    if image_w is not None and image_h is not None:
        # Check both or none
        if (image_w is None) != (image_h is None):
            raise ValueError("Both image_w and image_h must be provided")
        # Scale coordinates
        center_x = int(round(center_x * main_w / image_w))
        center_y = int(round(center_y * main_h / image_h))
        box_w = int(round(box_w * main_w / image_w))
        box_h = int(round(box_h * main_h / image_h))

    params = convert_to_loc_parameters(
        center_x, center_y, box_w, box_h, main_w, main_h, fuzzy_click
    )
    # Pack as big-endian signed shorts (">h" for each)
    packed = b"".join(struct.pack(">h", v) for v in params)
    data_hex = " ".join(f"{b:02X}" for b in packed)
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="LOC",
        data=data_hex,
        data_mode="HEX",  # binary data in hex form
        input_space_separated=True,
        output_format="HEX",
        output_space_separated=output_space_separated,
    )


# ----------------------------------------------------------------------
# FED - Object detection output (section 9)
# ----------------------------------------------------------------------
FED_ENABLE = "10"
FED_DISABLE = "20"


def build_enable_object_detection_output(source: str, enable: bool) -> str:
    """Enable or disable UDP output of object detection results."""
    data = FED_ENABLE if enable else FED_DISABLE
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="FED",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# ODR - Object Detection Result parser (section 8)
# ----------------------------------------------------------------------
"""
Structure of ODR response (binary, little-endian for multi-byte fields):
Header: "#tP" (3 bytes)
srcAdd: 'D' (1 byte)
dstAdd: 'P' (1 byte)
msgLen: 1 byte (length from object_detect_num to end of data, excluding CRC)
controlFlag: 'w' (1 byte)
cmdKey: "ODR" (3 bytes)
object_detect_num: 1 byte (number of objects, 0-255)
For each object:
    x: short (2 bytes, signed) - top-left X coordinate
    y: short (2 bytes, signed) - top-left Y coordinate
    w: short (2 bytes, unsigned) - width
    h: short (2 bytes, unsigned) - height
    label_id: short (2 bytes, unsigned) - object class ID
    confidence: short (2 bytes, unsigned) - scaled by 10000 (4 decimal places)
crc: 2 bytes
"""


def parse_object_detection_results(data_bytes: bytes) -> List[Dict[str, Any]]:
    """
    Parse the binary ODR response (after the identifier) into a list of detections.

    The ODR response is sent from the device when object detection output is enabled.
    It consists of:
        - 1 byte: number of objects (N)
        - For each object: 6 little-endian shorts (x, y, w, h, label_id, confidence*10000)

    Args:
        data_bytes: Raw bytes starting from object_detect_num.

    Returns:
        List of dicts with keys: x, y, w, h, label_id, confidence (float 0..1).

    Raises:
        ValueError if data is too short.
    """
    if len(data_bytes) < 1:
        raise ValueError("Data too short: missing object count")
    num = data_bytes[0]
    offset = 1
    detections = []
    for _ in range(num):
        if offset + 12 > len(data_bytes):
            raise ValueError(
                f"Incomplete data: expected {12} bytes for object, got {len(data_bytes) - offset}"
            )
        x, y, w, h, label, conf_scaled = struct.unpack_from(
            "<hhhhhh", data_bytes, offset
        )
        detections.append(
            {
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "label_id": label,
                "confidence": conf_scaled / 10000.0,
            }
        )
        offset += 12
    return detections


# ----------------------------------------------------------------------
# Response parsers for ASCII responses
# ----------------------------------------------------------------------
def parse_tracking_status(response: str) -> Optional[Dict[str, int]]:
    """
    Parse the response from a TRC read command.

    Expected response format: "#tp D U 2 r TRC ab CR"
    where 'a' is tracking mode (0 = point tracking) and 'b' is status.

    Args:
        response: Full ASCII response string.

    Returns:
        Dict with keys 'mode' and 'status', or None if not found.
    """
    # Look for "TRC" followed by two hex digits
    match = re.search(r"TRC([0-9A-F]{2})", response.upper())
    if match:
        hex_val = match.group(1)
        if len(hex_val) == 2:
            return {"mode": int(hex_val[0], 16), "status": int(hex_val[1], 16)}
    return None


def parse_tracker_heartbeat(response: str) -> Optional[str]:
    """
    Parse the response from a TRA read command.

    Expected response format: "#tp D U 2 r TRA xx CR"
    where 'xx' is the heartbeat data (e.g., "11" for normal).

    Args:
        response: Full ASCII response string.

    Returns:
        Two-character hex string, or None if not found.
    """
    match = re.search(r"TRA([0-9A-F]{2})", response.upper())
    if match:
        return match.group(1)
    return None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("\tTRACKING COMMAND EXAMPLES (source='P' for network)")
    print("=" * 70)

    print("\n--- TRC (Tracking Control) ---")
    print("\tEnable tracking  :", build_enable_tracking("P"))
    print("\tStop tracking    :", build_stop_current_tracking("P"))
    print("\tDisable tracking :", build_disable_tracking("P"))
    print("\tRead status      :", build_read_tracking_status("P"))

    print("\n--- TRA (Heartbeat) ---")
    print("\tHeartbeat :", build_query_tracker_heartbeat("P"))

    print("\n--- LOC (Target Tracking) ---")
    loc = build_set_target_tracking("P", 960, 540, 128, 128, fuzzy_click=True)
    print("\tTarget at center, box 128x128, fuzzy on :", loc)

    print("\n--- LOC with display scaling ---")
    loc_scaled = build_set_target_tracking(
        "P",
        640,
        360,
        64,
        64,
        main_w=1920,
        main_h=1080,
        image_w=1280,
        image_h=720,
        fuzzy_click=True,
    )
    print("\tClick at (640,360) on 1280x720 display, camera 1920x1080 :", loc_scaled)

    print("\n--- FED (Object Detection Output) ---")
    print(
        "\tEnable UDP output:", build_enable_object_detection_output("P", enable=True)
    )
    print(
        "\tDisable UDP output:", build_enable_object_detection_output("P", enable=False)
    )

    print("\n--- Response Parsing Examples ---")
    status_resp = "#tp D U 2 r TRC 12 CR"
    parsed_status = parse_tracking_status(status_resp)
    print(f"\tStatus response '{status_resp}' -> {parsed_status}")

    hb_resp = "#tp D U 2 r TRA 11 CR"
    parsed_hb = parse_tracker_heartbeat(hb_resp)
    print(f"\tHeartbeat response '{hb_resp}' -> {parsed_hb}")

    print("\n--- Object Detection Results Parsing Example (simulated) ---")
    # Simulate 2 detections: x=100,y=200,w=50,h=60,label=1,conf=9500; second: x=300,y=400,w=70,h=80,label=2,conf=8000
    sim_data = struct.pack(
        "<Bhhhhhhhhhhhh", 2, 100, 200, 50, 60, 1, 9500, 300, 400, 70, 80, 2, 8000
    )
    detections = parse_object_detection_results(sim_data)
    print("\tDetections:")
    for data in detections:
        print("\t\t", data)
