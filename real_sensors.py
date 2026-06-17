"""Lecture capteurs robot reel (exec direct + drain). Photoresistance + ultrason."""
import time
import protocol

def send_and_drain(ser, code, drain=2.5):
    ser.reset_input_buffer()
    ser.write(protocol.HEARTBEAT); time.sleep(0.05)
    ser.write(protocol.exec_frame(code)); ser.flush()
    buf = bytearray(); t0 = time.time()
    while time.time() - t0 < drain:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        time.sleep(0.05)
    return protocol.strip_frames(bytes(buf)).decode("latin1", "replace").strip()

# une mesure a la fois, code court (exec direct, pas de base64)
TESTS = [
    ("photoresistance", "import cyberpi\nprint('BRI=%s'%cyberpi.get_bri())"),
    ("ultrason",        "import mbuild\nprint('US=%s'%mbuild.ultrasonic2.get(1))"),
    ("gris_quad",       "import mbuild\nprint('G1=%s'%mbuild.quad_rgb_sensor.get_gray(1))"),
]

if __name__ == "__main__":
    ser = protocol.open_port()
    try:
        for name, code in TESTS:
            out = send_and_drain(ser, code)
            print(f"[{name}] -> {out!r}")
            time.sleep(0.3)
    finally:
        ser.close()
