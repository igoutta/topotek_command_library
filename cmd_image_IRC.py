"""Module for generating Day/Night command using the Topotek command parser.

For Source Address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

For the payload:
00: Daytime mode
01: Night mode
0A: reverse operation (if in Daytime, switch to Night; if in Night, switch to Daytime)
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#TP",
    source_address="P",
    destination_address="M",  # Lens module
    control_bit="w",  # write command
    identifier_bit="IRC",
    data="0A",
)
print("\tDay/Night Switching =", cmd_output)
