"""
Module for generating Zoom control commands using the Topotek command parser.

For Source Address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

Data to control Zoom:
- "00": stop zoom
- "01": zoom out
- "02": zoom in
"""

from topotek_cmd_parse import build_command

for zoom_state, description in [("00", " OFF"), ("01", "-"), ("02", "+")]:
    cmd_output = build_command(
        frame_header="#TP",
        source_address="P",
        destination_address="M",  # Lens module
        control_bit="w",  # write command
        identifier_bit="ZMC",  # 3-character identifier for Zoom Control
        data=zoom_state,
    )
    print(f"\tZoom {description} =", cmd_output)
