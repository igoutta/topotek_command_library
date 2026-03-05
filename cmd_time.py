"""Module for setting local time (Beijing) and UTC time.

Command reference: Protocol document section 10 "Time"

Local time (identifier TIM):
    Data: YYYYMMDDHHMMSS (14 ASCII digits)

UTC time (identifier UTC):
    Data: HHMMSSDDMMYY (12 ASCII digits: hours, minutes, seconds, day, month, year)

Destination is fixed to 'D' (System and Image).
Frame header: "#tp"

This module provides both explicit parameter functions and convenience functions
that automatically use the current system time.
"""

from datetime import datetime, timedelta, timezone

from topotek_cmd_parse import build_command


def build_local_time(
    source: str,
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: int,
) -> str:
    """
    Build a Local time set command (TIM) with explicit date/time.

    Args:
        source: Source address ('P' or 'U').
        year: 4-digit year.
        month: 1-12.
        day: 1-31.
        hour: 0-23.
        minute: 0-59.
        second: 0-59.

    Returns:
        ASCII command string.
    """
    # Basic validation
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


def build_current_beijing_time(source: str) -> str:
    """
    Build a Beijing time set command using the current system time,
    assuming Beijing is UTC+8.

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string.
    """
    # Get current UTC time and add 8 hours for Beijing
    utc_now = datetime.now(timezone.utc)
    beijing_now = utc_now + timedelta(hours=8)
    return build_local_time(
        source=source,
        year=beijing_now.year,
        month=beijing_now.month,
        day=beijing_now.day,
        hour=beijing_now.hour,
        minute=beijing_now.minute,
        second=beijing_now.second,
    )


def build_current_ecuador_time(source: str) -> str:
    """
    Build a Ecuador time set command using the current system time,
    assuming Ecuador is UTC-5.

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string.
    """
    # Get current UTC time and add 8 hours for Beijing
    utc_now = datetime.now(timezone.utc)
    now = utc_now + timedelta(hours=-5)
    return build_local_time(
        source=source,
        year=now.year,
        month=now.month,
        day=now.day,
        hour=now.hour,
        minute=now.minute,
        second=now.second,
    )


def build_utc_time(
    source: str,
    hour: int,
    minute: int,
    second: int,
    day: int,
    month: int,
    year: int,  # two-digit year
) -> str:
    """
    Build a UTC time set command (UTC) with explicit date/time.

    Args:
        source: Source address ('P' or 'U').
        hour: 0-23.
        minute: 0-59.
        second: 0-59.
        day: 1-31.
        month: 1-12.
        year: Two-digit year (e.g., 25 for 2025).

    Returns:
        ASCII command string.
    """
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


def build_current_utc_time(source: str) -> str:
    """
    Build a UTC time set command using the current system UTC time.

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string.
    """
    utc_now = datetime.now(timezone.utc)
    # Two-digit year: last two digits of the year
    year_two_digit = utc_now.year % 100
    return build_utc_time(
        source=source,
        hour=utc_now.hour,
        minute=utc_now.minute,
        second=utc_now.second,
        day=utc_now.day,
        month=utc_now.month,
        year=year_two_digit,
    )


if __name__ == "__main__":
    local_cmd = build_local_time("P", 2025, 3, 4, 14, 30, 45)
    print("Local time command (explicit):", local_cmd)

    utc_cmd = build_utc_time("P", 6, 30, 45, 4, 3, 25)
    print("UTC time command (explicit):    ", utc_cmd)

    # Example using current system time
    current_bj = build_current_beijing_time("P")
    print("Current Beijing time command:   ", current_bj)

    current_ec = build_current_ecuador_time("P")
    print("Current Ecuador time command:   ", current_ec)

    current_utc = build_current_utc_time("P")
    print("Current UTC time command:       ", current_utc)
