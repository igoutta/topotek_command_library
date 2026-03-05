"""Module for ATE (Automatic Target Enhancement?) mode control.

Command reference: Protocol document section 7 "ATE mode"

ATE mode is a feature that enhances target visibility. It can be enabled or disabled.
Identifier: ATE
Control bit: 'w' (write)
Data bits: x1x2 (two ASCII hex digits)
    00: Disable (shutdown)
    01: Enable

Destination is fixed to 'M' (Lens) as per examples.
Frame header: "#tp"
"""

from topotek_protocol import build_command

ATE_MODES = {
    "off": "00",
    "on": "01",
}


def build_ate_set(source: str, mode: str) -> str:
    """
    Build a command to set ATE mode.

    Args:
        source: Source address ('P' or 'U').
        mode: 'on' or 'off' (case‑insensitive).

    Returns:
        ASCII command string.
    """
    mode_lower = mode.lower().strip()
    if mode_lower not in ATE_MODES:
        raise ValueError(f"ATE mode must be 'on' or 'off', got '{mode}'")
    data = ATE_MODES[mode_lower]

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="ATE",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    print("ATE set commands:")
    for mode in ["on", "off"]:
        cmd = build_ate_set("P", mode)
        print(f"  {mode}: {cmd}")
