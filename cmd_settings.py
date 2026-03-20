"""Video stream configuration commands for Topotek.

This module provides functions to configure video stream properties:
- Resolution (VID) - set and query image resolution for video/photo/RTSP
- Bitrate (BIT) - set and query video bitrate (Mbps or kbps)
- Encoding (ENT) - set H.264/H.265 for streams
- Flip/Mirror (ROT) - rotate image 0° or 180°

Protocol sections:
- 5.3 (VID - Resolution)
- 5.4 (BIT - Bitrate)
- 5.17 (ENT - Encoding method)
- 5.6 (ROT - Flip/Mirror)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
from typing import Optional, Union

from topotek_protocol import build_command

# ----------------------------------------------------------------------
# VID - Resolution (section 5.3)
# ----------------------------------------------------------------------
VID_STREAM_TYPES = {
    "video": 0,
    "photo": 1,
    "live": 2,
}

RESOLUTIONS = {
    "3840x2160": 0,
    "1920x1080": 1,
    "1280x720": 2,
    "640x480": 3,
}


def build_set_resolution(source: str, stream: str, resolution: str) -> str:
    """
    Set resolution for a specific stream.

    Args:
        source: Source address.
        stream: 'video', 'photo', or 'live'.
        resolution: One of the keys in RESOLUTIONS.

    Returns:
        ASCII command string.
    """
    if stream not in VID_STREAM_TYPES:
        raise ValueError(f"stream must be {list(VID_STREAM_TYPES.keys())}")
    if resolution not in RESOLUTIONS:
        raise ValueError(f"resolution must be {list(RESOLUTIONS.keys())}")
    data = f"{VID_STREAM_TYPES[stream]}{RESOLUTIONS[resolution]}"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="VID",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_resolution(source: str) -> str:
    """Read current resolution settings."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="VID",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_resolution_response(response: str) -> Optional[dict]:
    """
    Parse VID response.

    Response format: "#tp D U 2 r VID xy CR"
    where x = stream type (0-2), y = resolution code (0-3).

    Returns dict with 'stream_type' and 'resolution' (codes and names), or None.
    """
    match = re.search(r"VID([0-9A-F]{2})", response.upper())
    if match:
        hex_val = match.group(1)
        if len(hex_val) == 2:
            stream_val = int(hex_val[0], 16)
            res_val = int(hex_val[1], 16)
            stream_name = next(
                (k for k, v in VID_STREAM_TYPES.items() if v == stream_val), None
            )
            res_name = next((k for k, v in RESOLUTIONS.items() if v == res_val), None)
            return {
                "stream_code": stream_val,
                "resolution_code": res_val,
                "stream_name": stream_name,
                "resolution_name": res_name,
            }
    return None


# ----------------------------------------------------------------------
# BIT - Bitrate control (section 5.4)
# ----------------------------------------------------------------------
BIT_STREAM_TYPES = {
    "main": 0,
    "second": 1,
}


