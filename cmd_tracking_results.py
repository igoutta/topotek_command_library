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
- A parser to decode the binary ODR response (little-endian) into a list of dictionaries.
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
    All multi-byte fields are little-endian.

    Args:
        data_bytes: The raw bytes starting from object_detect_num (first byte after "ODR").

    Returns:
        A list of dictionaries, each with keys:
            'x', 'y' (top-left coordinates, signed),
            'w', 'h' (width, height, unsigned),
            'label_id' (object class ID),
            'confidence' (float between 0 and 1).

    Raises:
        ValueError if the data is too short or malformed.
    """
    if len(data_bytes) < 1:
        raise ValueError("Data too short: missing object_detect_num")
    num_objects = data_bytes[0]
    offset = 1
    detections = []
    # Each detection: 6 fields * 2 bytes = 12 bytes
    expected_length = 1 + num_objects * 12
    if len(data_bytes) < expected_length:
        raise ValueError(
            f"Incomplete data: expected {expected_length} bytes, got {len(data_bytes)}"
        )

    for _ in range(num_objects):
        # Unpack 6 little‑endian shorts: x, y, w, h, label_id, confidence
        fields = struct.unpack_from("<hhhhhh", data_bytes, offset)
        x, y, w, h, label_id, conf_scaled = fields
        detections.append(
            {
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "label_id": label_id,
                "confidence": conf_scaled / 10000.0,  # scale to 0..1
            }
        )
        offset += 12
    return detections


if __name__ == "__main__":
    # Example usage
    print("Enable ODR output:", build_object_detection_output_enable("P"))
    print("Disable ODR output:", build_object_detection_output_disable("P"))

    # Simulate parsing a response (little‑endian example)
    # Suppose we have 1 detection: x=100, y=200, w=50, h=60, label_id=1, confidence=9500 (0.95)
    # Pack little‑endian: first byte num_objects = 1, then 6 little‑endian shorts
    example_data = struct.pack("<Bhhhhhh", 1, 100, 200, 50, 60, 1, 9500)
    dets = parse_odr_response(example_data)
    print("Parsed detections:", dets)
