"""Thermal measurement commands for Topotek.

This module provides functions to query temperature data and control thermal settings:
- Point/region temperature query (TMP)
- Two-speed temperature measurement range (TMR)
- Coordinate conversion between display and protocol resolution (640x512)

Protocol sections:
- 5.12.3 (Point Temperature Measurement and Zone Temperature Measurement)
- 5.12.4 (Two-speed temperature measurement)

Response formats:
- 5.12.1: max temperature point and center point temperature (320x256)
- 5.12.2: max, min, center temperatures (320x256)
- 5.12.3: region average temperature (640x512)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
from typing import Any, Dict, Optional, Tuple

from topotek_protocol import build_command

# Fixed protocol resolution for region queries (section 5.12.3)
PROTOCOL_WIDTH = 640
PROTOCOL_HEIGHT = 512


# ----------------------------------------------------------------------
# Coordinate conversion helpers
# ----------------------------------------------------------------------
def to_protocol_coords(x: float, y: float, disp_w: int, disp_h: int) -> Tuple[int, int]:
    """
    Convert display coordinates (x, y) to protocol coordinates (0-640, 0-512).

    Args:
        x, y: Pixel coordinates in display space.
        disp_w, disp_h: Display dimensions.

    Returns:
        Tuple (protocol_x, protocol_y).
    """
    px = int(round(x * PROTOCOL_WIDTH / disp_w))
    py = int(round(y * PROTOCOL_HEIGHT / disp_h))
    return px, py


def from_protocol_coords(
    px: int, py: int, disp_w: int, disp_h: int
) -> Tuple[float, float]:
    """
    Convert protocol coordinates (0-640, 0-512) back to display coordinates.

    Args:
        px, py: Protocol coordinates.
        disp_w, disp_h: Display dimensions.

    Returns:
        Tuple (display_x, display_y).
    """
    x = px * disp_w / PROTOCOL_WIDTH
    y = py * disp_h / PROTOCOL_HEIGHT
    return x, y


def to_protocol_region(
    x: float, y: float, w: float, h: float, disp_w: int, disp_h: int
) -> Tuple[int, int, int, int]:
    """
    Convert display region (top-left corner, width, height) to protocol region.

    Returns:
        Tuple (protocol_x, protocol_y, protocol_width, protocol_height).
    """
    px, py = to_protocol_coords(x, y, disp_w, disp_h)
    pw = int(round(w * PROTOCOL_WIDTH / disp_w))
    ph = int(round(h * PROTOCOL_HEIGHT / disp_h))
    return px, py, pw, ph


# ----------------------------------------------------------------------
# TMP - Point/region temperature query (section 5.12.3)
# ----------------------------------------------------------------------
def build_query_temperature_region(
    source: str,
    x: float,
    y: float,
    w: float,
    h: float,
    disp_w: int,
    disp_h: int,
) -> str:
    """
    Request temperature measurement for a region (or point if w=h=0).

    Coordinates are given in display pixels and are automatically converted
    to the protocol's 640x512 resolution.

    Args:
        source: Source address.
        x, y: Top-left corner of the region (in display pixels).
        w, h: Width and height of the region (0 for point measurement).
        disp_w, disp_h: Display dimensions (e.g., 1920, 1080).

    Returns:
        ASCII command string.

    Example:
        >>> build_query_temperature_region('P', 960, 540, 60, 60, 1920, 1080)
        '#tp P D 12 r TMP 300 300 03 03 ??'   (after conversion)
    """
    px, py, pw, ph = to_protocol_region(x, y, w, h, disp_w, disp_h)
    if not (0 <= px <= PROTOCOL_WIDTH and 0 <= py <= PROTOCOL_HEIGHT):
        raise ValueError("Converted top-left point is out of protocol range")
    if not (0 <= pw <= 64 and 0 <= ph <= 64):
        raise ValueError("Converted region width/height exceeds maximum 64")
    data = f"{px:03d}{py:03d}{pw:02d}{ph:02d}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TMP",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# TMR - Two-speed temperature measurement range (section 5.12.4)
# ----------------------------------------------------------------------
TMR_RANGES = {
    "low": "00",  # -20°C .. 150°C (default)
    "high": "01",  # -20°C .. 550°C
}


def build_set_temperature_range(source: str, range: str) -> str:
    """
    Set the temperature measurement range (two-speed mode).

    Args:
        source: Source address.
        range: 'low' (-20..150°C) or 'high' (-20..550°C).

    Returns:
        ASCII command string.
    """
    if range not in TMR_RANGES:
        raise ValueError("range must be 'low' or 'high'")
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TMR",
        data=TMR_RANGES[range],
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_temperature_range(source: str) -> str:
    """Query current temperature range setting."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TMR",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_temperature_range_response(response: str) -> Optional[str]:
    """Parse TMR response to get the range code ('00' or '01')."""
    match = re.search(r"TMR([0-9A-F]{2})", response.upper())
    if match:
        code = match.group(1)
        if code in TMR_RANGES.values():
            return code
    return None


