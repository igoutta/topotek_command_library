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
- Positive to roll clockwise, Negative to roll counter-clockwise.

Available identifiers:
- GSY: Yaw speed
- GSP: Pitch speed
- GSR: Roll speed
- GSM: Yaw & Pitch combined speed
- RPS: Roll & Pitch combined speed
- YPR: Yaw, Pitch & Roll combined speed

All speeds are signed 8-bit values (range -99 .. +99, unit 0.1°/s) represented as two hex digits.
Single-axis commands use frame header "#TP", multi-axis use "#tp". Destination is always 'G'.
"""

from topotek_cmd_parse import build_command, signed_to_hex


def build_gimbal_speed_command(
    source: str,
    euler_angle: str,
    speed_a: int,
    speed_b: int = 0,
    speed_c: int = 0,
) -> str:
    """
    Build a gimbal speed control command.

    Args:
        source: Source address ('P' for network, 'U' for UART).
        euler_angle: One of 'Y', 'P', 'R', 'YP', 'RP', 'YPR'.
        speed_a: Speed for first axis (range -99..99, unit 0.1 deg/s).
        speed_b: Speed for second axis (if needed).
        speed_c: Speed for third axis (if needed).

    Returns:
        Command string in ASCII format (for #TP) or hex (for others).

    Raises:
        ValueError on invalid parameters.
    """
    if euler_angle not in ["Y", "P", "R", "YP", "RP", "YPR"]:
        raise ValueError(
            "Invalid euler_angle value. Must be one of 'Y', 'P', 'R', 'YP', 'RP', 'YPR'."
        )
    if not (-99 <= speed_a <= 99):
        raise ValueError("speed_a must be between -99 and 99.")
    if not (-99 <= speed_b <= 99):
        raise ValueError("speed_b must be between -99 and 99.")
    if not (-99 <= speed_c <= 99):
        raise ValueError("speed_c must be between -99 and 99.")

    if euler_angle in ["Y", "P", "R"]:
        frame_header = "#TP"
        identifier_bit = f"GS{euler_angle}"
        data = signed_to_hex(speed_a, digits=2)  # 2 hex digits
    elif euler_angle in ["YP", "RP"]:
        frame_header = "#tp"
        if euler_angle == "YP":
            identifier_bit = "GSM"
        else:  # RP
            identifier_bit = "RPS"
        data = signed_to_hex(speed_a, 2) + signed_to_hex(speed_b, 2)
    else:  # YPR
        frame_header = "#tp"
        identifier_bit = "YPR"
        data = (
            signed_to_hex(speed_a, 2)
            + signed_to_hex(speed_b, 2)
            + signed_to_hex(speed_c, 2)
        )

    return build_command(
        frame_header=frame_header,
        source_address=source,
        destination_address="G",
        control_bit="w",
        identifier_bit=identifier_bit,
        data=data,
    )


if __name__ == "__main__":
    angles = {"Y": "Yaw", "P": "Pitch", "R": "Roll"}
    angles_values = [-70, -13, 0, 13, 70]
    print("Single Speed control Gimbal Command")
    for euler_angle in angles.keys():
        print(f"\t{angles[euler_angle]}:")
        for speed_a in angles_values:
            gs_cmd = build_gimbal_speed_command(
                source="P",
                euler_angle=euler_angle,
                speed_a=speed_a,
            )
            print(f"\t\t{speed_a} deg/s = {gs_cmd}")

    gs_cmd = build_gimbal_speed_command(
        source="P",
        euler_angle="YP",
        speed_a=99,
        speed_b=-30,
    )
    print("\tDouble speed control Gimbal Command =", gs_cmd)

    gs_cmd = build_gimbal_speed_command(
        source="P",
        euler_angle="YPR",
        speed_a=45,
        speed_b=-30,
        speed_c=15,
    )
    print("\tThree-axis Speed control Gimbal Command =", gs_cmd)
