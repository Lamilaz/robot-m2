"""Etape A : calibration capteur suivi de ligne sur le robot REEL (sans moteurs).
Lit get_offset_track + les 4 canaux gris, plusieurs fois, pour confirmer que le
capteur voit la ligne, le signe de l'offset et sa plage."""
import time
import protocol

def drain(ser, code, t=2.5):
    ser.reset_input_buffer()
    ser.write(protocol.HEARTBEAT); time.sleep(0.05)
    ser.write(protocol.exec_frame(code)); ser.flush()
    buf = bytearray(); t0 = time.time()
    while time.time() - t0 < t:
        if ser.in_waiting:
            buf += ser.read(ser.in_waiting)
        time.sleep(0.05)
    return protocol.strip_frames(bytes(buf)).decode("latin1", "replace").strip()

# lit l'offset + les 4 gris, 6 fois, en boucle sur le robot (1 seul exec)
CODE = ("import mbuild as m,time\n"
        "q=m.quad_rgb_sensor\n"
        "for i in range(6):\n"
        " print('off=',q.get_offset_track(1),'g=',[q.get_gray(c) for c in(1,2,3,4)])\n"
        " time.sleep(.2)\n")

if __name__ == "__main__":
    ser = protocol.open_port()
    try:
        print("--- capteur quad-RGB sur la ligne (6 lectures) ---", flush=True)
        out = drain(ser, CODE, t=4.0)
        safe = out.encode("ascii", "replace").decode("ascii")
        print(safe, flush=True)
        with open("calib_out.txt", "w") as f:
            f.write(out)
    finally:
        ser.close()
