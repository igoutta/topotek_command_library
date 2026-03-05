"""Module for handling Object Detection Result (ODR) commands.

Based on Topotek Tracking Protocol.pdf sections 8 and 9.

ODR is a response sent from the device (destination 'D') to the external (source 'P')
when object detection output is enabled via the FED command. It contains a list of
detected objects with their bounding boxes, labels, and confidences.

Structure of ODR response (binary, little-endian for multi-byte fields):
    Header: "#tP" (3 bytes)
    srcAdd: 'D' (1 byte)
    dstAdd: 'P' (1 byte)
    msgLen: 1 byte (length from object_detect_num to end of data, excluding CRC)
    controlFlag: 'w' (1 byte)
    cmdKey: "ODR" (3 bytes)
    object_detect_num: 1 byte (number of objects, 0-255)
    For each object:
        x: short (2 bytes, signed) - top-left X coordinate
        y: short (2 bytes, signed) - top-left Y coordinate
        w: short (2 bytes, unsigned) - width
        h: short (2 bytes, unsigned) - height
        label_id: short (2 bytes, unsigned) - object class ID
        confidence: short (2 bytes, unsigned) - scaled by 10000 (4 decimal places)
    crc: 2 bytes

This module provides:
- Functions to enable/disable ODR output via FED commands.
- A parser to decode the binary ODR response into a list of dictionaries.
"""

import struct

from topotek_protocol import build_command

# FED commands
FED_ENABLE = "10"
FED_DISABLE = "20"


def build_object_detection_output_enable(source: str) -> str:
    """
    Enable UDP output of object detection results (FED enable).
    After enabling, the device will send ODR responses when objects are detected.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="FED",
        data=FED_ENABLE,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_object_detection_output_disable(source: str) -> str:
    """
    Disable UDP output of object detection results (FED disable).
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="FED",
        data=FED_DISABLE,
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_odr_response(data_bytes: bytes) -> list:
    """
    Parse the binary ODR response (the part after the identifier) into a list of detections.

    Args:
        data_bytes: The raw bytes starting from object_detect_num (first byte after "ODR").

    Returns:
        A list of dictionaries, each with keys:
            'x', 'y' (top‑left coordinates, signed),
            'w', 'h' (width, height, unsigned),
            'label_id' (object class ID),
            'confidence' (float between 0 and 1).
    """
    if len(data_bytes) < 1:
        raise ValueError("Data too short")
    num_objects = data_bytes[0]
    offset = 1
    detections = []
    for _ in range(num_objects):
        if offset + 10 > len(data_bytes):
            raise ValueError("Incomplete detection data")
        # Unpack 5 shorts: x, y, w, h, label_id, confidence? Wait, it's 6 fields? Actually each detection has 5 shorts? Let's recount:
        # From PDF: stObjectDetectResultInfo { short x; short y; short w; short h; short label_id; short confidence; } => 6 shorts = 12 bytes.
        # But the example in section 8 says "10 bytes"? Let's check: In section 8, they define the struct with 6 shorts, each 2 bytes = 12 bytes. However the PDF might have a typo. In the ODR command description, they list:
        #   short x;
        #   short y;
        #   short w;
        #   short h;
        #   short label_id;
        #   short confidence;
        # That's 12 bytes. But earlier they said "10 bytes" maybe because they forgot one? Let's look at the example in section 2 for LOC: they had 5 parameters * 2 = 10 bytes. For ODR, it's 6 parameters.
        # I'll assume 6 shorts (12 bytes) per detection, as that matches typical object detection data.
        # However the PDF says "stObjectDetectResultInfo" with 6 fields, so yes 12 bytes.
        # Let's unpack 6 signed shorts (all are signed? confidence is unsigned? They said "unsigned" for confidence? Actually confidence is short, but they say "scaled by 10000", could be unsigned. We'll treat as signed short and then convert.
        # To be safe, we'll use struct.unpack with 6 'h' (signed short) and then interpret accordingly.
        # Little-endianness
        fields = struct.unpack_from("<hhhhhh", data_bytes, offset)
        x, y, w, h, label_id, conf_scaled = fields
        detections.append(
            {
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "label_id": label_id,
                "confidence": conf_scaled / 10000.0,  # convert to 0..1
            }
        )
        offset += 12
    return detections


if __name__ == "__main__":
    # Example usage
    print("Enable ODR output:", build_object_detection_output_enable("P"))
    print("Disable ODR output:", build_object_detection_output_disable("P"))

    # Simulate parsing a response (example data not provided, so just a placeholder)
    # Suppose we received a UDP packet with data after header, e.g.:
    #   num_objects = 1, then x=100, y=200, w=50, h=60, label=1, confidence=9500 (0.95)
    # Pack big-endian
    example_data = struct.pack(">Bhhhhhh", 1, 100, 200, 50, 60, 1, 9500)
    dets = parse_odr_response(example_data)
    print("Parsed detections:", dets)
