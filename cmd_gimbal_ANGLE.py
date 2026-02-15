"""Module for generating command Move gimbal by angle using the Topotek command parser.

Using Euler angles to control gimbal angle with a fixed speed:
- Yaw (Y): Rotation around the vertical axis (heading).
- Pitch (P): Rotation around the lateral axis (tilt).
- Roll (R): Rotation around the longitudinal axis (roll).
- Yaw and Pitch together (M).

Movement direction based on the right-hand rule:
- Positive to head right, Negative to head left.
- Positive to pitch down, Negative to pitch up.
- Positive to roll clockwise, Negative to roll counter-clockwise.

Specifications:
- Yaw angle range: [-150, 150] degrees
- Pitch and Roll angle range: [-90, 90] degrees
- Speed is specified in degrees per second (deg/s) and must be between 0 and 99.
   > For example, a speed value of 30 corresponds to 3.0 deg/s.
"""

from topotek_cmd_parse import build_command


def build_gimbal_angle_command(
    source: str,
    euler_angle: str,
    angle_1: float,
    speed_1: int,
    angle_2: float = 0.0,
    speed_2: int = 0,
):
    if euler_angle not in ["Y", "P", "R", "M"]:
        raise ValueError(
            "Invalid euler_angle value. Must be one of 'Y', 'P', 'R', 'M'."
        )
    if euler_angle in ["Y", "M"]:
        if not (-150 <= angle_1 <= 150):
            raise ValueError("angle_1 must be between -150 and 150.")
    else:  # P or R
        if not (-90 <= angle_1 <= 90):
            raise ValueError("angle_1 must be between -90 and 90.")
    if not (-90 <= angle_2 <= 90):
        raise ValueError("angle_2 must be between -90 and 90.")
    if not (0 <= speed_1 <= 99):
        raise ValueError("speed_1 must be between 0 and 99.")
    if not (0 <= speed_2 <= 99):
        raise ValueError("speed_2 must be between 0 and 99.")

    if euler_angle in ["Y", "P", "R"]:
        frame_header = "#tp"
        identifier_bit = f"GI{euler_angle}"
        data = f"{hex(int(angle_1 * 100) + 0x10000)[-4:].upper()}{hex(speed_1)[-2:].upper()}"
    else:  # M for Yaw and Pitch
        frame_header = "#tp"
        identifier_bit = "GIM"
        data = f"{hex(int(angle_1 * 100) + 0x10000)[-4:].upper()}{hex(speed_1)[-2:].upper()}{hex(int(angle_2 * 100) + 0x10000)[-4:].upper()}{hex(speed_2)[-2:].upper()}"
    return build_command(
        frame_header=frame_header,
        source_address=source,  # source address: UART or Network
        destination_address="G",  # destination address: Gimbal module
        control_bit="w",  # write command
        identifier_bit=identifier_bit,  # 3-character identifier for "Speed"
        data=data,  # payload formatted as "EulerAngle:A1:Speed2"
    )


if __name__ == "__main__":
    for angle_1 in [-150, -95, 0, 95, 150]:
        ga_cmd = build_gimbal_angle_command(
            source="P",
            euler_angle="Y",
            angle_1=angle_1,
            speed_1=90,  # Between [0,99] deg/s. For example, 30 means 3.0 deg/s
        )
        print(
            "\tEuler Angle control Gimbal Command =",
            ga_cmd,
        )
    for euler_angle in ["P", "R"]:
        for angle_1 in [-90, -45, 0, 45, 90]:
            ga_cmd = build_gimbal_angle_command(
                source="P",
                euler_angle=euler_angle,
                angle_1=angle_1,
                speed_1=30,  # Between [0,99] deg/s. For example, 30 means 3.0 deg/s
            )
            print(
                "\tEuler Angle control Gimbal Command =",
                ga_cmd,
            )

    ga_cmd = build_gimbal_angle_command(
        source="P",
        euler_angle="M",  # "Y" for Yaw/Heading, "P" for Pitch, "R" for Roll and "M" for Yaw and Pitch
        angle_1=0,
        speed_1=45,
        angle_2=0,
        speed_2=45,
    )
    print("\tYaw and Pitch angle control Gimbal Command =", ga_cmd)
