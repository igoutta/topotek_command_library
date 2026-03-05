"""Module for generating gimbal gyroscopic angle control commands using the Topotek parser.

Command reference: Protocol document section 3.2 "Gyroscope angle control"

These commands move the gimbal to a specific absolute angle in the world coordinate system
(gyroscope-stabilized). For example, setting pitch to 90° makes the camera point straight
down regardless of aircraft attitude.

Movement direction based on the right-hand rule:
- Positive to head right, Negative to head left.
- Positive to pitch down, Negative to pitch up.
- Positive to roll clockwise, Negative to roll counter-clockwise.
Available identifiers:
- GIG: Yaw angle control (range -150.00° .. +150.00°)
- GIP: Pitch angle control (range -90.00° .. +90.00°)
- GIR: Roll angle control (range -90.00° .. +90.00°)
- GIM: Combined Yaw & Pitch control

All commands use frame header "#tP" (binary length) and require hex output.
The data format for a single axis is:
    angle (4 hex chars, signed 16‑bit, 0.01° per LSB) +
    speed (2 hex chars, 0..99, unit 0.1°/s)
For combined Yaw&Pitch:
    yaw_angle (4) + yaw_speed (2) + pitch_angle (4) + pitch_speed (2)

Destination is fixed to 'G' (gimbal).
"""

from topotek_cmd_parse import build_command, signed_to_hex


def build_gimbal_gyro_angle_command(
    source: str,
    axis: str,
    angle_1: float,
    speed_1: int,
    angle_2: float = 0.0,
    speed_2: int = 0,
    output_space_separated: bool = True,
) -> str:
    """
    Build a gyroscopic gimbal angle control command.

    Args:
        source: Source address ('P' for network, 'U' for UART).
        axis: One of 'Y', 'P', 'R' for single axis, or 'M' for yaw+pitch.
        angle_1: Angle for first axis in degrees.
        speed_1: Rotation speed for first axis (0..99, unit 0.1 deg/s).
        angle_2: Angle for second axis if axis='M' (pitch).
        speed_2: Speed for second axis if axis='M'.
        output_space_separated: Insert spaces in hex output.

    Returns:
        Hex command string.

    Raises:
        ValueError on invalid parameters.
    """
    # Validate axis
    if axis not in ["Y", "P", "R", "M"]:
        raise ValueError("axis must be 'Y', 'P', 'R', or 'M'")

    # Angle ranges (degrees)
    ranges = {
        "Y": (-150.00, 150.00),
        "P": (-90.00, 90.00),
        "R": (-90.00, 90.00),
        "M": {"yaw": (-150.00, 150.00), "pitch": (-90.00, 90.00)},
    }

    # Speed range
    if not (0 <= speed_1 <= 99):
        raise ValueError("speed_1 must be between 0 and 99")
    if axis == "M" and (speed_2 is None or not (0 <= speed_2 <= 99)):
        raise ValueError("speed_2 must be between 0 and 99 for M axis")

    # Convert angles to signed 16-bit hex (4 digits)
    if axis in ["Y", "P", "R"]:
        min_a, max_a = ranges[axis]
        if not (min_a <= angle_1 <= max_a):
            raise ValueError(f"Angle for {axis} must be in [{min_a}, {max_a}]")
        angle_hex = signed_to_hex(int(round(angle_1 * 100)), digits=4)
        speed_hex = f"{speed_1:02X}"
        data = angle_hex + speed_hex
        identifier = f"GI{axis}"  # GIG, GIP, GIR
    else:  # M
        # angle_1 is yaw, angle_2 is pitch
        yaw_min, yaw_max = ranges["M"]["yaw"]
        pitch_min, pitch_max = ranges["M"]["pitch"]
        if not (yaw_min <= angle_1 <= yaw_max):
            raise ValueError(f"Yaw angle must be in [{yaw_min}, {yaw_max}]")
        if not (pitch_min <= angle_2 <= pitch_max):
            raise ValueError(f"Pitch angle must be in [{pitch_min}, {pitch_max}]")
        yaw_hex = signed_to_hex(int(round(angle_1 * 100)), digits=4)
        yaw_speed_hex = f"{speed_1:02X}"
        pitch_hex = signed_to_hex(int(round(angle_2 * 100)), digits=4)
        pitch_speed_hex = f"{speed_2:02X}"
        data = yaw_hex + yaw_speed_hex + pitch_hex + pitch_speed_hex
        identifier = "GIM"

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier,
        data=data,
    )


if __name__ == "__main__":
    print("Single axis gyroscopic angle commands:")
    for angle in [-150, -95, 0, 95, 150]:
        ga_cmd = build_gimbal_gyro_angle_command(
            source="P", axis="Y", angle_1=angle, speed_1=90
        )
        print(
            f"\tY with {angle}° = ",
            ga_cmd,
        )
    for ax in ["P", "R"]:
        for angle in [-90, -45, 0, 45, 90]:
            ga_cmd = build_gimbal_gyro_angle_command(
                source="P", axis=ax, angle_1=angle, speed_1=30
            )
            print(
                f"\t{ax} with {angle}° = ",
                ga_cmd,
            )

    cmd = build_gimbal_gyro_angle_command("P", "M", -50.0, 30, 20.0, 25)
    print("  M (yaw & pitch):", cmd)
