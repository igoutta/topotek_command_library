"""Module for generating Laser ranging control command examples using the Topotek command parser.

For source_address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.


For data in ASCII:
- 00 Distance Measurement Stop
- 01 Distance Measurement Open
- 02 Single Measurement
- 03 Continuous Measurement Transmit
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#tp",  # frame header
    source_address="P",  # source address:
    destination_address="M",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="LRF",  # 3-character identifier for  "LRF"
    data="00",  # 00: stop  01: open  02: single measurement  03: continuous measurement transmit
    data_mode="ASCII",  # input mode: ASCII; for Hex mode you'd provide '3031' （input_space_separated=False) or '30 31' （input_space_separated=True）
    output_format="ASCII",  # output encoded as ASCII string
)
print("LRF ASCII =", cmd_output)
