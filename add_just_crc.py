from topotek_cmd_parse import calculate_crc

# data = "#tpPGCwGIM00002D00002D"
# data = "#tpPG6wGIR00002D"
# data = "#TPPD2wROT02"
# data = "#tpPG6wGIP23282D"
# data = "#TPPD2wTRC00"
data = "#TPPD2wIMG0A"
print(f"{data}{calculate_crc(data.encode('utf-8')):02X}")  # CRC for empty data
