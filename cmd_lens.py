"""Lens control commands for Topotek SIP series.

This module provides functions to control the lens including:
- Zoom control (ZMC) - stop, +, -
- Zoom position read (ZOM)
- Focus control (FCC) - stop, +, -, auto, manual, save modes
- Focus position read (FOC)
- Combined zoom & focus position control (ZFP)
- Read data after each optical magnification with zoom position (ZMP)
- Optical magnification set/read (MUL) - in 0.1x steps
- Digital zoom control (DZM) - for visible/thermal cameras
- Aperture control (APC) - stop, +, -
- ATE mode (enable/disable)
- Version read (VSN)

Protocol sections:
- 3.1 (ZOOM)
- 3.2 (FOCUS)
- 3.3 (ZOOM & FOCUS Position Set)
- 3.9 (Optical Magnification Control)
- 3.4 (Transmission of magnification and zoom position)
- 5.14 (Digital Zoom Magnification)
- 3.10 (Aperture Control)
- 3.7 (ATE)
- 3.8 (Version)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

from typing import Optional

from topotek_protocol import build_command, signed_to_hex

# ----------------------------------------------------------------------
# Zoom control (ZMC, section 3.1.1)
# ----------------------------------------------------------------------
ZOOM_ACTIONS = {
    "stop": "00",
    "-": "01",
    "+": "02",
}


def build_set_zoom(source: str, action: str) -> str:
    """
    Control zoom (stop, zoom +, zoom -).

    Args:
        source: Source address.
        action: One of 'stop', '-', '+'.

    Returns:
        ASCII command string.
    """
    if action not in ZOOM_ACTIONS:
        raise ValueError(f"action must be {list(ZOOM_ACTIONS.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="ZMC",
        data=ZOOM_ACTIONS[action],
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Zoom position read (ZOM, section 3.1.2)
# ----------------------------------------------------------------------
def build_read_zoom_position(source: str) -> str:
    """
    Read current zoom position (signed 16-bit value).

    Example response: "#tpMP4rZOMFFB442".
    It means current zoom position is -76.
    Theoretical values fall within the range of [-4096, +4095],
    but in practice they seem to be around [-1000, +1000].

    Returns:
        ASCII command string.

    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="ZOM",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Focus control (FCC, section 3.2.1)
# ----------------------------------------------------------------------
FOCUS_ACTIONS = {
    "stop": "00",
    "+": "01",
    "-": "02",
    "auto": "10",
    "manual": "11",
    "manual_save": "12",
    "auto_save": "13",
}


