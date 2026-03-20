"""Image enhancement and display commands for Topotek.

This module provides functions to configure image enhancements:
- Day/Night switch (IRC)
- Picture in Picture (PIP)
- False color / Thermal colormap (IMG)
- Electronic fog penetration (DFG)

Protocol sections:
- 3.6 (IRC - Day/Night)
- 5.11 (PIP - Picture in Picture)
- 5.13 (IMG - False color)
- 5.15 (DFG - Electronic fog penetration)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
from typing import Optional

from topotek_protocol import build_command

# ----------------------------------------------------------------------
# IRC - Day/Night switch (section 3.6)
# ----------------------------------------------------------------------
IRC_MODES = {
    "day": "00",  # Daytime mode
    "night": "01",  # Night mode
    "toggle": "0A",  # Reverse operation (day↔night)
}


def build_set_irc(source: str, mode: str) -> str:
    """
    Set day/night mode.

    Args:
        source: Source address.
        mode: One of 'day', 'night', 'toggle'.

    Returns:
        ASCII command string.
    """
    if mode not in IRC_MODES:
        raise ValueError(f"mode must be {list(IRC_MODES.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="IRC",
        data=IRC_MODES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_irc(source: str) -> str:
    """Read current day/night mode."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="IRC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# PIP - Picture in Picture (section 5.11)
# ----------------------------------------------------------------------
PIP_MODES = {
    "main": "00",  # Main camera only
    "main+sub": "01",  # Main with secondary PIP
    "sub+main": "02",  # Secondary with main PIP
    "sub": "03",  # Secondary only
    "next": "0A",  # Cycle to next mode
}


def build_set_pip(source: str, mode: str) -> str:
    """
    Set Picture-in-Picture mode.

    Args:
        source: Source address.
        mode: One of the keys in PIP_MODES.

    Returns:
        ASCII command string.
    """
    if mode not in PIP_MODES:
        raise ValueError(f"mode must be {list(PIP_MODES.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="PIP",
        data=PIP_MODES[mode],
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_pip(source: str) -> str:
    """
    Query current PIP mode.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="PIP",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_pip_response(response: str) -> Optional[str]:
    """Extract PIP mode code from response."""
    match = re.search(r"PIP([0-9A-F]{2})", response.upper())
    if match:
        return match.group(1)
    return None


# ----------------------------------------------------------------------
# IMG - False color / colormap (section 5.13)
# ----------------------------------------------------------------------
COLORMAP_MODES = {
    "white_hot": "00",
    "lava": "01",
    "iron_red": "02",
    "hot_iron": "03",
    "medical": "04",
    "arctic": "05",
    "rainbow1": "06",
    "rainbow2": "07",
    "paint_red": "08",
    "black_fever": "09",
    "next": "0A",
    "prev": "0B",
}


def build_set_thermal_colormap(source: str, mode: str) -> str:
    """
    Set thermal imaging false color palette.

    Args:
        source: Source address.
        mode: A key from COLORMAP_MODES or a hex string ('00'..'0B').

    Returns:
        ASCII command string.
    """
    mode_lower = mode.lower().strip()
    if mode_lower in COLORMAP_MODES:
        data = COLORMAP_MODES[mode_lower]
    elif mode.upper() in COLORMAP_MODES.values():
        data = mode.upper()
    else:
        raise ValueError(f"Invalid colormap mode: {mode}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="IMG",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_thermal_colormap(source: str) -> str:
    """
    Read current colormap setting.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="IMG",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_colormap_response(response: str) -> Optional[str]:
    """Extract colormap code from response."""
    match = re.search(r"IMG([0-9A-F]{2})", response.upper())
    if match:
        return match.group(1)
    return None


# ----------------------------------------------------------------------
# DFG - Electronic fog penetration (section 5.15)
# ----------------------------------------------------------------------
DFG_MODES = {"auto": 1, "manual": 2}


def build_set_fog_penetration(
    source: str, mode: str, intensity: Optional[int] = None
) -> str:
    """
    Set electronic fog penetration.

    Args:
        source: Source address.
        mode: 'auto' or 'manual'.
        intensity: Required for 'manual', range 0..255.

    Returns:
        ASCII command string.
    """
    if mode not in DFG_MODES:
        raise ValueError("mode must be 'auto' or 'manual'")
    if mode == "auto":
        data = f"{DFG_MODES['auto']}00"
    else:  # manual
        if intensity is None or not (0 <= intensity <= 255):
            raise ValueError("manual mode requires intensity 0..255")
        data = f"{DFG_MODES['manual']}{intensity:02X}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="DFG",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_fog_penetration(source: str) -> str:
    """
    Query current fog penetration settings.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="DFG",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_fog_response(response: str) -> Optional[dict]:
    """Parse DFG response. Returns {'mode': int, 'intensity': int} or None."""
    match = re.search(r"DFG([0-9A-F]{3})", response.upper())
    if match:
        data = match.group(1)
        if len(data) == 3:
            mode = int(data[0], 16)
            intensity = int(data[1:3], 16)
            return {"mode": mode, "intensity": intensity}
    return None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 80)
    print("\tIMAGE ENHANCEMENT COMMAND EXAMPLES (source='P' for network)")
    print("=" * 80)

    print("\n--- IRC (Day/Night) ---")
    for mode in ["day", "night", "toggle"]:
        print(f"\t{mode:6} : {build_set_irc('P', mode)}")
    print("\tread   :", build_read_irc("P"))

    print("\n--- PIP (Picture in Picture) ---")
    for mode in ["main", "main+sub", "sub+main", "sub", "next"]:
        print(f"\t{mode:10} : {build_set_pip('P', mode)}")
    print("\tread       :", build_read_pip("P"))

    print("\n--- IMG (False Color) ---")
    for mode in ["white_hot", "lava", "rainbow1", "next"]:
        print(f"\t{mode:12} : {build_set_thermal_colormap('P', mode)}")
    print("\tread         :", build_read_thermal_colormap("P"))

    print("\n--- DFG (Fog Penetration) ---")
    print("\tauto        :", build_set_fog_penetration("P", "auto"))
    print("\tmanual 150  :", build_set_fog_penetration("P", "manual", 150))
    print("\tread        :", build_read_fog_penetration("P"))
