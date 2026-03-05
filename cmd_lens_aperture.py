"""Module for aperture control commands (supported on some models).

Command reference: Protocol document section 10 "Aperture Control"

Identifier: APC
Control bit: 'w' (write)
Data bits: x1x2 (two ASCII hex digits)
    00: stop
    01: aperture - (decrease)
    02: aperture + (increase)

Destination is fixed to 'M' (Lens).
Frame header: "#tp"
"""

from topotek_protocol import build_command

APERTURE_ACTIONS = {
    "stop": "00",
    "-": "01",
    "+": "02",
}


def build_aperture_control(source: str, action: str) -> str:
    """
    Build an aperture control command.

    Args:
        source: Source address ('P' for network, 'U' for UART).
        action: One of 'stop', '-', '+' (case-insensitive).

    Returns:
        ASCII command string.
    """
    action_lower = action.lower().strip()
    if action_lower not in APERTURE_ACTIONS:
        raise ValueError(
            f"action must be one of {list(APERTURE_ACTIONS.keys())}, got '{action}'"
        )

    data = APERTURE_ACTIONS[action_lower]
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="APC",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    print("Aperture control commands:")
    for act in ["stop", "-", "+"]:
        cmd = build_aperture_control("P", act)
        print(f"  {act}: {cmd}")
