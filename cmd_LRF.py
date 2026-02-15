"""
Module for generating Laser ranging control commands using the Topotek command parser.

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
    frame_header="#TP",  # frame header
    source_address="P",  # source address:
    destination_address="M",  # destination address: Lens module
    control_bit="w",  # write command
    identifier_bit="LRF",  # 3-character identifier for Laser Ranging Function
    data="00",
)
print("\tLaser measure OFF =", cmd_output)

cmd_output = build_command(
    frame_header="#TP",  # frame header
    source_address="P",  # source address:
    destination_address="M",  # destination address: Lens module
    control_bit="w",  # write command
    identifier_bit="LRF",  # 3-character identifier for Laser Ranging Function
    data="03",
)
print("\tLaser measure CONTINUOUS =", cmd_output)
