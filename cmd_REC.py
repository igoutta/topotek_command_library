"""Module for generating recording command examples using the Topotek command parser.

# "U — Uart"
# "P — Network"
# "M — Lens"
# "G — Gimbal"
# "D — System and Image"
# "E — Sub-device"

For source_address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#TP",
    source_address="U",  # source address: UART. If sending from a ground station over the network, use 'P' instead.
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="REC",  # 3-character identifier for  "Record"
    data="0A",  # payload: 00 stop record, 01 start record, 0A reverse opration
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031' （input_space_separated=False) or '30 31' （input_space_separated=True）
    output_format="ASCII",  # output encoded as ASCII string
)
print("\tREC ASCII =", cmd_output)
