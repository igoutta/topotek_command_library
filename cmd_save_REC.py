"""Module for generating recording command using the Topotek command parser.

For Source Address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

For the payload:
00: stop record
01: start record
0A: reverse operation (if currently recording, it will stop; if currently stopped, it will start)
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#TP",
    source_address="P",
    destination_address="D",  # System/Image module
    control_bit="w",  # write command
    identifier_bit="REC",
    data="0A",
)
print("\tREC ASCII =", cmd_output)