# ----------------------------------------------------------------------
# Response parsers for temperature measurements
# ----------------------------------------------------------------------
def parse_temperature_response_1(data: str) -> Dict[str, Any]:
    """
    Parse response from command #tpDPDwTMP (section 5.12.1).

    Format: "XHXHXHYHY THTHTHTH TCTCTCTC"
    where:
        XHXHXH, YHYH are 3-digit coordinates (0..320, 0..256)
        THTHTHTH is 4-digit temperature (0.01°C)
        TCTCTC is 4-digit center temperature (0.01°C)

    Args:
        data: The data part after "TMP" (e.g., "320256 1234 5678").

    Returns:
        Dictionary with keys: hot_x, hot_y, hot_temp, center_temp.
    """
    parts = data.split()
    if len(parts) != 3:
        raise ValueError(f"Unexpected format: {data}")
    # Coordinates are 3-digit, but sometimes padded with leading zeros
    hot_x = int(parts[0][:3])
    hot_y = int(parts[0][3:6])
    hot_temp = float(parts[1]) / 100.0
    center_temp = float(parts[2]) / 100.0
    return {
        "hot_x": hot_x,
        "hot_y": hot_y,
        "hot_temp": hot_temp,
        "center_temp": center_temp,
    }


def parse_temperature_response_2(data: str) -> Dict[str, Any]:
    """
    Parse response from command #tPDP16TMP (section 5.12.2).

    Format: "XHXHXHYHYH THTHTHTH XLXLXLYLYL TLTLLTLT TATATATA"
    where coordinates are 3-digit (0..320, 0..256) and temperatures are 4-digit (0.1°C).

    Args:
        data: The data part after "TMP" (e.g., "320256 1234 320256 5678 9012").

    Returns:
        Dictionary with keys: hot_x, hot_y, hot_temp, cold_x, cold_y, cold_temp, center_temp.
    """
    parts = data.split()
    if len(parts) != 5:
        raise ValueError(f"Unexpected format: {data}")
    hot_x = int(parts[0][:3])
    hot_y = int(parts[0][3:6])
    hot_temp = float(parts[1]) / 10.0
    cold_x = int(parts[2][:3])
    cold_y = int(parts[2][3:6])
    cold_temp = float(parts[3]) / 10.0
    center_temp = float(parts[4]) / 10.0
    return {
        "hot_x": hot_x,
        "hot_y": hot_y,
        "hot_temp": hot_temp,
        "cold_x": cold_x,
        "cold_y": cold_y,
        "cold_temp": cold_temp,
        "center_temp": center_temp,
    }


def parse_temperature_response_3(data: str) -> Dict[str, Any]:
    """
    Parse response from command #tpDPErTMP (section 5.12.3).

    Format: "XXX YYY WW HH TTTT"
    where:
        XXX, YYY are 3-digit coordinates (0..640, 0..512)
        WW, HH are 2-digit dimensions (0..64)
        TTTT is 4-digit temperature (0.01°C)

    Args:
        data: The data part after "TMP" (e.g., "300 300 03 03 1234").

    Returns:
        Dictionary with keys: x, y, w, h, avg_temp.
    """
    parts = data.split()
    if len(parts) != 5:
        raise ValueError(f"Unexpected format: {data}")
    return {
        "x": int(parts[0]),
        "y": int(parts[1]),
        "w": int(parts[2]),
        "h": int(parts[3]),
        "avg_temp": float(parts[4]) / 100.0,
    }


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 80)
    print("\tTHERMAL MEASUREMENT COMMAND EXAMPLES (source='P' for network)")
    print("=" * 80)

    print("\n--- TMP (Region/Point Temperature Query) ---")
    cmd = build_query_temperature_region("P", 960, 540, 60, 60, 1920, 1080)
    print("\tRegion 60x60 at center:", cmd)

    print("\n--- TMR (Temperature Range) ---")
    for rng in ["low", "high"]:
        print(f"\tset {rng:4} : {build_set_temperature_range('P', rng)}")
    print("\tread         :", build_read_temperature_range("P"))

    print("\n--- Response Parsing Examples ---")
    # 5.12.1
    resp_1 = "320256 1234 5678"
    print(
        f"\tMaximum and image center temperature: '{resp_1}' -> \n\t",
        parse_temperature_response_1(resp_1),
    )

    # 5.12.2
    resp_2 = "320256 1234 320256 5678 9012"
    print(
        f"\n\tMaximum, minimum and image center temperature: '{resp_2}' -> \n\t",
        parse_temperature_response_2(resp_2),
    )

    # 5.12.3
    resp_3 = "300 300 03 03 1234"
    print(
        f"\n\tBox temperature (supported by some models): '{resp_3}' -> \n\t",
        parse_temperature_response_3(resp_3),
    )
