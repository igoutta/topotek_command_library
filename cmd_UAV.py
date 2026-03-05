"""Module for generating UAV attitude command examples using the Topotek parser.

Command reference: Protocol document section 8.6 "UAV attitude"

The UAV command (identifier "UAV") sends the following telemetry data:
- Yaw (heading) of the aircraft
- Pitch angle
- Roll angle
- Speed (magnitude of velocity)
- Flight path angle

All numeric values are packed in little-endian binary format as follows:
┌────────────┬──────────────┬─────────────┬───────────────┬──────────────┐
│ yaw(int16) │ pitch(int16) │ roll(int16) │ speed(uint16) │ path(uint16) │
└────────────┴──────────────┴─────────────┴───────────────┴──────────────┘
    2 bytes      2 bytes        2 bytes       2 bytes         2 bytes

Scaling:
- Yaw, pitch, roll:   degrees x 100   (ranges: yaw 0..36000, pitch/roll ±9000)
- Speed:              m/s       x 100   (0..20000, e.g. 88.90 m/s → 8890)
- Flight path angle:  degrees   x 100   (0..36000, e.g. 100.00° → 10000)

All angles are signed except speed and path (unsigned). The values are transmitted
as raw binary; the receiver must interpret them according to the defined scales.

Address mapping:
- source_address: 'P' (Network) or 'U' (UART) - who sends the command
- destination_address: 'D' (System)

The command uses frame header "#tp" (variable length, data length in ASCII hex)
and control bit 'w' (write). The output is typically in hex format.
"""

import struct

from topotek_cmd_parse import build_command


def build_uav_command(
    azimuth_deg: float,
    pitch_deg: float,
    roll_deg: float,
    speed_ms: float,
    path_angle_deg: float,
    source: str = "U",
    output_space_separated: bool = True,
) -> str:
    """
    Build a UAV attitude command.

    Parameters:
      azimuth_deg:    Yaw (azimuth) angle in degrees (°). Range 0..360.
                      Scaled by 100 and stored as int16 (signed).
      pitch_deg:      Pitch angle in degrees. Range -90..+90.
                      Scaled by 100 and stored as int16.
      roll_deg:       Roll angle in degrees. Range -90..+90.
                      Scaled by 100 and stored as int16 (signed).
      speed_ms:       Speed in m/s. Range 0..200. Scaled by 100, stored as uint16.
      path_angle_deg: Flight path angle in degrees. Range 0..360.
                      Scaled by 100, stored as uint16.
      source:         Source address character ('P' or 'U').
      output_space_separated: Whether to insert spaces in hex output.

    Returns:
      Complete Hex command string (with spaces if requested).

    Example:
      >>> build_uav_command(-120.30, 15.20, -30.80, 88.90, 100.00, source='P')
      '#tp P D 14 w UAV D2 D1 ... ??'
    """
    # Scale values
    azi_val = int(round(azimuth_deg * 100))
    pit_val = int(round(pitch_deg * 100))
    rol_val = int(round(roll_deg * 100))
    spd_val = int(round(speed_ms * 100))
    path_val = int(round(path_angle_deg * 100))

    # Pack fields in little-endian order: h = int16, H = uint16
    data_bytes = struct.pack("<hhhHH", azi_val, pit_val, rol_val, spd_val, path_val)

    # Convert to space-separated hex string
    data_hex = " ".join(f"{b:02X}" for b in data_bytes)

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="D",
        control_bit="w",
        identifier_bit="UAV",
        data=data_hex,
        data_mode="Hex",
        input_space_separated=True,
        output_format="Hex",
        output_space_separated=output_space_separated,
    )


if __name__ == "__main__":
    # Example: yaw -120.30°, pitch +15.20°, roll -30.80°, speed 88.90 m/s, path angle 100.00°
    uav_cmd = build_uav_command(
        azimuth_deg=-120.30,
        pitch_deg=15.20,
        roll_deg=-30.80,
        speed_ms=88.90,
        path_angle_deg=100.00,
        source="P",
    )
    print("\tUAV Command =", uav_cmd)
