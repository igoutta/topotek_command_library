"""Module for generating command Move gimbal by speed using the Topotek command parser.

Using Euler angles to control gimbal speed:
- Yaw (Y): Rotation around the vertical axis (heading).
- Pitch (P): Rotation around the lateral axis (tilt).
- Roll (R): Rotation around the longitudinal axis (roll).
- YP: Yaw and Pitch
- RP: Roll and Pitch
- YPR: Yaw, Pitch and Roll in that specific order.

Movement direction based on the right-hand rule:
- Positive to head right, Negative to head left.
- Positive to pitch down, Negative to pitch up.
- Positive to roll clockwise, Negative to roll counter-clockwise. ?
"""

from topotek_cmd_parse import build_command


def build_gimbal_speed_command(
    source: str,
    euler_angle: str,
    speed_1: int,
    speed_2: int = 0,
    speed_3: int = 0,
):
    if euler_angle not in ["Y", "P", "R", "YP", "RP", "YPR"]:
        raise ValueError(
            "Invalid euler_angle value. Must be one of 'Y', 'P', 'R', 'YP', 'RP', 'YPR'."
        )
    if not (-99 <= speed_1 <= 99):
        raise ValueError("speed_1 must be between -99 and 99.")
    if not (-99 <= speed_2 <= 99):
        raise ValueError("speed_2 must be between -99 and 99.")
    if not (-99 <= speed_3 <= 99):
        raise ValueError("speed_3 must be between -99 and 99.")

    if euler_angle in ["Y", "P", "R"]:
        frame_header = "#TP"
        identifier_bit = f"GS{euler_angle}"
        data = f"{hex(speed_1 + 0x100)[-2:].upper()}"
    elif euler_angle in ["YP", "RP"]:
        frame_header = "#tp"
        match euler_angle:
            case "YP":
                identifier_bit = "GSM"
            case "RP":
                identifier_bit = "RPS"
            case _:
                raise ValueError(
                    "Invalid euler_angle value. Must be one of 'YP', 'RP'."
                )
        data = f"{hex(speed_1 + 0x100)[-2:].upper()}{hex(speed_2 + 0x100)[-2:].upper()}"
    else:  # YPR
        frame_header = "#tp"
        identifier_bit = "YPR"
        data = f"{hex(speed_1 + 0x100)[-2:].upper()}{hex(speed_2 + 0x100)[-2:].upper()}{hex(speed_3 + 0x100)[-2:].upper()}"
    return build_command(
        frame_header=frame_header,
        source_address=source,  # source address: UART or Network
        destination_address="G",  # destination address: Gimbal module
        control_bit="w",  # write command
        identifier_bit=identifier_bit,  # 3-character identifier for "Speed"
        data=data,  # payload formatted as "EulerAngle:Speed1:Speed2"
    )


if __name__ == "__main__":
    gs_cmd = build_gimbal_speed_command(
        source="P",  # Use "P" for Network. Use "U" for UART.
        euler_angle="Y",  # "Y" for Yaw/Heading, "P" for Pitch, "R" for Roll, "YP" for Yaw and Pitch, "RP" for Roll and Pitch and "YPR" for Yaw, Pitch and Roll
        speed_1=99,  # Between [-9.9,9.9] deg/s without the decimal point. For example, 45 means 4.5 deg/s, -30 means -3.0 deg/s
    )
    print(
        "\tSingle Speed control Gimbal Command =",
        gs_cmd,
    )

    gs_cmd = build_gimbal_speed_command(
        source="P",
        euler_angle="YP",  # "Y" for Yaw/Heading, "P" for Pitch, "R" for Roll, "YP" for Yaw and Pitch, "RP" for Roll and Pitch and "YPR" for Yaw, Pitch and Roll
        speed_1=99,  # Between [-9.9,9.9] deg/s without the decimal point. For example, 45 means 4.5 deg/s, -30 means -3.0 deg/s
        speed_2=-30,
    )
    print("\tDouble speed control Gimbal Command =", gs_cmd)

    gs_cmd = build_gimbal_speed_command(
        source="P",
        euler_angle="YPR",  # "Y" for Yaw, "P" for Pitch, "R" for Roll, "YP" for Yaw and Pitch, "RP" for Roll and Pitch and "YPR" for Yaw, Pitch and Roll
        speed_1=45,  # Between [-9.9,9.9] deg/s without the decimal point. For example, 45 means 4.5 deg/s, -30 means -3.0 deg/s
        speed_2=-30,
        speed_3=15,
    )
    print("\tThree-axis Speed control Gimbal Command =", gs_cmd)
