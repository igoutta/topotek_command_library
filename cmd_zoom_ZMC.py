"""Module for zoom control commands (incremental).

Command reference: Protocol document section 3.1 "ZOOM"

Identifier: ZMC
Data bits:
    00 stop
    01 zoom out
    02 zoom in

Destination is fixed to 'M' (Lens).
"""

from topotek_cmd_parse import build_command

ZOOM_ACTIONS = {
    "stop": "00",
    "out": "01",
    "in": "02",
}


def build_zoom_control(
    source: str,
    action: str,
) -> str:
    """
    Build a zoom control command.

    Args:
        source: Source address ('P' or 'U').
        action: One of 'stop', 'out', 'in'.

    Returns:
        ASCII command string.
    """
    if action not in ZOOM_ACTIONS:
        raise ValueError(f"action must be one of {list(ZOOM_ACTIONS.keys())}")

    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="M",
        control_bit="w",
        identifier_bit="ZMC",
        data=ZOOM_ACTIONS[action],
    )


if __name__ == "__main__":
    print("Zoom control commands:")
    for act in ["stop", "out", "in"]:
        cmd = build_zoom_control("P", act)
        print(f"  {act}: {cmd}")
