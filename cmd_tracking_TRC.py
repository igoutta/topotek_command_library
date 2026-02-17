"""Module for generating basic tracking commands using the Topotek command parser.

For Source Address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

Track payload:
- 00: Stop all, detection and tracking
- 01: Stop target tracking but in waiting to track a new target, detection is still on
- 02: Start detection for data to target tracking
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#TP",
    source_address="P",
    destination_address="D",  # System/Image module
    control_bit="w",  # write command
    identifier_bit="TRC",
    data="00",
)
print("\tTRC ASCII =", cmd_output)
