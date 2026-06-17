"""Test round-trip minimal robot reel : LED + print constante, lecture robuste."""
import time
import protocol

def send_and_drain(ser, code, drain=2.5):
    ser.reset_input_buffer()
    ser.write(protocol.HEARTBEAT)
    time.sleep(0.05)
    ser.write(protocol.exec_frame(code))
    ser.flush()
    buf = bytearray()
    t0 = time.time()
    while time.time() - t0 < drain:
        n = ser.in_waiting
        if n:
            buf += ser.read(n)
        time.sleep(0.05)
    return bytes(buf)

CODE = "import cyberpi\ncyberpi.led.on(0,255,0)\nprint('HELLO_FROM_ROBOT_42')"

if __name__ == "__main__":
    ser = protocol.open_port()
    try:
        raw = send_and_drain(ser, CODE)
        txt = protocol.strip_frames(raw).decode("latin1", "replace")
        print("--- brut (hex, 120 1ers) ---")
        print(raw[:120].hex(" "))
        print("--- texte decode ---")
        print(repr(txt))
    finally:
        ser.close()
