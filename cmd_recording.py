"""Recording and capture commands for Topotek.

This module provides functions to control video recording and photo capture:
- Video recording start/stop/query (REC)
- Photo capture with different modes (CAP)
- Response parsing for file index feedback

Protocol sections:
- 5.1 (Video recording - REC)
- 5.2 (Take a photo - CAP)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
from typing import Optional

from topotek_protocol import build_command

# ----------------------------------------------------------------------
# REC - Video recording control (section 5.1)
# ----------------------------------------------------------------------
REC_MODES = {
    "stop": "00",  # Stop recording
    "start": "01",  # Start recording
    "toggle": "0A",  # Reverse operation (start/stop)
}


def build_set_recording(source: str, mode: str) -> str:
    """
    Control video recording.

    Args:
        source: Source address.
        mode: One of 'stop', 'start', 'toggle'.

    Returns:
        ASCII command string.
    """
    if mode not in REC_MODES:
        raise ValueError(f"mode must be {list(REC_MODES.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="REC",
        data=REC_MODES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_query_recording_status(source: str) -> str:
    """
    Query current recording status.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="REC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# CAP - Capture photo (section 5.2)
# ----------------------------------------------------------------------
CAP_MODES = {
    "both": "01",  # Visible light + thermal imaging
    "visible": "02",  # Only visible light
    "thermal": "03",  # Only thermal imaging
    "all": "05",  # Visible, thermal, and temperature measurement files
}


def build_take_capture(source: str, mode: str) -> str:
    """
    Take a photo.

    Args:
        source: Source address.
        mode: One of 'both', 'visible', 'thermal', 'all'.

    Returns:
        ASCII command string.
    """
    if mode not in CAP_MODES:
        raise ValueError(f"mode must be {list(CAP_MODES.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="CAP",
        data=CAP_MODES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Response parsers
# ----------------------------------------------------------------------
RECORD_TYPES = {
    "video": "REC",
    "photo": "CAP",
}


def parse_response(response: str, record_type: str) -> Optional[int]:
    """
    Extract file index from a record response.

    The device responds with something like:
        #tpDUAwCAP11xxxxxxxxRR or #tpDUAwREC11xxxxxxxxRR
    where xxxxxxxx is the file index as a hexadecimal string (e.g., 00000001).

    Args:
        response: The full response string from the device.
        record_type: The type of record ('video' or 'photo').

    Returns:
        File index as integer, or None if not found or invalid.
    """
    identifier = RECORD_TYPES.get(record_type)
    if not identifier:
        raise ValueError(f"Unknown record type: {record_type}")

    # Pattern: after the identifier and before the CRC (two hex digits) there are 8 hex chars
    match = re.search(rf"{identifier}[0-9A-F]{{2}}([0-9A-F]{{8}})", response.upper())
    if match:
        try:
            return int(match.group(1), 16)
        except ValueError:
            return None
    return None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 80)
    print("\tRECORDING & CAPTURE COMMAND EXAMPLES (source='P' for network)")
    print("=" * 80)

    print("\n--- REC (Video Recording) ---")
    for mode in ["stop", "start", "toggle"]:
        print(f"\t{mode:6} : {build_set_recording('P', mode)}")
    print("\tread status :", build_query_recording_status("P"))

    print("\n--- CAP (Photo Capture) ---")
    for mode in ["both", "visible", "thermal", "all"]:
        print(f"\t{mode:7} : {build_take_capture('P', mode)}")

    print("\n--- Response Parsing Example ---")
    example_response = "#tpDUAwCAP1100000001A3"
    idx = parse_response(example_response, "photo")
    print(f"\tExample: '{example_response}' -> file index {idx}")
