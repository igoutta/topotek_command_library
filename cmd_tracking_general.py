"""Module for generating tracking-related commands using the Topotek command parser.

Based on Topotek Tracking Protocol.pdf (sections 1-9)

This module provides functions for:
- Enabling/disabling tracking function (TRC with data 00,01,02)
- Starting target tracking with coordinates (LOC)
- Getting tracker status (TRC read)
- Getting tracker heartbeat (TRA read)
- Enabling/disabling object detection UDP output (FED)

All commands use destination 'D' (System/Image) as per examples.
For UDP communication, source address should be 'P'; for serial, use 'U'.

Reference: Topotek Tracking Protocol.pdf
"""

from topotek_protocol import build_command

# ---- Constants for TRC write commands ----
TRC_EXIT = "00"  # Disable tracking completely (stop detection)
TRC_STOP = "01"  # Stop tracking but keep detection (wait for target)
TRC_ENABLE = "02"  # Enable tracking (start detection)


def build_detection_enable(source: str) -> str:
    """
    Enable tracking function (start detection).
    Equivalent to TRC write with data "02".

    Args:
        source: Source address ('P' for network, 'U' for UART).

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_ENABLE,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_tracking_stop(source: str) -> str:
    """
    Stop current tracking but keep detection active (wait for target).
    Equivalent to TRC write with data "01".

    Args:
        source: Source address.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_STOP,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_tracking_exit(source: str) -> str:
    """
    Exit tracking function completely (disable detection and tracking).
    Equivalent to TRC write with data "00".

    Args:
        source: Source address.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TRC",
        data=TRC_EXIT,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_tracking_status_read(source: str) -> str:
    """
    Query the current tracker status.
    Sends TRC read with data "00".
    Response data: two ASCII digits: first byte = tracking mode (0 = point tracking),
                   second byte = tracking status (0=off,1=waiting,2=tracking,3=lost,4=unsupported).

    Args:
        source: Source address.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TRC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_tracker_heartbeat_read(source: str) -> str:
    """
    Query tracker heartbeat to check if algorithm is running normally.
    Should be sent every 1-3 seconds during tracking.
    Response example: #TPDU2rTRA114D (data "11" indicates normal).

    Args:
        source: Source address.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="TRA",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


if __name__ == "__main__":
    # Example usage
    print("=== Tracking Commands ===")
    print("Enable tracking:", build_detection_enable("P"))
    print("Stop tracking:  ", build_tracking_stop("P"))
    print("Exit tracking:  ", build_tracking_exit("P"))
    print("Read status:    ", build_tracking_status_read("P"))
    print("Heartbeat:      ", build_tracker_heartbeat_read("P"))
