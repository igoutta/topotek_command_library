"""
Topotek commands examples.
Please refer to Topotek-SIP-series-Protocol.docx to see details of commands.
"""

import re
from typing import Callable, Dict, Tuple

# Precompile regex patterns for better performance
HEX_CONTINUOUS_PATTERN = re.compile(r"^[0-9A-Fa-f]+$")
HEX_SPACED_PATTERN = re.compile(r"^(?:[0-9A-Fa-f]{1,2}\s*)+$")
FRAME_HEADERS = {"#TP", "#tp", "#tP", "#Tp"}
CONTROL_BIT_MODES = {"w", "r"}


# ---- Helper for signed integer to hex conversion (two's complement) ----
def signed_to_hex(value: int, digits: int = 2) -> str:
    """
    Convert a signed integer to an uppercase hexadecimal string
    using two's complement representation.
    """
    if digits not in (2, 4):
        raise ValueError("digits must be 2 or 4")
    mask = 0xFF if digits == 2 else 0xFFFF
    return f"{(value & mask):0{digits}X}"


# ---- Header handling (fast lookup) ----
def _header_TP(data_length: int) -> Tuple[bytes, bool]:
    return b"2", True


def _header_tp(data_length: int) -> Tuple[bytes, bool]:
    if data_length > 0x0F:
        raise ValueError("Data length exceeds maximum for #tp (15 bytes).")
    return f"{data_length:X}".encode("ascii"), True


def _header_tP(data_length: int) -> Tuple[bytes, bool]:
    if data_length > 0xFF:
        raise ValueError("Data length exceeds maximum for #tP (255 bytes).")
    return data_length.to_bytes(1, "big"), True


def _header_Tp(data_length: int) -> Tuple[bytes, bool]:
    if data_length > 0xFFFF:
        raise ValueError("Data length exceeds maximum for #Tp (65535 bytes).")
    return data_length.to_bytes(2, "big"), False


_HEADER_HANDLERS: Dict[str, Callable[[int], Tuple[bytes, bool]]] = {
    "#TP": _header_TP,
    "#tp": _header_tp,
    "#tP": _header_tP,
    "#Tp": _header_Tp,
}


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


def _process_data(data: str, data_mode: str, input_space_separated: bool) -> bytes:
    """Process data based on mode and format."""
    mode = data_mode.upper()
    if mode == "ASCII":
        return data.encode("ascii")
    if mode == "HEX":
        validate_hex_input(data)
        if input_space_separated:
            return bytes(int(b, 16) for b in data.split())
        return bytes.fromhex(data)
    raise ValueError(f"Unsupported data_mode: {data_mode}")


def _format_output(
    cmd: bytearray, output_format: str, output_space_separated: bool
) -> str:
    """Format the output based on specified format."""
    fmt = output_format.upper()
    if fmt == "ASCII":
        try:
            return cmd.decode("ascii")
        except UnicodeDecodeError:
            raise ValueError("Command contains non-ASCII bytes; choose hex output.")
    if fmt == "HEX":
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
      data_mode: 'ASCII' or 'HEX' (case-insensitive)
      input_space_separated: whether hex input is space-separated
      output_format: 'ASCII' or 'HEX'
      output_space_separated: whether to insert spaces in hex output

    Returns:
      The assembled command as a string in ASCII or hex form.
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

    # Get length bytes and control bit expectation
    handler = _HEADER_HANDLERS[frame_header]
    length_bytes, expects_control_bit = handler(len(data_bytes))

    # Assemble command
    cmd = bytearray()
    cmd.extend(frame_header.encode("ascii"))
    cmd.extend(source_address.encode("ascii"))
    cmd.extend(destination_address.encode("ascii"))
    cmd.extend(length_bytes)

    if expects_control_bit:
        cmd.extend(control_bit.encode("ascii"))

    cmd.extend(identifier_bit.encode("ascii"))
    cmd.extend(data_bytes)

    # Calculate and append CRC
    crc_val = calculate_crc(cmd)
    cmd.extend(f"{crc_val:02X}".encode("ascii"))

    # Format output
    return _format_output(cmd, output_format, output_space_separated)
