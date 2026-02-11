"""
Topotek commands examples.
Please refer to Topotek-SIP-series-Protocol.docx to see details of commands.
"""

import re
from typing import Tuple

# Precompile regex patterns for better performance
HEX_CONTINUOUS_PATTERN = re.compile(r"^[0-9A-Fa-f]+$")
HEX_SPACED_PATTERN = re.compile(r"^(?:[0-9A-Fa-f]{1,2}\s*)+$")
FRAME_HEADERS = {"#TP", "#tp", "#tP", "#Tp"}
CONTROL_BIT_MODES = {"w", "r"}


def validate_hex_input(data: str) -> None:
    """Validate hex input with optimized pattern matching."""
    if " " in data:
        if not HEX_SPACED_PATTERN.match(data):
            raise ValueError(
                "Invalid hex string. Bytes must be 1-2 hex digits separated by spaces."
            )
    else:
        if len(data) % 2 != 0 or not HEX_CONTINUOUS_PATTERN.match(data):
            raise ValueError(
                "Invalid hex string. Continuous hex must be even length and only 0-9a-f."
            )


def calculate_crc(command: bytes) -> int:
    """Calculate CRC as sum of bytes masked to 8 bits."""
    return sum(command) & 0xFF


def _get_length_bytes(frame_header: str, data_length: int) -> Tuple[bytes, bool]:
    """
    Get length bytes and control bit based on frame header.
    Returns tuple of (length_bytes, control_bit).
    """
    header_handlers = {
        "#TP": lambda: (b"2", True),
        "#tp": lambda: (
            f"{data_length:X}".encode("ascii")
            if data_length <= 0x0F
            else _raise_value_error("Data length exceeds maximum for #tp (15 bytes)."),
            True,
        ),
        "#tP": lambda: (
            data_length.to_bytes(1, "big")
            if data_length <= 0xFF
            else _raise_value_error("Data length exceeds maximum for #tP (255 bytes)."),
            True,
        ),
        "#Tp": lambda: (
            data_length.to_bytes(2, "big")
            if data_length <= 0xFFFF
            else _raise_value_error(
                "Data length exceeds maximum for #Tp (65535 bytes)."
            ),
            False,
        ),
    }

    if frame_header not in header_handlers:
        raise ValueError("Invalid frame header")

    return header_handlers[frame_header]()


def _raise_value_error(message: str):
    """Helper to raise ValueError for use in lambda expressions."""
    raise ValueError(message)


def _process_data(data: str, data_mode: str, input_space_separated: bool) -> bytes:
    """Process data based on mode and format."""
    if data_mode == "ASCII":
        return data.encode("ascii")

    if data_mode == "Hex":
        validate_hex_input(data)
        if input_space_separated:
            return bytes(int(b, 16) for b in data.split())
        return bytes.fromhex(data)

    raise ValueError(f"Unsupported data_mode: {data_mode}")


def _format_output(
    cmd: bytearray, output_format: str, output_space_separated: bool
) -> str:
    """Format the output based on specified format."""
    if output_format == "ASCII":
        try:
            return cmd.decode("ascii")
        except UnicodeDecodeError:
            raise ValueError("Command contains non-ASCII bytes; choose hex output.")

    if output_format == "Hex":
        hex_str = cmd.hex().upper()
        if output_space_separated:
            return " ".join(hex_str[i : i + 2] for i in range(0, len(hex_str), 2))
        return hex_str

    raise ValueError(f"Unsupported output_format: {output_format}")


def build_command(
    frame_header: str,
    source_address: str,
    destination_address: str,
    control_bit: str,
    identifier_bit: str,
    data: str,
    data_mode: str = "ASCII",
    input_space_separated: bool = False,
    output_format: str = "ASCII",
    output_space_separated: bool = False,
) -> str:
    """
    Assemble a command string.

    Parameters:
      frame_header: one of '#TP', '#tp', '#tP', '#Tp'
      source_address: single letter source code, e.g. 'P'
      destination_address: single letter dest code, e.g. 'G'
      control_bit: 'w' or 'r' (empty when frame_header='#Tp')
      identifier_bit: three-character command identifier
      data: payload string, ASCII or hex
      data_mode: 'ASCII' or 'Hex'
      input_space_separated: whether hex input is space-separated
      output_format: 'ASCII' or 'Hex'
      output_space_separated: whether to insert spaces in hex output

    Returns:
      The assembled command as a string in ASCII or hex form.

    Raises:
      ValueError on invalid parameters or data.
    """

    # Input validation
    if frame_header not in FRAME_HEADERS:
        raise ValueError(f"Unsupported frame header: {frame_header}")

    if len(source_address) != 1 or len(destination_address) != 1:
        raise ValueError("Address bits must be single characters.")

    if len(identifier_bit) != 3:
        raise ValueError("Identifier bit must be exactly 3 characters.")

    if frame_header != "#Tp" and control_bit not in CONTROL_BIT_MODES:
        raise ValueError(f"Control bit must be 'w' or 'r' for {frame_header}")

    # Process data
    data_bytes = _process_data(data, data_mode, input_space_separated)

    # Get length bytes and control bit
    length_bytes, expected_control_bit = _get_length_bytes(
        frame_header, len(data_bytes)
    )

    # Assemble command
    cmd = bytearray()
    cmd.extend(frame_header.encode("ascii"))
    cmd.extend(source_address.encode("ascii"))
    cmd.extend(destination_address.encode("ascii"))
    cmd.extend(length_bytes)

    if expected_control_bit:
        cmd.extend(control_bit.encode("ascii"))

    cmd.extend(identifier_bit.encode("ascii"))
    cmd.extend(data_bytes)

    # Calculate and append CRC
    crc_val = calculate_crc(cmd)
    cmd.extend(f"{crc_val:02X}".encode("ascii"))

    # Format output
    return _format_output(cmd, output_format, output_space_separated)
