"""Module for generating Picture In Picture command examples using the Topotek command parser.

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
    frame_header="#tp",
    source_address="P",  # source address:
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="PIP",  # 3-character identifier for  "PIP"
    data="0A",  # 0A : next mode
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031'（input_space_separated=False) or '30 31'（input_space_separated=True）
    output_format="Hex",  # output encoded as hexadecimal string
    output_space_separated=True,  # insert spaces between output bytes
)
print("\tPIP Hex =", cmd_output)


cmd_output = build_command(
    frame_header="#tp",
    source_address="P",  # source address:
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="PIP",  # 3-character identifier for  "PIP"
    data="0A",  # 0A : next mode
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031'（input_space_separated=False) or '30 31'（input_space_separated=True）
    output_format="ASCII",  # output encoded as ASCII string
)
print("\tPIP ASCII =", cmd_output)
