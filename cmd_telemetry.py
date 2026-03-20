"""Telemetry commands for Topotek.

This module provides functions to send telemetry data and control laser ranging:
- GPS data (individual components or combined binary)
- UAV attitude (yaw, pitch, roll, speed, path angle)
- Laser ranging control and result parsing
- Target solution parsing (after ranging)

Protocol sections:
- 5.8.1 (Longitude - LON)
- 5.8.2 (Latitude - LAT)
- 5.8.3 (Altitude - ALT)
- 5.8.4 (Heading - AZI)
- 5.8.5 (GPS - combined binary)
- 5.8.6 (UAV attitude)
- 5.8.7 (Target Solution)
- 5.9 (Laser ranging)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
import struct
from typing import Any, Dict, Optional, Union

from topotek_protocol import build_command


# ----------------------------------------------------------------------
# Individual GPS commands (sections 5.8.1-8.4)
# ----------------------------------------------------------------------
def build_set_longitude(
    source: str, east_west: str, degrees: int, minutes: float
) -> str:
    """
    Set longitude individually.

    Data format: first character 'E' or 'W', followed by dddmm.mmmm
    (degrees and minutes with 4 decimal places).

    Args:
        source: Source address.
        east_west: 'E' or 'W'.
        degrees: 0..180 (degrees).
        minutes: 0..59.9999 (minutes, as float).

    Returns:
        ASCII command string.

    Example:
        >>> build_set_longitude('P', 'E', 120, 12.3456)
        '#tp P D 11 w LON E12012.3456 ??'
    """
    if east_west not in ("E", "W"):
        raise ValueError("east_west must be 'E' or 'W'")
    if not (0 <= degrees <= 180):
        raise ValueError("degrees must be 0..180")
    if not (0 <= minutes < 60):
        raise ValueError("minutes must be 0..59.9999")
    data = f"{east_west}{degrees:03d}{minutes:07.4f}"  # e.g., "E12012.3456"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="LON",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_set_latitude(
    source: str, north_south: str, degrees: int, minutes: float
) -> str:
    """
    Set latitude individually.

    Data format: first character 'N' or 'S', followed by ddmm.mmmm
    (degrees and minutes with 4 decimal places).

    Args:
        source: Source address.
        north_south: 'N' or 'S'.
        degrees: 0..90 (degrees).
        minutes: 0..59.9999 (minutes).

    Returns:
        ASCII command string.

    Example:
        >>> build_set_latitude('P', 'N', 30, 18.3740)
        '#tp P D 10 w LAT N3018.3740 ??'
    """
    if north_south not in ("N", "S"):
        raise ValueError("north_south must be 'N' or 'S'")
    if not (0 <= degrees <= 90):
        raise ValueError("degrees must be 0..90")
    if not (0 <= minutes < 60):
        raise ValueError("minutes must be 0..59.9999")
    data = f"{north_south}{degrees:02d}{minutes:07.4f}"  # e.g., "N3018.3740"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="LAT",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_set_altitude(source: str, altitude: float) -> str:
    """
    Set altitude about sea level individually.

    Data format: value in meters with one decimal, range -9999.9 to 9999.9.

    Args:
        source: Source address.
        altitude: Altitude in meters.

    Returns:
        ASCII command string.

    Example:
        >>> build_set_altitude('P', 500.0)
        '#tp P D 5 w ALT 0500.0 ??'
    """
    if not (-9999.9 <= altitude <= 9999.9):
        raise ValueError("altitude must be -9999.9..9999.9")
    data = f"{altitude:06.1f}".strip()
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="ALT",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_set_heading(source: str, heading: float) -> str:
    """
    Set ground heading individually, using true north as reference.

    Data format: 000.0 to 359.9 degrees, with one decimal.

    Args:
        source: Source address.
        heading: Heading in degrees (true north reference).

    Returns:
        ASCII command string.

    Example:
        >>> build_set_heading('P', 270.5)
        '#tp P D 5 w AZI 270.5 ??'
    """
    if not (0 <= heading <= 359.9):
        raise ValueError("heading must be 0..359.9")
    data = f"{heading:05.1f}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="AZI",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Combined GPS command (section 5.8.5) - little-endian binary
# ----------------------------------------------------------------------
def build_set_gps(
    yaw_deg: float,
    lon_deg: float,
    lat_deg: float,
    alt_m: float,
    source: str = "U",
    output_space_separated: bool = True,
) -> str:
    """
    Send GPS data to the system using the combined binary command.

    Values are scaled and packed as little-endian binary:
        yaw (int16)   = yaw_deg * 100
        lon (uint32)  = lon_deg * 1e7
        lat (uint32)  = lat_deg * 1e7
        alt (uint32)  = alt_m * 1000

    Args:
        yaw_deg: Yaw angle in degrees (range -180..+180).
        lon_deg: Longitude in degrees (range -180..+180).
        lat_deg: Latitude in degrees (range -90..+90).
        alt_m: Altitude in meters (range -500..10000).
        source: Source address.
        output_space_separated: Insert spaces in hex output.

    Returns:
        Hex command string (with spaces if requested).

    Example:
        >>> build_set_gps(2.70, 120.20208, 30.18374, 0.500, source='P')
        '#tp P D 12 w GPS 0E 01 06 2E D2 9D 47 01 1F D0 00 00 F4 01 ??'
    """
    yaw_val = int(round(yaw_deg * 100))
    lon_val = int(round(lon_deg * 1e7))
    lat_val = int(round(lat_deg * 1e7))
    alt_val = int(round(alt_m * 1000))

    data_bytes = struct.pack("<HIII", yaw_val, lon_val, lat_val, alt_val)
    data_hex = " ".join(f"{b:02X}" for b in data_bytes)

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="GPS",
        data=data_hex,
        data_mode="HEX",
        input_space_separated=True,
        output_format="HEX",
        output_space_separated=output_space_separated,
    )


# ----------------------------------------------------------------------
# UAV attitude command (section 5.8.6)
# ----------------------------------------------------------------------
def build_set_uav_attitude(
    yaw_deg: float,
    pitch_deg: float,
    roll_deg: float,
    speed_ms: float,
    path_angle_deg: float,
    source: str = "U",
    output_space_separated: bool = True,
) -> str:
    """
    Send UAV attitude data to the system.

    Values are scaled and packed as little-endian binary:
        yaw (int16)     = yaw_deg * 100
        pitch (int16)   = pitch_deg * 100
        roll (int16)    = roll_deg * 100
        speed (uint16)  = speed_ms * 100
        path (uint16)   = path_angle_deg * 100

    Args:
        yaw_deg: Yaw angle in degrees (0..360).
        pitch_deg: Pitch angle in degrees (-90..+90).
        roll_deg: Roll angle in degrees (-90..+90).
        speed_ms: Speed in m/s (0..200).
        path_angle_deg: Flight path angle in degrees (0..360).
        source: Source address.
        output_space_separated: Insert spaces in hex output.

    Returns:
        Hex command string.

    Example:
        >>> build_set_uav_attitude(-120.30, 15.20, -30.80, 88.90, 100.00, source='P')
        '#tp P D 14 w UAV D2 D1 ... ??'
    """
    yaw_val = int(round(yaw_deg * 100))
    pit_val = int(round(pitch_deg * 100))
    rol_val = int(round(roll_deg * 100))
    spd_val = int(round(speed_ms * 100))
    path_val = int(round(path_angle_deg * 100))

    data_bytes = struct.pack("<hhhHH", yaw_val, pit_val, rol_val, spd_val, path_val)
    data_hex = " ".join(f"{b:02X}" for b in data_bytes)

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="UAV",
        data=data_hex,
        data_mode="HEX",
        input_space_separated=True,
        output_format="HEX",
        output_space_separated=output_space_separated,
    )


# ----------------------------------------------------------------------
# Laser ranging control (section 5.9)
# ----------------------------------------------------------------------
LRF_MODES = {
    "stop": "00",  # Distance measurement stop
    "open": "01",  # Distance measurement open (continuous)
    "single": "02",  # Single measurement
    "open_output": "03",  # Continuous measurement (transmit)
}


def build_set_laser_ranging(source: str, mode: str) -> str:
    """
    Control laser ranging.

    Args:
        source: Source address.
        mode: One of 'stop', 'open', 'single', 'open_output'.

    Returns:
        ASCII command string.

    Example:
        >>> build_set_laser_ranging('P', 'single')
        '#TP P M 2 w LRF 02 ??'
    """
    if mode not in LRF_MODES:
        raise ValueError(f"mode must be {list(LRF_MODES.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",  # Lens module (ranging)
        control_bit="w",
        identifier_bit="LRF",
        data=LRF_MODES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_laser_ranging_result(data_str: str) -> Union[float, str, None]:
    """
    Parse the result string from a laser ranging measurement.

    The device sends a response like "001234" (five integer digits + one decimal)
    or "ERR" on failure. The distance is measured in meters.

    Returns:
        - If successful: float distance in meters.
        - If error: string "ERR".
        - If parsing fails: None.
    """
    data = data_str.strip()
    if data.upper().startswith("ERR"):
        return "ERR"
    if len(data) != 6:
        return None
    try:
        integer_part = int(data[:5])
        decimal_part = int(data[5])
        return integer_part + decimal_part / 10.0
    except ValueError:
        return None


# ----------------------------------------------------------------------
# Target solution parsing (section 5.8.7)
# ----------------------------------------------------------------------
def parse_target_longitude(response: str) -> Optional[Dict[str, Any]]:
    """
    Parse a target solution longitude response (identifier LON).

    Expected format: "#tp D U 11 w LON E 120.202080 CR" (the data part after LON
    is 11 characters: sign + degrees with 6 decimals).

    Returns:
        Dictionary with keys:
            - hemisphere: 'E' or 'W'
            - degrees: float (decimal degrees)
    """
    match = re.search(r"LON([EW]\d{3}\.\d{6})", response.upper())
    if match:
        data = match.group(1)
        hemisphere = data[0]
        deg_str = data[1:]
        try:
            degrees = float(deg_str)
            return {"hemisphere": hemisphere, "degrees": degrees}
        except ValueError:
            return None
    return None


def parse_target_latitude(response: str) -> Optional[Dict[str, Any]]:
    """
    Parse a target solution latitude response (identifier LAT).

    Expected format: "#tp D U 10 w LAT N 30.183740 CR" (the data part after LAT
    is 10 characters: sign + degrees with 6 decimals).

    Returns:
        Dictionary with keys:
            - hemisphere: 'N' or 'S'
            - degrees: float (decimal degrees)
    """
    match = re.search(r"LAT([NS]\d{2}\.\d{6})", response.upper())
    if match:
        data = match.group(1)
        hemisphere = data[0]
        deg_str = data[1:]
        try:
            degrees = float(deg_str)
            return {"hemisphere": hemisphere, "degrees": degrees}
        except ValueError:
            return None
    return None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("\tTELEMETRY COMMAND EXAMPLES (source='P' for network)")
    print("=" * 70)

    print("\n--- Individual GPS commands ---")
    print("\tLongitude (E 120°12.3456'):", build_set_longitude("P", "E", 120, 12.3456))
    print("\tLatitude (N 30°18.3740'):", build_set_latitude("P", "N", 30, 18.3740))
    print("\tAltitude (500.0 m):", build_set_altitude("P", 500.0))
    print("\tHeading (270.5°):", build_set_heading("P", 270.5))

    print("\n--- Combined GPS ---")
    print("\t", build_set_gps(2.70, 120.20208, 30.18374, 0.500, source="P"))

    print("\n--- UAV Attitude ---")
    print(
        f"\t{build_set_uav_attitude(-120.30, 15.20, -30.80, 88.90, 100.00, source='P')}"
    )

    print("\n--- Laser Ranging ---")
    for mode in ["stop", "open", "single", "open_output"]:
        print(f"\t{mode:12}: {build_set_laser_ranging('P', mode)}")
    print("\tParsing '001234' ->", parse_laser_ranging_result("001234"))

    print("\n--- Target Solution Parsing Example ---")
    lon_resp = "#tp D U 11 w LON E120.202080??"
    lat_resp = "#tp D U 10 w LAT N30.183740??"
    print(f"\tLON: '{lon_resp}' -> {parse_target_longitude(lon_resp)}")
    print(f"\tLAT: '{lat_resp}' -> {parse_target_latitude(lat_resp)}")
