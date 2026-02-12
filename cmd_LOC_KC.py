import socket
import struct

class TopotekGimbalTracker:
    def __init__(self, gimbal_ip, gimbal_port=9003, client_port=9004):
        self.addr = (gimbal_ip, gimbal_port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Según el manual, el puerto del lado del cliente debe ser 9004 [3]
        try:
            self.sock.bind(('', client_port))
        except Exception as e:
            print(f"Nota: No se pudo enlazar al puerto {client_port}: {e}")

    def _calculate_crc(self, payload: bytes) -> str:
        """Calcula el checksum sumando los bytes y convirtiéndolos a ASCII Hex [4]."""
        crc_sum = sum(payload)
        # El resultado se convierte a dos caracteres ASCII (High byte first) [4, 5]
        return f"{crc_sum & 0xFF:02X}"

    def send_tp_command(self, src, dst, ctrl, flag, data_bytes):
        """Construye y envía una trama #tp (longitud variable) [2]."""
        # La longitud del dato se expresa como un carácter Hex (0-F) [2, 6]
        data_len_char = f"{len(data_bytes):X}"
        
        # Estructura: #tp + Origen + Destino + Longitud + Control + Identificador [2, 7]
        header = f"#tp{src}{dst}{data_len_char}{ctrl}{flag}".encode('ascii')
        frame_without_crc = header + data_bytes
        
        # Añadir el CRC calculado al final [4]
        crc = self._calculate_crc(frame_without_crc)
        full_frame = frame_without_crc + crc.encode('ascii')
        
        self.sock.sendto(full_frame, self.addr)
        return full_frame

    def enable_tracking(self):
        """Habilita la función de tracking (TRC 02) [8]."""
        print("Habilitando función de seguimiento (TRC)...")
        # Control: w, Flag: TRC, Data: 02 [8, 9]
        # Origen: P (Network), Destino: D (System) [6, 10]
        return self.send_tp_command('P', 'D', 'w', 'TRC', b'02')

    def stop_tracking(self):
        """Detiene el seguimiento actual (TRC 01) [11]."""
        print("Deteniendo seguimiento...")
        return self.send_tp_command('P', 'D', 'w', 'TRC', b'01')

    def track_at_coordinates(self, px, py, pw, ph, img_w=1280, img_h=720):
        """
        Envía el comando LOC con coordenadas escaladas [1, 9].
        px, py: Centro del objetivo en píxeles.
        pw, ph: Dimensiones del cuadro de selección (16 a 256).
        """
        # 1. Conversión de coordenadas: El centro de la imagen es (0,0) [1, 9]
        # El sistema se escala a un ancho/alto de 2000 unidades [-1000, 1000] [1]
        x = int(round(2000 * px / img_w - 1000))
        y = int(round(2000 * py / img_h - 1000))
        
        # 2. Escalado de dimensiones del cuadro [12]
        w = int(round((2000 / img_w) * pw))
        h = int(round((2000 / img_h) * ph))
        
        # 3. Descriptor s1s2: Bit 3 habilitado (valor 8) activa el "Fuzzy click" [13]
        # Fuzzy click: el sistema busca objetivos detectados cerca de la coordenada [12].
        s_descriptor = 8 
        
       
        data = struct.pack(">hhhhh", x, y, w, h, s_descriptor)
        
        print(f"Enviando LOC: pixels({px},{py}) -> gimbal({x},{y})")
        return self.send_tp_command('P', 'D', 'w', 'LOC', data)

# --- PRUEBA DE EJECUCIÓN ---
if __name__ == "__main__":
    # Sustituir con la IP real de tu dispositivo
    GIMBAL_IP = "192.168.144.108" 
    tracker = TopotekGimbalTracker(GIMBAL_IP)

    tracker.enable_tracking()
    
    import time
    time.sleep(1) # Breve pausa para estabilización

   
    tracker.track_at_coordinates(px=640, py=360, pw=100, ph=100, img_w=1280, img_h=720)
    
