from topotek_protocol import calculate_crc

data = "#TPDP2rTRA11"
print(f"{data}{calculate_crc(data.encode('utf-8')):02X}")  # CRC for empty data
