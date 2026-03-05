"""Module for generating GPS command examples using the Topotek command parser.

Command reference: Protocol document section 8.5 "GPS"

The GPS command (identifier "GPS") sends the following information to the system:
- Yaw (heading) of the aircraft
- Longitude
- Latitude
- Altitude

All numeric values are packed in little-endian binary format as follows:
┌─────────────┬──────────────┬──────────────┬──────────────┐
│ yaw (int16) │ lon (uint32) │ lat (uint32) │ alt (uint32) │
└─────────────┴──────────────┴──────────────┴──────────────┘
   2 bytes        4 bytes        4 bytes        4 bytes

Scaling:
- Yaw:   degrees x 100   (range -18000 .. 18000, e.g. 2.70° → 270)
- Longitude: degrees x 1e7 (range -1800000000 .. 1800000000, e.g. 120.20208° → 1202020800)
- Latitude:  degrees x 1e7 (range -900000000 .. 900000000, e.g. 30.18374° → 301837400)
- Altitude:  meters   x 1000 (range -500000 .. 10000000, e.g. 0.500 m → 500)

Address mapping:
- source_address: 'P' (Network) or 'U' (UART) - who sends the command
- destination_address: 'D' (System and Image) - GPS data is consumed by the system

The command uses frame header "#tp" (variable length, data length in ASCII hex)
and control bit 'w' (write). The output is typically in hex format for easy
transmission over binary-safe channels.
"""

import struct

from topotek_cmd_parse import build_command


def build_gps_command(
    yaw_deg: float,
    lon_deg: float,
    lat_deg: float,
    alt_m: float,
    source: str = "U",
    output_space_separated: bool = True,
) -> str:
    """
    Build a GPS command.

    Parameters:
      yaw_deg:   Yaw angle in degrees (°). Scaled by 100 and stored as int16.
      lon_deg:   Longitude in degrees. Scaled by 1e7 and stored as uint32.
      lat_deg:   Latitude in degrees. Scaled by 1e7 and stored as uint32.
      alt_m:     Altitude in meters. Scaled by 1000 and stored as uint32.
      source:    Source address character ('P' for network, 'U' for UART).
      output_space_separated: Whether to insert spaces in hex output.

    Returns:
      Complete Hex command string (with spaces if requested).

    Example:
      >>> build_gps_command(2.70, 120.20208, 30.18374, 0.500, source='P')
      '#tp P D 12 w GPS 0E 01 06 2E D2 9D 47 01 1F D0 00 00 F4 01 ??'
    """
    # Scale values to integer representation
    yaw_val = int(round(yaw_deg * 100))
    lon_val = int(round(lon_deg * 1e7))
    lat_val = int(round(lat_deg * 1e7))
    alt_val = int(round(alt_m * 1000))

    # Pack fields in little-endian order: H = uint16, I = uint32
    data_bytes = struct.pack("<HIII", yaw_val, lon_val, lat_val, alt_val)

    # Convert to space-separated hex string
    data_hex = " ".join(f"{b:02X}" for b in data_bytes)

    # Assemble full command using build_command
    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="GPS",
        data=data_hex,
        data_mode="HEX",
        input_space_separated=True,
        output_format="HEX",
        output_space_separated=output_space_separated,
    )


if __name__ == "__main__":
    # Example: yaw 2.70°, lon 120.20208°, lat 30.18374°, alt 0.500 m
    gps_cmd = build_gps_command(
        yaw_deg=2.70,
        lon_deg=120.20208,
        lat_deg=30.18374,
        alt_m=0.500,
        source="P",
    )
    print("\tGPS Command =", gps_cmd)
