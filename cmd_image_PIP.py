"""Module for generating Picture In Picture command examples using the Topotek command parser.

For source_address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

Payload options for PIP mode:
00 - Main camera only (PIP mode off)
01 - Main camera with secondary camera in PIP
02 - Secondary camera with main camera in PIP
03 - Secondary camera only (PIP mode off)
0A - Next mode (switch to the next PIP mode in sequence)
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#tp",
    source_address="P",  # source address:
    destination_address="D",  # destination address: System/Image module
    control_bit="w",  # write command
    identifier_bit="PIP",  # 3-character identifier for  "PIP"
    data="0A",  # 0A : next mode
)
print("\tPIP Next =", cmd_output)
