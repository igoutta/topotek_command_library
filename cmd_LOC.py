"""Module for generating Locate command examples using the Topotek command parser.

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

import struct

from topotek_cmd_parse import build_command


def convert_to_hex_command(
    preview_x,
    preview_y,
    preview_width,
    preview_height,
    preview_track_object_width,
    preview_track_object_height,
    blur_click_enabled=True,
    input_space_separate=True,
):
    parameter_x = round(2000 * preview_x / float(preview_width) - 1000)
    parameter_y = round(2000 * preview_y / float(preview_height) - 1000)
    parameter_width = round(2000 * preview_track_object_width / float(preview_width))
    parameter_height = round(2000 * preview_track_object_height / float(preview_height))
    print(
        "preview_x: {0}\tpreview_y: {1}\tpreview_width: {2}\tpreview_height: {3}\tpreview_track_object_width: {4}\tpreview_track_object_height: {5}".format(
            preview_x,
            preview_y,
            preview_width,
            preview_height,
            preview_track_object_width,
            preview_track_object_height,
        )
    )
    print(
        "parameter_x: {0}\tparameter_y: {1}\tparameter_width: {2}\tparameter_height: {3}".format(
            parameter_x,
            parameter_y,
            parameter_width,
            parameter_height,
        )
    )

    if blur_click_enabled:
        blur_click_value = 8
    else:
        blur_click_value = 0
    vals = (
        parameter_x,
        parameter_y,
        parameter_width,
        parameter_height,
        blur_click_value,
    )

    packed = b"".join(struct.pack(">h", v) for v in vals)
    if input_space_separate:
        return " ".join(f"{byte:02X}" for byte in packed)
    else:
        return packed.hex().upper()


def build_loc_command(
    preview_x,
    preview_y,
    preview_width,  # only support 1920*1080 now
    preview_height,  # only support 1920*1080 now
    preview_track_object_width,
    preview_track_object_height,
    source,
    destination,
):
    input_space_separated = True
    input_data_hex = convert_to_hex_command(
        preview_x,
        preview_y,
        preview_width,
        preview_height,
        preview_track_object_width,
        preview_track_object_height,
        input_space_separated,
    )
    print("input_data_hex = ", input_data_hex)
    cmd_hex = build_command(
        frame_header="#tp",  # variable-length command
        source_address=source,  # source address: UART. If sending from a ground station over the network, use 'P' instead.
        destination_address=destination,  # destination address: Gimbal
        control_bit="w",  # write command
        identifier_bit="LOC",  # 3-character identifier
        data=input_data_hex,  # hex data (space-separated)
        data_mode="Hex",  # input mode: Hexadecimal
        input_space_separated=input_space_separated,  # input bytes must be space-separated
        output_format="Hex",  # output mode: Hexadecimal
        output_space_separated=True,  # output bytes will be space-separated
    )

    return cmd_hex


if __name__ == "__main__":
    ###########  # LOC command
    loc_cmd = build_loc_command(
        preview_x=960,
        preview_y=540,
        preview_width=1920,  # only support 1920*1080 now
        preview_height=1080,  # only support 1920*1080 now
        preview_track_object_width=64,
        preview_track_object_height=64,
        source="P",
        destination="E",
    )
    print("\tLOC Command =", loc_cmd)
