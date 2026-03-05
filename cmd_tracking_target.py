"""Module for generating Localized Tracking commands using the Topotek command parser.

For source_address:
- Use 'P' if sending the command over the network.
- Use 'U' if sending the command through a Serial port.

Tracked information includes:
- Center point coordinates of the clicked position.
- Width and height of the box, in the range of [16, 256]
- Additional tracking information (e.g., whether to enable fuzzy click) can be included in the 5th parameter of the command data.

Parameter conversion rules:
1. Image size is fixed at 1920x1080 for the conversion. If your input coordinates are based on a different resolution,
   you must first scale them to fit within 1920x1080 before applying the conversion formulas.
2. The center point coordinates and width/height must be converted as follows:
    - Image center is the coordinate origin.
    - Coordinate system scaled to 2000 no matter width or height.
        - X range: [-1000, 1000] (right is positive, left is negative)
        - Y range: [-1000, 1000] (down is positive, up is negative)
3. X and Y are the coordinates of the center point of the tracking box, not the top-left corner.

IMPORTANT:
- The command is variable-length, so use frame header "#tp".
- The data must be in Hexadecimal format, space-separated, and the total length of the data bytes must be 10 (5 parameters * 2 bytes each).
- The 5 parameters are: center_x, center_y, box_width, box_height, and fuzzy_click_descriptor (0 or 8).
- The command identifier bit is "LOC".
- All 16-bit values are sent in **big-endian** order (as shown in the protocol example).
"""

import struct

from topotek_protocol import build_command


def convert_data_input(
    object_center_x: int,
    object_center_y: int,
    object_box_width: int,
    object_box_height: int,
    image_size_width: int = 1920,
    image_size_height: int = 1080,
    fuzzy_click_enabled: bool = True,
    space_separated: bool = True,
) -> str:
    """
    Convert pixel coordinates to protocol parameters.
    Returns a hex string (space-separated by default).
    """
    parameter_x = round(2000 * object_center_x / float(image_size_width) - 1000)
    parameter_y = round(2000 * object_center_y / float(image_size_height) - 1000)
    parameter_width = round(2000 * object_box_width / float(image_size_width))
    parameter_height = round(2000 * object_box_height / float(image_size_height))

    print(
        "Image Size\n\tWidth: {0}\tHeight: {1}\nObject\n\tCenter\n\t\tX: {2}\t\tY: {3}\n\tBox\n\t\tWidth: {4}\tHeight: {5}".format(
            image_size_width,
            image_size_height,
            object_center_x,
            object_center_y,
            object_box_width,
            object_box_height,
        )
    )
    print(
        "Parameters\n\tX: {0}\t\tY: {1}\n\tWidth: {2}\tHeight: {3}".format(
            parameter_x,
            parameter_y,
            parameter_width,
            parameter_height,
        )
    )

    fuzzy_click_descriptor = 8 if fuzzy_click_enabled else 0
    vals = (
        parameter_x,
        parameter_y,
        parameter_width,
        parameter_height,
        fuzzy_click_descriptor,
    )

    # Pack as big‑endian signed shorts (">h" for each)
    packed = b"".join(struct.pack(">h", v) for v in vals)
    if space_separated:
        return " ".join(f"{byte:02X}" for byte in packed)
    else:
        return packed.hex().upper()


def build_loc_command(
    object_center_x: int,
    object_center_y: int,
    object_width: int,
    object_height: int,
    source: str,
    destination: str = "D",
    fuzzy_click: bool = True,
) -> str:
    """
    Build a LOC (target location) command.
    """
    input_data_hex = convert_data_input(
        object_center_x=object_center_x,
        object_center_y=object_center_y,
        object_box_width=object_width,
        object_box_height=object_height,
        fuzzy_click_enabled=fuzzy_click,
    )
    print("Data input in HEX =", input_data_hex)
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address=destination,
        control_bit="w",
        identifier_bit="LOC",
        data=input_data_hex,
        data_mode="HEX",
        input_space_separated=True,
        output_format="HEX",
        output_space_separated=True,
    )


if __name__ == "__main__":
    loc_cmd = build_loc_command(
        object_center_x=1920 // 2,
        object_center_y=1080 // 2,
        object_width=128,
        object_height=128,
        source="P",
        destination="D",
        fuzzy_click=True,
    )
    print("\tLOC Command =", loc_cmd)
