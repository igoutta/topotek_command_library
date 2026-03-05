"""Module for thermal imaging false color (colormap) control.

Command reference: Protocol document section 13 "False color"

The thermal imaging false color (also called palette) can be set via the IMG command.
Identifier: IMG
Control bit: 'w' for set, 'r' for query
Data bits: X0X1 (two ASCII hex digits)

Palette mapping (from document):
    00: White-hot
    01: Lava
    02: Iron red
    03: Hot iron
    04: Medical
    05: Arctic
    06: Rainbow 1
    07: Rainbow 2
    08: Paint red
    09: Black fever
    0A: Next (cycle forward)
    0B: Previous (cycle backward)

Note: "Next" and "Previous" are used to cycle through palettes without knowing the absolute index.

Destination is fixed to 'D' (System and Image) as per examples.
Frame header: "#TP" (fixed length, data length always 2)
"""

from topotek_protocol import build_command

# Mapping of human‑readable names to hex data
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

# Reverse mapping for validation
VALID_MODES = set(COLORMAP_MODES.keys())
VALID_HEX = set(COLORMAP_MODES.values())


def build_thermal_colormap_set(source: str, mode: str) -> str:
    """
    Build a command to set the thermal imaging false color palette.

    Args:
        source: Source address ('P' for network, 'U' for UART).
        mode: Either a hex string ('00'..'0B') or one of the predefined names:
              'white_hot', 'lava', 'iron_red', 'hot_iron', 'medical',
              'arctic', 'rainbow1', 'rainbow2', 'paint_red', 'black_fever',
              'next', 'prev'.

    Returns:
        ASCII command string (e.g., "#TP P D 2 w IMG 0A CR").

    Raises:
        ValueError if mode is invalid.
    """
    # Normalize input
    mode_lower = mode.lower().strip()
    if mode_lower in COLORMAP_MODES:
        data = COLORMAP_MODES[mode_lower]
    elif mode_lower.upper() in VALID_HEX:  # accept both cases for hex
        data = mode_lower.upper()
    else:
        raise ValueError(
            f"Invalid colormap mode: {mode}. Use one of {list(VALID_MODES)} or hex {list(VALID_HEX)}"
        )

    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="IMG",
        data=data,
        data_mode="ASCII",  # data is ASCII hex digits
        output_format="ASCII",  # result is ASCII string
    )


def build_thermal_colormap_read(source: str) -> str:
    """
    Build a command to query the current thermal imaging false color palette.

    The device will respond with something like "#tp D U 2 r IMG 0A CR"
    (the actual mode in place of 0A).

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string for query.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="IMG",
        data="00",  # query always uses data "00"
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    # Example usage
    print("Set commands:")
    for name in ["white_hot", "lava", "next", "prev"]:
        cmd = build_thermal_colormap_set("P", name)
        print(f"  {name:12} -> {cmd}")

    print("\nRead command:")
    cmd = build_thermal_colormap_read("P")
    print(f"  {cmd}")
