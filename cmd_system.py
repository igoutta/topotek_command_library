"""System management commands for Topotek.

This module provides functions for system-level operations:
- Memory card capacity (SDC) - read remaining or total space
- Local time set (TIM) - set local time
- UTC time set (UTC) - set UTC time
- System version (VSN) - read firmware version

Protocol sections:
- 5.5 (SDC - Memory card capacity)
- 5.10 (TIM - Local time)
- 5.10 (UTC - UTC time)
- 5.16 (VSN - Version number read)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from topotek_protocol import build_command


# ----------------------------------------------------------------------
# SDC - Memory card capacity (section 5.5)
# ----------------------------------------------------------------------
def build_read_sd_card(source: str, which: str) -> str:
    """Read memory card capacity."""
    if which not in ("remaining", "total"):
        raise ValueError("which must be 'remaining' or 'total'")
    data = "00" if which == "remaining" else "01"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="SDC",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_sd_card_response(response: str) -> Optional[int]:
    """Parse SDC response to get capacity in MB."""
    match = re.search(r"SDC([0-9A-F]{8})", response.upper())
    return int(match.group(1), 16) if match else None


# ----------------------------------------------------------------------
# TIM - Local time set (section 5.10)
# ----------------------------------------------------------------------
def build_set_local_time(
    source: str,
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: int,
) -> str:
    """Set local time with explicit date/time (YYYYMMDDHHMMSS)."""
    if not (1 <= month <= 12):
        raise ValueError("month must be 1..12")
    if not (1 <= day <= 31):
        raise ValueError("day must be 1..31")
    if not (0 <= hour <= 23):
        raise ValueError("hour must be 0..23")
    if not (0 <= minute <= 59):
        raise ValueError("minute must be 0..59")
    if not (0 <= second <= 59):
        raise ValueError("second must be 0..59")
    data = f"{year:04d}{month:02d}{day:02d}{hour:02d}{minute:02d}{second:02d}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="TIM",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_set_current_local_time(source: str, utc_offset: int = -5) -> str:
    """Set local time using current system time plus offset (e.g., UTC-5)."""
    utc_now = datetime.now(timezone.utc)
    local = utc_now + timedelta(hours=utc_offset)
    return build_set_local_time(
        source=source,
        year=local.year,
        month=local.month,
        day=local.day,
        hour=local.hour,
        minute=local.minute,
        second=local.second,
    )


# ----------------------------------------------------------------------
# UTC - UTC time set (section 5.10)
# ----------------------------------------------------------------------
def build_set_utc_time(
    source: str,
    hour: int,
    minute: int,
    second: int,
    day: int,
    month: int,
    year: int,  # two-digit year
) -> str:
    """Set UTC time with explicit date/time (HHMMSSDDMMYY)."""
    if not (0 <= hour <= 23):
        raise ValueError("hour must be 0..23")
    if not (0 <= minute <= 59):
        raise ValueError("minute must be 0..59")
    if not (0 <= second <= 59):
        raise ValueError("second must be 0..59")
    if not (1 <= day <= 31):
        raise ValueError("day must be 1..31")
    if not (1 <= month <= 12):
        raise ValueError("month must be 1..12")
    if not (0 <= year <= 99):
        raise ValueError("year must be 0..99")
    data = f"{hour:02d}{minute:02d}{second:02d}{day:02d}{month:02d}{year:02d}"
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="UTC",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_set_current_utc_time(source: str) -> str:
    """Set UTC time using current system UTC time."""
    utc_now = datetime.now(timezone.utc)
    year_two_digit = utc_now.year % 100
    return build_set_utc_time(
        source=source,
        hour=utc_now.hour,
        minute=utc_now.minute,
        second=utc_now.second,
        day=utc_now.day,
        month=utc_now.month,
        year=year_two_digit,
    )


# ----------------------------------------------------------------------
# VSN - Version number read (section 5.16)
# ----------------------------------------------------------------------
def build_read_system_version(source: str) -> str:
    """Read system firmware version."""
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="D",
        control_bit="r",
        identifier_bit="VSN",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


def parse_version_response(response: str) -> Optional[str]:
    """Extract version string from VSN response."""
    match = re.search(r"VSN([0-9A-Z]+)", response.upper())
    return match.group(1) if match else None


# ----------------------------------------------------------------------
# Demonstration
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("\tSYSTEM COMMAND EXAMPLES (source='P' for network)")
    print("=" * 70)

    print("\n--- SDC (Memory Card) ---")
    print("\tremaining:", build_read_sd_card("P", "remaining"))
    print("\ttotal:    ", build_read_sd_card("P", "total"))

    print("\n--- TIM (Local Time) ---")
    print(
        "\texplicit (2025-03-20 14:30:45):",
        build_set_local_time("P", 2025, 3, 20, 14, 30, 45),
    )
    print(
        "\tcurrent Ecuador time (UTC-5):",
        build_set_current_local_time("P", utc_offset=-5),
    )

    print("\n--- UTC ---")
    print(
        "\texplicit (06:30:45 2025-03-20):",
        build_set_utc_time("P", 6, 30, 45, 20, 3, 25),
    )
    print("\tcurrent UTC time:", build_set_current_utc_time("P"))

    print("\n--- VSN (Version) ---")
    print("\tread:", build_read_system_version("P"))

    print("\n--- Response Parsing Examples ---")
    sdc_resp = "#tpDU4rSDC0A000000??"
    print(f"\tSDC: '{sdc_resp}' -> {parse_sd_card_response(sdc_resp)} MB")

    vsn_resp = "#tpDU5rVSN00??"
    print(f"\tVSN: '{vsn_resp}' -> {parse_version_response(vsn_resp)}")
