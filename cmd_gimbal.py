"""Gimbal control commands for Topotek.

This module provides functions to control the gimbal including:
- PTZ movements (up/down/left/right/center/lock/follow/calibration)
- Speed mode (continuous rotation) for yaw, pitch, roll, or combinations
- Magnetic-encoded absolute angle positioning (relative to aircraft body)
- Gyroscopic absolute angle positioning (world-stabilized)
- Pose acquisition (read current magnetic angles)
- Active posture transmission (enable/disable automatic sending)
- Gyro attitude acquisition (read gyro-stabilized angles)
- Active gyro attitude transmission (enable/disable automatic sending)
- Motor on/off control
- Serial number read

Protocol sections:
- 4.1 (PTZ)
- 4.2 (speed mode)
- 4.3.1 (magnetic-encoded angle control)
- 4.3.2 (gyro angle control)
- 4.3.3 (encoded pose read - GAC)
- 4.3.4 (active posture - GAA)
- 4.3.5 (gyro attitude read - GIC)
- 4.3.6 (active gyro attitude - GIA)
- 4.4 (motor switch - GMS)
- 4.5.1 (serial number read - VER)

All functions return the command string ready to be sent over UART or UDP.
For network transmission, use source='P'; for UART use source='U'.
"""

from topotek_protocol import build_command, signed_to_hex

# ----------------------------------------------------------------------
# PTZ simple moves (section 4.1)
# ----------------------------------------------------------------------
PTZ_ACTIONS = {
    "stop": "00",  # Stop all movement
    "up": "01",  # Tilt up
    "down": "02",  # Tilt down
    "left": "03",  # Pan left
    "right": "04",  # Pan right
    "home": "05",  # Return to center/home position
    "lock_head": "06",  # Lock gimbal head
    "follow": "07",  # Follow mode
    "follow_lock_switch": "08",  # Switch between follow and lock
    "calibrate": "09",  # Gimbal calibration
    "one_click_down": "0A",  # One-click pitch down (e.g., to look at ground)
}


