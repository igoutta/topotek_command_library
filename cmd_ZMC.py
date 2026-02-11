"""Module for generating Zoom control command examples using the Topotek command parser.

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
    destination_address="M",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="ZMC",  # 3-character identifier for  "ZMC"
    data="01",  # 00: stop  01: zoom out  02: zoom in
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031' （input_space_separated=False) or '30 31' （input_space_separated=True）
    output_format="ASCII",  # output encoded as hexadecimal string
)
print("ZMC ASCII =", cmd_output)
