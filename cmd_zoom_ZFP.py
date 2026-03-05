"""Module for setting zoom and focus positions simultaneously.

Command reference: Protocol document section 3.3 "Set the zoom and focus locations"

Identifier: ZFP
Data format: Z0Z1Z2Z3 F0F1F2F3 (each 4 hex chars, signed 16‑bit positions)
If a position is not to be changed, use "NNNN" for that field.

Destination is fixed to 'M' (Lens).
Frame header: "#tp"
"""

from typing import Optional

from topotek_cmd_parse import build_command, signed_to_hex


def build_zoom_focus_set(
    source: str,
    zoom_pos: Optional[int] = None,
    focus_pos: Optional[int] = None,
) -> str:
    """
    Build a command to set zoom and focus positions.

    Args:
        source: Source address ('P' or 'U').
        zoom_pos: Desired zoom position (signed 16-bit), or None to leave unchanged.
        focus_pos: Desired focus position (signed 16-bit), or None to leave unchanged.

    Returns:
        ASCII command string.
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


if __name__ == "__main__":
    print("Set zoom and focus:")
    cmd1 = build_zoom_focus_set("P", zoom_pos=-76, focus_pos=50)
    print("  both:   ", cmd1)
    cmd2 = build_zoom_focus_set("P", zoom_pos=-76)
    print("  zoom only:", cmd2)
    cmd3 = build_zoom_focus_set("P", focus_pos=50)
    print("  focus only:", cmd3)
