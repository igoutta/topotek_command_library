"""Module for focus control commands (incremental and mode).

Command reference: Protocol document section 3.2 "FOCUS"

Identifier: FCC
Data bits:
    00 stop
    01 focus +
    02 focus -
    10 auto focus
    11 manual focus
    12 manual focus (save)
    13 auto focus (save)

Destination is fixed to 'M' (Lens).
Frame header: "#tp"
"""

from topotek_cmd_parse import build_command

FOCUS_ACTIONS = {
    "stop": "00",
    "focus+": "01",
    "focus-": "02",
    "auto": "10",
    "manual": "11",
    "manual_save": "12",
    "auto_save": "13",
}


def build_focus_control(
    source: str,
    action: str,
) -> str:
    """
    Build a focus control command.

    Args:
        source: Source address ('P' or 'U').
        action: One of 'stop', 'focus+', 'focus-', 'auto', 'manual',
                'manual_save', 'auto_save'.

    Returns:
        ASCII command string.
    """
    if action not in FOCUS_ACTIONS:
        raise ValueError(f"action must be one of {list(FOCUS_ACTIONS.keys())}")

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="FCC",
        data=FOCUS_ACTIONS[action],
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    print("Focus control commands:")
    for act in [
        "stop",
        "focus+",
        "focus-",
        "auto",
        "manual",
        "manual_save",
        "auto_save",
    ]:
        cmd = build_focus_control("P", act)
        print(f"  {act}: {cmd}")
