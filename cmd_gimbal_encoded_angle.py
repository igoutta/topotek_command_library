"""Module for magnetic-encoded gimbal angle control (absolute positioning).

Command reference: Protocol document section 4.3.1 "Magnetically encoded angle control"

These commands move the gimbal to a specific absolute angle, using magnetic encoders.
The angles are relative to the aircraft body (not the world). For example, setting
pitch to 90° makes the camera point straight down when the aircraft is level, but
if the aircraft tilts, the camera will tilt with it.

Available identifiers:
- GAY: Yaw angle control (range -150.00° .. +150.00°)
- GAP: Pitch angle control (range -90.00° .. +90.00°)
- GAR: Roll angle control (range -90.00° .. +90.00°)
- GAM: Combined Yaw & Pitch control

All commands use frame header "#tP" (binary length) and require hex output.
The data format for a single axis is:
    angle (4 hex chars, signed 16-bit, 0.01° per LSB) +
    speed (2 hex chars, 0..99, unit 0.1°/s)
For combined Yaw&Pitch:
    yaw_angle (4) + yaw_speed (2) + pitch_angle (4) + pitch_speed (2)

Example (move yaw to -50.00° at speed 30):
    #tP P G 6 w GAY EC78 1E ??   (EC78 = -5000, 1E = 30)
"""

from topotek_protocol import build_command, signed_to_hex


def build_gimbal_angle_mag_set(
    source: str,
    axis: str,
    angle_1: float,
    speed_1: int,
    angle_2: float = 0,
    speed_2: int = 0,
) -> str:
    """
    Build a magnetic-encoded gimbal angle control command.

    Args:
        source: Source address ('P' for network, 'U' for UART).
        axis: One of 'Y', 'P', 'R' for single axis, or 'YP' for yaw+pitch.
        angle_1: Angle for first axis in degrees (range depends on axis).
        speed_1: Rotation speed for first axis (0..99, unit 0.1 deg/s).
        angle_2: Angle for second axis if axis='YP' (pitch).
        speed_2: Speed for second axis.
        destination: Destination address (default 'G').
        output_space_separated: Insert spaces in hex output.

    Returns:
        Hex command string.

    Raises:
        ValueError on invalid parameters.
    """
    # Validate axis
    if axis not in ["Y", "P", "R", "YP"]:
        raise ValueError("axis must be 'Y', 'P', 'R', or 'YP'")

    # Angle ranges (degrees)
    ranges = {
        "Y": (-150.00, 150.00),
        "P": (-90.00, 90.00),
        "R": (-90.00, 90.00),
        "YP": {"yaw": (-150.00, 150.00), "pitch": (-90.00, 90.00)},
    }

    # Speed range
    if not (0 <= speed_1 <= 99):
        raise ValueError("speed_1 must be between 0 and 99")
    if axis == "YP" and (speed_2 is None or not (0 <= speed_2 <= 99)):
        raise ValueError("speed_2 must be between 0 and 99 for YP axis")

    # Convert angles to signed 16-bit hex (4 digits)
    if axis == "Y" or axis == "P" or axis == "R":
        min_a, max_a = ranges[axis]
        if not (min_a <= angle_1 <= max_a):
            raise ValueError(f"Angle for {axis} must be in [{min_a}, {max_a}]")
        angle_hex = signed_to_hex(int(round(angle_1 * 100)), digits=4)
        speed_hex = f"{speed_1:02X}"
        data = angle_hex + speed_hex
        identifier = f"GA{axis}"
    else:  # YP
        # angle_1 is yaw, angle_2 is pitch
        yaw_min, yaw_max = ranges["YP"]["yaw"]
        pitch_min, pitch_max = ranges["YP"]["pitch"]
        if not (yaw_min <= angle_1 <= yaw_max):
            raise ValueError(f"Yaw angle must be in [{yaw_min}, {yaw_max}]")
        if not (pitch_min <= angle_2 <= pitch_max):
            raise ValueError(f"Pitch angle must be in [{pitch_min}, {pitch_max}]")
        yaw_hex = signed_to_hex(int(round(angle_1 * 100)), digits=4)
        yaw_speed_hex = f"{speed_1:02X}"
        pitch_hex = signed_to_hex(int(round(angle_2 * 100)), digits=4)
        pitch_speed_hex = f"{speed_2:02X}"
        data = yaw_hex + yaw_speed_hex + pitch_hex + pitch_speed_hex
        identifier = "GAM"

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier,
        data=data,
    )


"""Module for gimbal magnetic-encoded pose acquisition and active transmission control.

Command reference:
- Section 3.3 "Pose acquisition" (GAC - read current magnetic angles)
- Section 3.4 "The gimbal posture is actively sent" (GAA - enable/disable automatic transmission)

GAC (read):
    Control bit: 'r'
    Identifier: GAC
    Data: "00"
    Response: #tp G U C r GAC Y0Y1Y2Y3 P0P1P2P3 R0R1R2R3 CC

GAA (set active transmission):
    Control bit: 'w'
    Identifier: GAA
    Data: x1x2 (two ASCII hex digits) - 01 enable, 00 disable

GAA (query current state):
    Control bit: 'r'
    Identifier: GAA
    Data: "00"
    Response: #TP G U 2 r GAA x1x2 CC

Destination is fixed to 'G' (gimbal).
Frame header: "#TP" (fixed length, data length 2)
"""


def build_gimbal_pose_mag_read(source: str) -> str:
    """
    Build a command to read the current magnetic-encoded gimbal pose.

    Args:
        source: Source address ('P' for network, 'U' for UART).

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GAC",
        data="00",
    )


def build_gimbal_posture_active_set(source: str, enable: bool) -> str:
    """
    Enable or disable active transmission of gimbal posture (GAA).

    Args:
        source: Source address ('P' or 'U').
        enable: True to enable, False to disable.

    Returns:
        ASCII command string.
    """
    data = "01" if enable else "00"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit="GAA",
        data=data,
    )


def build_gimbal_posture_active_read(source: str) -> str:
    """
    Query the current state of active posture transmission (GAA).

    Args:
        source: Source address ('P' or 'U').

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GAA",
        data="00",
    )


if __name__ == "__main__":
    # Single axis examples
    print("Single axis magnetic angle commands:")
    for angle in [-150, -95, 0, 95, 150]:
        cmd = build_gimbal_angle_mag_set("P", "Y", angle, 45)
        print(f"\tY with {angle}° : {cmd}")
    for ax in ["P", "R"]:
        for angle in [-90, -45, 0, 45, 90]:
            cmd = build_gimbal_angle_mag_set("P", ax, angle, 45)
            print(f"\t{ax} with {angle}° = {cmd}")

    # Dual axis example
    cmd = build_gimbal_angle_mag_set("P", "YP", -50.0, 30, 20.0, 25)
    print("  YP (yaw & pitch):", cmd)

    print("\nGimbal magnetic pose read command (Network):")
    cmd = build_gimbal_pose_mag_read("P")
    print(f"  {cmd}")

    print("\nGimbal active posture set (GAA):")
    print(f"  Enable:  {build_gimbal_posture_active_set('P', True)}")
    print(f"  Disable: {build_gimbal_posture_active_set('P', False)}")

    print("\nGimbal active posture read (GAA):")
    print(f"  {build_gimbal_posture_active_read('P')}")
