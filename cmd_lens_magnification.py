"""Module for optical magnification (zoom) control.

Command reference: Protocol document section 9 "Optical magnification control"

This module provides commands to set and read the optical zoom magnification.
Identifier: MUL
Control bit: 'w' (set), 'r' (read)
Data bits for set: x1x2x3x4 - four ASCII decimal digits, magnification in 0.1x.
    Example: "0123" = 12.3x
Data bits for read: always "00" (query), response will be four decimal digits.

Destination is fixed to 'M' (Lens).
Frame header: "#tp" (variable length)
"""

from topotek_protocol import build_command


def build_magnification_set(source: str, magnification_tenths: int) -> str:
    """
    Build a command to set the optical magnification.

    Args:
        source: Source address ('P' or 'U').
        magnification_tenths: Magnification in tenths (e.g., 123 for 12.3x).
                              Must be 0..9999 (four digits max).

    Returns:
        ASCII command string.
    """
    if not (0 <= magnification_tenths <= 9999):
        raise ValueError("magnification_tenths must be between 0 and 9999")
    data = f"{magnification_tenths:04d}"  # zero‑padded to 4 digits
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="MUL",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_magnification_read(source: str) -> str:
    """
    Build a command to read the current optical magnification.

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="r",
        identifier_bit="MUL",
        data="00",  # query payload
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    print("Magnification set examples:")
    for mag in [0, 123, 9999]:
        cmd = build_magnification_set("P", mag)
        print(f"  {mag / 10:.1f}x ({mag:04d}) -> {cmd}")

    print("\nMagnification read command:")
    cmd = build_magnification_read("P")
    print(f"  {cmd}")