def build_set_ptz(source: str, action: str) -> str:
    """
    Build a PTZ movement command.

    This command performs simple directional moves or special functions
    like calibration. It is a fixed-length command with header "#TP".

    Args:
        source: Source address ('P' for network, 'U' for UART).
        action: One of the keys in PTZ_ACTIONS.

    Returns:
        ASCII command string (e.g., "#TP P G 2 w PTZ 01 CR").

    Example:
        >>> build_set_ptz('P', 'up')
        '#TP P G 2 w PTZ 01 ??'   (CRC added automatically)
    """
    if action not in PTZ_ACTIONS:
        raise ValueError(f"action must be one of {list(PTZ_ACTIONS.keys())}")
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit="PTZ",
        data=PTZ_ACTIONS[action],
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Speed mode (section 4.2)
# ----------------------------------------------------------------------
def build_set_gimbal_speed(
    source: str,
    axis: str,
    speed_a: float,
    speed_b: float = 0,
    speed_c: float = 0,
) -> str:
    """
    Control gimbal rotation speed in continuous mode.

    This command makes the gimbal rotate continuously at the specified speed(s).
    The direction is determined by the right-hand rule:
    - For Yaw, a positive speed will direct you right, while a negative one will direct you left.
    - For Pitch, positive values corresponds for going down, and negative values for going up.
    - For Roll, set positive values to roll clockwise, and negative to roll counterclockwise.

    Single-axis commands use "#TP" header; multi-axis use "#tp".

    Args:
        source: Source address ('P' or 'U').
        axis: One of:
            'Y'  (yaw only)
            'P'  (pitch only)
            'R'  (roll only)
            'YP' (yaw + pitch)
            'RP' (roll + pitch)
            'YPR'(yaw + pitch + roll)
        speed_a: Speed for first axis, range -9.9..+9.9 (0.1°/s).
        speed_b: Speed for second axis (required for YP, RP, YPR).
        speed_c: Speed for third axis (required for YPR).

    Returns:
        Command string (ASCII for all cases).

    Raises:
        ValueError if parameters are out of range.

    Example:
        >>> build_set_gimbal_speed('P', 'Y', 4.5)          # yaw right at 4.5°/s
        '#TP P G 2 w GSY 2D ??'

        >>> build_set_gimbal_speed('P', 'YP', 3.0, -1.5)   # yaw 3.0°/s right, pitch 1.5°/s up
        '#tp P G 4 w GSM 1E F1 ??'
    """
    if axis not in ["Y", "P", "R", "YP", "RP", "YPR"]:
        raise ValueError(
            "Invalid axis value. Must be one of 'Y', 'P', 'R', 'YP', 'RP', 'YPR'."
        )
    if not (-9.9 <= speed_a <= 9.9):
        raise ValueError("speed_a must be between -9.9 and 9.9.")
    if not (-9.9 <= speed_b <= 9.9):
        raise ValueError("speed_b must be between -9.9 and 9.9.")
    if not (-9.9 <= speed_c <= 9.9):
        raise ValueError("speed_c must be between -9.9 and 9.9.")

    if axis in ["Y", "P", "R"]:
        frame_header = "#TP"
        identifier_bit = f"GS{axis}"
        data = signed_to_hex(int(round(speed_a * 10)), digits=2)  # 2 hex digits
    elif axis in ["YP", "RP"]:
        frame_header = "#tp"
        if axis == "YP":
            identifier_bit = "GSM"
        else:  # RP
            identifier_bit = "RPS"
        data = signed_to_hex(int(round(speed_a * 10)), 2) + signed_to_hex(
            int(round(speed_b * 10)), 2
        )
    else:  # YPR
        frame_header = "#tp"
        identifier_bit = "YPR"
        data = (
            signed_to_hex(int(round(speed_a * 10)), 2)
            + signed_to_hex(int(round(speed_b * 10)), 2)
            + signed_to_hex(int(round(speed_c * 10)), 2)
        )

    return build_command(
        frame_header=frame_header,
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier_bit,
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Magnetic-encoded angle control (section 4.3.1)
# ----------------------------------------------------------------------
def build_set_gimbal_mag_angle(
    source: str,
    axis: str,
    angle_a: float,
    speed_a: float,
    angle_b: float = 0.0,
    speed_b: float = 0.0,
) -> str:
    """
    Move gimbal to an absolute angle using magnetic encoders (aircraft-relative).

    The target angle is interpreted relative to the aircraft body. For example,
    setting pitch to 90° makes the camera point straight down when the aircraft
    is level, but if the aircraft tilts, the camera tilts with it.

    Args:
        source: Source address.
        axis: 'Y' (yaw), 'P' (pitch), 'R' (roll) for single axis,
              or 'YP' for yaw + pitch.
        angle_a: Angle in degrees. Range:
                 Y: -150.00 .. +150.00
                 P:  -90.00 ..  +90.00
                 R:  -90.00 ..  +90.00
                 YP: yaw part (same as Y range)
        speed_a: Rotation speed for first axis, 0..9.9 (0.1°/s).
        angle_b: Pitch angle when axis='YP' (range -90.00..+90.00).
        speed_b: Pitch speed when axis='YP', 0..9.9.

    Returns:
        ASCII command string (header "#tp").

    Example:
        >>> build_set_gimbal_mag_angle('P', 'Y', -50.0, 3.0) # yaw to -50° at 3.0°/s
        '#tp P G 6 w GAY EC78 1E ??'   (EC78 = -5000, 1E = 30)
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
    if not (0 <= speed_a <= 9.9):
        raise ValueError("speed_a must be between 0 and 9.9")
    if axis == "YP" and not (0 <= speed_b <= 9.9):
        raise ValueError("speed_b must be between 0 and 9.9 for Pitch axis")

    if axis in ["Y", "P", "R"]:
        min_a, max_a = ranges[axis]
        if not (min_a <= angle_a <= max_a):
            raise ValueError(f"Angle for {axis} must be in [{min_a}, {max_a}]")
        angle_hex = signed_to_hex(int(round(angle_a * 100)), digits=4)
        speed_hex = f"{int(round(speed_a * 10)):02X}"
        data = angle_hex + speed_hex
        identifier = f"GA{axis}"
    else:  # YP
        yaw_min, yaw_max = ranges["YP"]["yaw"]
        pitch_min, pitch_max = ranges["YP"]["pitch"]
        if not (yaw_min <= angle_a <= yaw_max):
            raise ValueError(f"Yaw angle must be in [{yaw_min}, {yaw_max}]")
        if not (pitch_min <= angle_b <= pitch_max):
            raise ValueError(f"Pitch angle must be in [{pitch_min}, {pitch_max}]")
        yaw_hex = signed_to_hex(int(round(angle_a * 100)), digits=4)
        yaw_speed_hex = f"{int(round(speed_a * 10)):02X}"
        pitch_hex = signed_to_hex(int(round(angle_b * 100)), digits=4)
        pitch_speed_hex = f"{int(round(speed_b * 10)):02X}"
        data = yaw_hex + yaw_speed_hex + pitch_hex + pitch_speed_hex
        identifier = "GAM"

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier,
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Gyroscopic angle control (section 4.3.2)
# ----------------------------------------------------------------------
def build_set_gimbal_gyro_angle(
    source: str,
    axis: str,
    angle_a: float,
    speed_a: float,
    angle_b: float = 0.0,
    speed_b: float = 0.0,
) -> str:
    """
    Move gimbal to an absolute angle in world coordinates (gyro-stabilized).

    The target angle is interpreted in a world-fixed coordinate system.
    For example, setting pitch to 90° makes the camera point straight down
    regardless of aircraft attitude.

    Args:
        source: Source address.
        axis: 'Y', 'P', 'R' for single axis, or 'YP' for yaw + pitch.
        angle_a: Angle in degrees. Same ranges as magnetic angle.
        speed_a: Rotation speed for first axis, 0..9.9 (0.1°/s).
        angle_b: Pitch angle when axis='YP' (range -90.00..+90.00).
        speed_b: Pitch speed when axis='YP', 0..9.9.

    Returns:
        ASCII command string (header "#tp").

    Example:
        >>> build_set_gimbal_gyro_angle('P', 'Y', -50.0, 3.0) # yaw to -50° at 3.0°/s
        '#tp P G 6 w GIG EC78 1E ??'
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
    if not (0 <= speed_a <= 9.9):
        raise ValueError("speed_a must be between 0 and 9.9")
    if axis == "YP" and not (0 <= speed_b <= 9.9):
        raise ValueError("speed_b must be between 0 and 9.9 for Pitch axis")

    if axis in ["Y", "P", "R"]:
        min_a, max_a = ranges[axis]
        if not (min_a <= angle_a <= max_a):
            raise ValueError(f"Angle for {axis} must be in [{min_a}, {max_a}]")
        angle_hex = signed_to_hex(int(round(angle_a * 100)), digits=4)
        speed_hex = f"{int(round(speed_a * 10)):02X}"
        data = angle_hex + speed_hex
        identifier = f"GI{axis}"  # GIG, GIP, GIR
    else:  # YP
        yaw_min, yaw_max = ranges["YP"]["yaw"]
        pitch_min, pitch_max = ranges["YP"]["pitch"]
        if not (yaw_min <= angle_a <= yaw_max):
            raise ValueError(f"Yaw angle must be in [{yaw_min}, {yaw_max}]")
        if not (pitch_min <= angle_b <= pitch_max):
            raise ValueError(f"Pitch angle must be in [{pitch_min}, {pitch_max}]")
        yaw_hex = signed_to_hex(int(round(angle_a * 100)), digits=4)
        yaw_speed_hex = f"{int(round(speed_a * 10)):02X}"
        pitch_hex = signed_to_hex(int(round(angle_b * 100)), digits=4)
        pitch_speed_hex = f"{int(round(speed_b * 10)):02X}"
        data = yaw_hex + yaw_speed_hex + pitch_hex + pitch_speed_hex
        identifier = "GIM"

    return build_command(
        frame_header="#tp",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier,
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Magnetic pose acquisition (GAC, section 4.3.3)
# ----------------------------------------------------------------------
def build_read_gimbal_mag_pose(source: str) -> str:
    """
    Read current gimbal angles from magnetic encoders.

    The response from the gimbal will contain three 4-character hex values
    representing yaw, pitch, and roll (signed 16-bit, 0.01° per LSB).

    Args:
        source: Source address.

    Returns:
        ASCII command string.

    Example:
        >>> build_read_gimbal_mag_pose('P')
        '#TP P G 2 r GAC 00 ??'
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GAC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Magnetic posture active transmission (GAA, section 4.3.4)
# ----------------------------------------------------------------------
def build_enable_gimbal_mag_pose_output(source: str, enable: bool) -> str:
    """
    Enable or disable automatic transmission of magnetic-encoded posture.

    When enabled, the gimbal periodically sends its posture (GAC data)
    without being queried.

    Args:
        source: Source address.
        enable: True to enable, False to disable.

    Returns:
        ASCII command string.

    Example:
        >>> build_enable_gimbal_mag_pose_output('P', True)
        '#TP P G 2 w GAA 01 ??'
    """
    data = "01" if enable else "00"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit="GAA",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_query_gimbal_mag_pose_output(source: str) -> str:
    """
    Query whether automatic magnetic pose transmission is enabled.

    Returns:
        ASCII command string.

    Example:
        >>> build_query_gimbal_mag_pose_output('P')
        '#TP P G 2 r GAA 00 ??'
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GAA",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Gyro attitude acquisition (GIC, section 4.3.5)
# ----------------------------------------------------------------------
def build_read_gimbal_gyro_attitude(source: str) -> str:
    """
    Read current gyroscope-stabilized attitude (world-fixed).

    The response contains yaw, pitch, roll as 4-char hex values.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GIC",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Gyro attitude active transmission (GIA, section 4.3.6)
# ----------------------------------------------------------------------
def build_enable_gimbal_gyro_attitude_output(source: str, enable: bool) -> str:
    """
    Enable or disable automatic sending of gyro-stabilized attitude.

    Args:
        source: Source address.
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
        identifier_bit="GIA",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_query_gimbal_gyro_attitude_output(source: str) -> str:
    """
    Query whether gyro attitude active transmission is enabled.

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GIA",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Gimbal motor switch (GMS, section 4.4)
# ----------------------------------------------------------------------
def build_enable_gimbal_motor(source: str, enable: bool) -> str:
    """
    Turn gimbal motors on or off.

    Args:
        source: Source address.
        enable: True to turn on, False to turn off.

    Returns:
        ASCII command string.

    Example:
        >>> build_enable_gimbal_motor('P', True)
        '#TP P G 2 w GMS 01 ??'
    """
    data = "01" if enable else "00"
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit="GMS",
        data=data,
        data_mode="ASCII",
        output_format="ASCII",
    )


def build_query_gimbal_motor(source: str) -> str:
    """
    Query motor state (on/off).

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="GMS",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Serial number read (VER, section 4.5.1)
# ----------------------------------------------------------------------
def build_read_gimbal_serial(source: str) -> str:
    """
    Read gimbal serial number (14-character response).

    Returns:
        ASCII command string.
    """
    return build_command(
        frame_header="#TP",
        source_address=source,
        destination_address="G",
        control_bit="r",
        identifier_bit="VER",
        data="00",
        data_mode="ASCII",
        output_format="ASCII",
    )


# ----------------------------------------------------------------------
# Demonstration of all commands (if run as script)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 70)
    print("\tGIMBAL COMMAND EXAMPLES (source='P' for network)")
    print("=" * 70)

    print("\n--- PTZ Commands ---")
    for act in [
        "stop",
        "up",
        "down",
        "left",
        "right",
        "home",
        "lock_head",
        "follow",
        "follow_lock_switch",
        "calibrate",
        "one_click_down",
    ]:
        print(f"\t{act:20} : {build_set_ptz('P', act)}")

    print("\n--- Speed Mode ---")
    angles = {"Y": "Yaw", "P": "Pitch", "R": "Roll"}
    speeds = [-7, -1.3, 0, 1.3, 7.0]
    for axis, name in angles.items():
        print(f"\t{name}:")
        for sp in speeds:
            print(f"\t  {sp:2.1f}°/s : {build_set_gimbal_speed('P', axis, sp)}")

    print("\n  YP (yaw+pitch) :", build_set_gimbal_speed("P", "YP", 9.9, -3.0))
    print("\tRP (roll+pitch):", build_set_gimbal_speed("P", "RP", 4.5, -1.5))
    print("\tYPR (all three):", build_set_gimbal_speed("P", "YPR", 4.5, -3.0, 1.5))

    print("\n--- Magnetic Angle (aircraft-relative) ---")
    for ax, ang, sp in [("Y", -50.0, 3), ("P", 45.5, 2), ("R", -10.0, 1.5)]:
        print(
            f"\t{ax} to {ang:5.1f}° at speed {sp:1.1f} : {build_set_gimbal_mag_angle('P', ax, ang, sp)}"
        )
    print(
        "\tYP (yaw&pitch) :", build_set_gimbal_mag_angle("P", "YP", -50.0, 3, 20.0, 2.5)
    )

    print("\n--- Gyro Angle (world-stabilized) ---")
    for ax, ang, sp in [("Y", -50.0, 3), ("P", 45.5, 2), ("R", -10.0, 1.5)]:
        print(
            f"\t{ax} to {ang:5.1f}° at speed {sp:1.1f} : {build_set_gimbal_gyro_angle('P', ax, ang, sp)}"
        )
    print(
        "\tYP (yaw&pitch)  :",
        build_set_gimbal_gyro_angle("P", "YP", -50.0, 3, 20.0, 2.5),
    )

    print("\n--- Read Magnetic Pose (GAC) ---")
    print("\t", build_read_gimbal_mag_pose("P"))

    print("\n--- Active Posture Transmission (GAA) ---")
    print("\tEnable :", build_enable_gimbal_mag_pose_output("P", True))
    print("\tDisable:", build_enable_gimbal_mag_pose_output("P", False))
    print("\tQuery  :", build_query_gimbal_mag_pose_output("P"))

    print("\n--- Read Gyro Attitude (GIC) ---")
    print("\t", build_read_gimbal_gyro_attitude("P"))

    print("\n--- Active Gyro Attitude Transmission (GIA) ---")
    print("\tEnable :", build_enable_gimbal_gyro_attitude_output("P", True))
    print("\tDisable:", build_enable_gimbal_gyro_attitude_output("P", False))
    print("\tQuery  :", build_query_gimbal_gyro_attitude_output("P"))

    print("\n--- Motor Switch (GMS) ---")
    print("\tOn  :", build_enable_gimbal_motor("P", True))
    print("\tOff :", build_enable_gimbal_motor("P", False))
    print("\tRead:", build_query_gimbal_motor("P"))

    print("\n--- Serial Number Read (VER) ---")
    print("\t", build_read_gimbal_serial("P"))