def build_set_focus(source: str, action: str) -> str:
    """
    Control focus actions (incremental steps or mode change).

    Args:
        source: Source address.
        action: One of the keys in FOCUS_ACTIONS.

    Returns:
        ASCII command string.
    """
    if action not in FOCUS_ACTIONS:
        raise ValueError(f"action must be {list(FOCUS_ACTIONS.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="FCC",
        data=FOCUS_ACTIONS[action],
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Focus position read (FOC, section 3.2.2)
# ----------------------------------------------------------------------
def build_read_focus_position(source: str) -> str:
    """
    Read current focus position (signed 16-bit value).

    Example response: "#tpMP4rFOCFFB424".
    It means current focus position is -76.
    Theoretical values fall within the range of [-4096, +4095],
    but in practice they seem to be around [-1000, +1000].

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="FOC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Zoom & focus position set (ZFP, section 3.3)
# ----------------------------------------------------------------------
def build_set_zoom_focus_position(
    source: str,
    zoom_pos: Optional[int] = None,
    focus_pos: Optional[int] = None,
) -> str:
    """
    Set zoom and/or focus to absolute positions, with a theoretical range of [-4096, +4095].

    Args:
        source: Source address.
        zoom_pos: Desired zoom position (signed 16-bit), or None to *allegedly* leave unchanged.
        focus_pos: Desired focus position (signed 16-bit), or None to leave unchanged.

    Returns:
        ASCII command string with data like "0032NNNN", etc.
    """
    zoom_hex = signed_to_hex(zoom_pos, 4) if zoom_pos is not None else "NNNN"
    focus_hex = signed_to_hex(focus_pos, 4) if focus_pos is not None else "NNNN"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="ZFP",
        data=zoom_hex + focus_hex,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Optical magnification control (MUL, section 3.9)
# ----------------------------------------------------------------------
def build_set_magnification(source: str, value: float) -> str:
    """
    Set optical magnification to a specific value.

    Args:
        source: Source address.
        value: Magnification in times (e.g., 12.3 for 12.3x). Must be 0..999.9 theoretically.

    Returns:
        ASCII command string.

    Raises:
        ValueError if value out of range.
    """
    if not (0 <= value <= 999.9):
        raise ValueError("Magnification must be between 0 and 999.9 theoretically")
    tenths = int(round(value * 10))
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="MUL",
        data=f"{tenths:04d}",
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_magnification(source: str) -> str:
    """
    Read current optical magnification.

    Example response: "#tpMP4rMUL0123FE".
    The decimal payload represented by four characters,
    divided by 10, which means 12.3 times of magnification.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="MUL",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Auto-transmission of magnification and zoom position (section 3.4)
# ----------------------------------------------------------------------
"""
After zoom changes, the command with the current magnification value
and zoom position is sent.

Example: "#tpMP7rZMP123FFB4DC"

The payload data format is: M0M1M2Z0Z1Z2Z3

The payload format contains 7 bytes total:
- M0M1M2: Magnification in 0.1x steps (unsigned 16-bit) (e.g., 12.3x is 0123)
- Z0Z1Z2Z3: Zoom position as signed 16-bit (signed 16-bit) (e.g., -76 is FFB4)
"""

# ----------------------------------------------------------------------
# Digital zoom magnification (DZM, section 5.14)
# ----------------------------------------------------------------------
DZM_CAMERAS = {
    "main_visible": 0,
    "thermal": 1,
    "sub_visible": 2,
}

DZM_ACTIONS = {
    "direct": "00-80",  # set directly to value (0.1x steps)
    "in_step": "0A",  # zoom in by 0.5x
    "out_step": "0B",  # zoom out by 0.5x
    "in": "0C",  # zoom in (works with stop)
    "out": "0D",  # zoom out (works with stop)
    "stop": "0E",  # stop stepping zoom
    "large": "0F",  # set value >8.0x (3-byte value)
}


def build_set_digital_zoom(
    source: str,
    camera: str,
    action: str,
    value: Optional[float] = None,
) -> str:
    """
    Control digital zoom for a specific camera.

    Args:
        source: Source address.
        camera: 'main_visible', 'thermal', or 'sub_visible'.
        action: One of:
            'direct'  - set directly to value (0.1x steps, value 0..8.0)
            'in_step' - zoom in by 0.5x
            'out_step'- zoom out by 0.5x
            'in'      - continuous zoom in (use with stop)
            'out'     - continuous zoom out (use with stop)
            'stop'    - stop continuous zoom
            'large'   - set value > 8.0x (value up to 999.9)
        value: Required for 'direct' and 'large'.

    Returns:
        ASCII command string.

    Raises:
        ValueError on invalid parameters.
    """
    if camera not in DZM_CAMERAS:
        raise ValueError(f"camera must be {list(DZM_CAMERAS.keys())}")
    cam_code = DZM_CAMERAS[camera]

    # Handle simple actions without value
    if action in ["in_step", "out_step", "in", "out", "stop"]:
        if action not in DZM_ACTIONS:
            raise ValueError(f"Invalid action: {action}")
        data = f"{cam_code}{DZM_ACTIONS[action]}"
        return build_command(
            frame_header="#tp",
            source_address=source,
            destination_address="D",
            control_bit="w",
            identifier_bit="DZM",
            data=data,
            data_mode="ASCII",
            output_format="ASCII",
        )

    # Actions requiring a value
    if action == "direct":
        if value is None or not (0 <= value <= 8.0):
            raise ValueError("direct action requires value 0..8.0")
        tenths = int(round(value * 10))
        data = f"{cam_code}{tenths}{tenths:03X}"
    elif action == "large":
        if value is None or not (0 <= value <= 999.9):
            raise ValueError("large action requires value 0..999.9")
        tenths = int(round(value * 10))
        data = f"{cam_code}{DZM_ACTIONS[action]}{tenths:03X}"
    else:
        raise ValueError(f"Unsupported action: {action}")

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="DZM",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_read_digital_zoom(source: str) -> str:
    """
    Read current digital zoom values (thermal and visible).

    Response payload data: X0X1X2X3
    X0X1 : Thermal Digital Zoom Increase (0.1)
    X2X3 : Visible Digital Zoom Increase (0.1)

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="DZM",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Aperture control (APC, section 3.10)
# ----------------------------------------------------------------------
APERTURE_ACTIONS = {
    "stop": "00",
    "-": "01",
    "+": "02",
}


def build_set_aperture(source: str, action: str) -> str:
    """
    Control aperture (stop, decrease, increase).

    Args:
        source: Source address.
        action: One of 'stop', '-', '+'.

    Returns:
        ASCII command string.
    """
    if action not in APERTURE_ACTIONS:
        raise ValueError(f"action must be {list(APERTURE_ACTIONS.keys())}")
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="APC",
        data=APERTURE_ACTIONS[action],
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# ATE mode (section 3.7)
# ----------------------------------------------------------------------
def build_enable_ate(source: str, enable: bool) -> str:
    """
    Enable or disable ATE (Automatic Target Enhancement) mode.

    Args:
        source: Source address.
        enable: True to enable, False to disable.

    Returns:
        ASCII command string.
    """
    data = "01" if enable else "00"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="ATE",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Version read (VSN, section 3.8)
# ----------------------------------------------------------------------
def build_read_lens_version(source: str) -> str:
    """
    Read lens module version.

    Example response: "#tpPM5rVSNM33265D".
    The first value of the payload is 'M', indicating the lens module.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="VSN",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("\tLENS COMMAND EXAMPLES (source='P' for network)")
    print("=" * 70)

    print("\n--- Zoom Control ---")
    for act in ["stop", "-", "+"]:
        print(f"\t{act:6} : {build_set_zoom('P', act)}")

    print("\n--- Read Zoom Position ---")
    print("\t", build_read_zoom_position("P"))

    print("\n--- Focus Control ---")
    for act in [
        "stop",
        "+",
        "-",
        "auto",
        "manual",
        "manual_save",
        "auto_save",
    ]:
        print(f"\t{act:12} : {build_set_focus('P', act)}")

    print("\n--- Read Focus Position ---")
    print(f"\t{build_read_focus_position('P')}")

    print("\n--- Zoom & Focus Set ---")
    print(
        "\tboth      :", build_set_zoom_focus_position("P", zoom_pos=-76, focus_pos=50)
    )
    print("\tzoom only :", build_set_zoom_focus_position("P", zoom_pos=-76))
    print("\tfocus only:", build_set_zoom_focus_position("P", focus_pos=50))

    print("\n--- Optical Magnification ---")
    print("\tset 12.3x:", build_set_magnification("P", 12.3))
    print("\tread     :", build_read_magnification("P"))

    print("\n--- Digital Zoom ---")
    print(
        "\tsub visible step zoom in:",
        build_set_digital_zoom("P", "sub_visible", "in_step"),
    )
    print(
        "\tmain visible direct 6.1x:",
        build_set_digital_zoom("P", "main_visible", "direct", 6.1),
    )
    print(
        "\tthermal large 14.0x     :",
        build_set_digital_zoom("P", "thermal", "large", 14.0),
    )
    print("\tread                    :", build_read_digital_zoom("P"))

    print("\n--- Aperture Control ---")
    for act in ["stop", "-", "+"]:
        print(f"\t{act:4} : {build_set_aperture('P', act)}")

    print("\n--- Enable ATE Mode ---")
    print("\ton :", build_enable_ate("P", True))
    print("\toff:", build_enable_ate("P", False))

    print("\n--- Read Lens Version ---")
    print("\t", build_read_lens_version("P"))
