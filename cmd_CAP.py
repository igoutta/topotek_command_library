"""Module for generating capture command examples using the Topotek command parser.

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

###########  1. Capture a picture ASCII data input

cmd_output = build_command(
    frame_header="#TP",
    source_address="U",  # source address: UART. If sending from a ground station over the network, use 'P' instead.
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="CAP",  # 3-character identifier for "Capture"
    data="01",  # payload: ASCII '01' means take one picture
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031' （input_space_separated=False) or '30 31' （input_space_separated=True）
    output_format="Hex",  # output encoded as hexadecimal string
    output_space_separated=True,  # insert spaces between output bytes
)
print("\tCAP Hex =", cmd_output)

###########  2. Capture a picture Hex data input

cmd_output = build_command(
    frame_header="#TP",
    source_address="U",  # source address: UART. If sending from a ground station over the network, use 'P' instead.
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="CAP",  # 3-character identifier for "Capture"
    data="3031",  # payload: ASCII '01' means take one picture
    data_mode="Hex",  # input mode:  for Hex mode you'd provide '3031' （input_space_separated=False) or '30 31' （input_space_separated=True）
    input_space_separated=False,
    output_format="ASCII",  # output encoded as hexadecimal string
)
print("\tCAP ASCII =", cmd_output)