def build_set_bitrate(source: str, stream: str, rate: Union[int, float]) -> str:
    """
    Set bitrate for a video stream.

    The protocol supports two modes:
        - Preset Mbps (1..8) - data format: f"{stream}{rate}"
        - K-mode (kbps, value >= 50) - data format: f"{stream}K{rate:05d}"

    Args:
        source: Source address.
        stream: 'main' or 'second'.
        rate: Bitrate:
            - If 1..8: preset Mbps (e.g., 4 = 4 Mbps)
            - If >=50: kbps (e.g., 1234 = 1234 kbps)

    Returns:
        ASCII command string (frame header "#tp").

    Example:
        >>> build_set_bitrate('P', 'main', 4)
        '#tp P D 3 w BIT 04 ??'
    """
    if stream not in BIT_STREAM_TYPES:
        raise ValueError(f"stream must be {list(BIT_STREAM_TYPES.keys())}")
    if 1 <= rate <= 8:
        data = f"{BIT_STREAM_TYPES[stream]}{int(rate):d}"
    elif rate >= 50:
        data = f"{BIT_STREAM_TYPES[stream]}K{int(rate):05d}"
    else:
        raise ValueError("rate must be 1..8 (Mbps) or >=50 (kbps)")
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="BIT",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_bitrate(source: str) -> str:
    """Query current bitrate settings."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="BIT",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_bitrate_response(response: str) -> Optional[str]:
    """Extract the raw bitrate data (e.g., "04" or "1K01234") from response."""
    match = re.search(r"BIT([0-9A-Z]+)", response.upper())
    return match.group(1) if match else None


# ----------------------------------------------------------------------
# ENT - Encoding control (section 5.17)
# ----------------------------------------------------------------------
ENT_STREAMS_TYPES = {
    "main": 0,
    "second": 1,
    "main_record": 2,
    "second_record": 3,
}
CODECS = {
    "h264": 0,
    "h265": 1,
}


def build_set_encoding(source: str, stream_type: str, codec: str) -> str:
    """
    Set encoding method (H.264/H.265) for a specific stream.

    Args:
        source: Source address.
        stream_type: 'main', 'second', 'main_record', 'second_record'.
        codec: 'h264' or 'h265'.

    Returns:
        ASCII command string (frame header "#tp").

    Example:
        >>> build_set_encoding('P', 'stream0', 'h264')
        '#tp P D 2 w ENT 00 ??'
    """
    if stream_type not in ENT_STREAMS_TYPES:
        raise ValueError(f"stream_type must be {list(ENT_STREAMS_TYPES.keys())}")
    if codec not in CODECS:
        raise ValueError(f"codec must be {list(CODECS.keys())}")
    data = f"{ENT_STREAMS_TYPES[stream_type]}{CODECS[codec]}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="ENT",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_encoding(source: str) -> str:
    """Query current encoding settings."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="ENT",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_encoding_response(response: str) -> Optional[dict]:
    """Parse ENT response to get stream type and codec."""
    match = re.search(r"ENT([0-9A-F]{2})", response.upper())
    if match:
        hex_val = match.group(1)
        if len(hex_val) == 2:
            stream_val = int(hex_val[0], 16)
            codec_val = int(hex_val[1], 16)
            stream_name = next(
                (k for k, v in ENT_STREAMS_TYPES.items() if v == stream_val), None
            )
            codec_name = next((k for k, v in CODECS.items() if v == codec_val), None)
            return {
                "stream_code": stream_val,
                "codec_code": codec_val,
                "stream_name": stream_name,
                "codec_name": codec_name,
            }
    return None


# ----------------------------------------------------------------------
# ROT - Flip/Mirror (section 5.6)
# ----------------------------------------------------------------------
ROT_ANGLES = {
    "0": "00",
    "180": "02",
}


def build_set_image_rotation(source: str, mode: str) -> str:
    """
    Set image rotation (flip/mirror).

    Args:
        source: Source address.
        mode: '0' for normal, '180' for 180° rotation.

    Returns:
        ASCII command string.
    """
    if mode not in ROT_ANGLES:
        raise ValueError("mode must be '0' or '180'")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="ROT",
        data=ROT_ANGLES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_image_rotation(source: str) -> str:
    """Query current rotation setting."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="ROT",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_rotation_response(response: str) -> Optional[str]:
    """Parse ROT response to get mode code ('00' or '02')."""
    match = re.search(r"ROT([0-9A-F]{2})", response.upper())
    if match:
        code = match.group(1)
        if code in ROT_ANGLES.values():
            return code
    return None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 80)
    print("\tVIDEO STREAM SETTINGS COMMAND EXAMPLES (source='P' for network)")
    print("=" * 80)

    print("\n--- VID (Resolution) ---")
    for stream in ["video", "photo", "live"]:
        for res in ["1920x1080", "1280x720"]:
            print(f"\t{stream:6} {res:10} : {build_set_resolution('P', stream, res)}")
    print("\tread              :", build_read_resolution("P"))

    print("\n--- BIT (Bitrate) ---")
    print("\tset 4 Mbps (Main):", build_set_bitrate("P", "main", 4))
    print("\tset 1234 kbps (Second):", build_set_bitrate("P", "second", 1234))
    print("\tread:", build_read_bitrate("P"))

    print("\n--- ENT (Encoding) ---")
    print(
        "  set h.264 (Main @ Record):", build_set_encoding("P", "main_record", "h264")
    )
    print("\tset h.265 (Second):", build_set_encoding("P", "second", "h265"))
    print("\tread:", build_read_encoding("P"))

    print("\n--- ROT (Flip/Mirror) ---")
    for mode in ["0", "180"]:
        print(f"\t{mode:>3}° : {build_set_image_rotation('P', mode)}")
    print("\tread :", build_read_image_rotation("P"))
