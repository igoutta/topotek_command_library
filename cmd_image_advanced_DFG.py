"""
Module for generating DFG (Digital Fog Generator) commands using the Topotek command parser.

X0 - Control bit
    0 - None
    1 - Automatic
    2 - Manually

X1X2 - Fog Penetration
    [0,255]
"""

from topotek_cmd_parse import build_command


def build_dfg_command(
    source: str,
    control_bit: int,
    fog_penetration: int,
):
    if control_bit not in [1, 2]:
        raise ValueError("control_bit must be 1 (Automatic), or 2 (Manually).")
    if not (0 <= fog_penetration <= 255):
        raise ValueError("fog_penetration must be between 0 and 255.")

    frame_header = "#tp"
    identifier_bit = "DFG"
    data = f"{control_bit}{hex(fog_penetration)[-2:].upper()}"
    return build_command(
        frame_header=frame_header,
        source_address=source,  # source address: UART or Network
        destination_address="D",  # destination address: System/Image module
        control_bit="w",  # write command
        identifier_bit=identifier_bit,
        data=data,
    )


# Example usage
dfg_cmd = build_dfg_command(
    source="P",  # Use "P" for Network. Use "U" for UART.
    control_bit=2,  # 0 - None, 1 - Automatic, 2 - Manually
    fog_penetration=150,  # Fog Penetration [0,255]
)
print("\tDFG Command =", dfg_cmd)
