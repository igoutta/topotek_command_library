"""Module for generating capture commands using the Topotek command parser.

For Source Address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

Data bit X1X2

01 - Visible light & Thermal imaging
02 - Only visible light
03 - Only thermal imaging
05 - Visible light, thermal imaging, temperature measurement files

Feedback command: #tpDUAwCAP11xxxxxxxxRR
xxxxxxxx: Represents the index idx of the file, the character type hexadecimal number
Naming rules for files:
Visible photo: snap_0_idx.jpeg
Thermal imaging photo: snap_1_idx.jpeg
Thermal imaging measurement data: raw_idx.raw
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
    source_address="P",  # source address: Network. If sending through UART, use 'U' instead.
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="CAP",  # 3-character identifier for "Capture"
    data="3031",  # payload: ASCII '01' means take one picture
    data_mode="Hex",  # input mode: for Hex mode you'd provide '3031'（input_space_separated=False) or '30 31'（input_space_separated=True）
    input_space_separated=False,
    output_format="ASCII",  # output encoded as ASCII string
)
print("\tCAP ASCII =", cmd_output)
