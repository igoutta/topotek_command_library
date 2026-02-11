"""
Module for generating Digital Zoom control commands using the Topotek command parser.

Data bit: X0X1X2
X0
    0: Visible light
    1: Thermal imaging
    2: If there is more than one visible light, it means a sub-visible

X1X2
    00-80 = Directly change to a specified multiple (0.1)
    0A = Zoom In (0.5 per session)
    0B = Zoom Out (0.5 times)
    0C = Zoom In (Works with Stop 0E)
    0D = Zoom Out (Works with Stop 0E)
    0E = Zoom Stop
    0F = You can set a digital zoom magnification greater than 8.0x,
    and the last 3 bytes express the specific UDP & UART Protocol light camera multiplier.

Example of a UART command:
    #tpUD3wDZM00AD6
    #tpUD3wDZM10AD7

(1) X0 Description
0: Represents the main visible light camera, when there are multiple visible light in the pod,
if there is a zoom camera, the zoom camera The image head is the main camera,
and if the zoom camera is not present, the first prime camera is the main camera.
2: Indicates a secondary visible light camera.

(2) X1X2 is the description of 0F

The last 3 bytes are the specific digital zoom multiplier,
because the minimum unit of the digital zoom multiple is 0.1 times.
So the digital zoom multiplier multiplied by 10 is the final multiple.

For example, the digital zoom you want to set is 6.1x, and the multiplier sent to the
pod is 6.1 * 10 = 61. Put 61 Converted to a hexadecimal 0x3D, because 3 bytes represent the
multiple of the digital zoom, which is not enough to make up for 0,
so it finally becomes 0x03D

For example, a user wants to set the digital zoom to 14x. Multiply by 10 to become 140,
140 converts to hexadecimal 0x8C, because 3 bytes represent the multiple of digital zoom,
which is not enough to make up for 0, so it finally becomes 0x08C,
and the final command sequence #tpPD6wDZM00F08C84
"""

from topotek_cmd_parse import build_command

cmd_output = build_command(
    frame_header="#tp",
    source_address="P",
    destination_address="D",  # System/Image module
    control_bit="w",  # write command
    identifier_bit="DZM",  # 3-character identifier for Digital Zoom
    data="00A",
)

print("\tDZM Command =", cmd_output)
