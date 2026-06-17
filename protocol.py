"""
Protocole d'upload mBot2/CyberPi (decode depuis la capture USBPcap).

Trame :  F3 | A | B | DATA | CHK | F4
   B   = (len(DATA) - 1) & 0xFF
   A   = (B - 0x0D) & 0xFF
   CHK = sum(DATA) & 0xFF
DATA exec Python :  00 28 04 00 00 | <len:2 LE> | <code utf-8>
"""
import base64
import struct
import time

import serial

PORT = "COM3"
BAUD = 115200


def frame(data: bytes) -> bytes:
    b = (len(data) - 1) & 0xFF
    a = (b - 0x0D) & 0xFF
    chk = sum(data) & 0xFF
    return bytes([0xF3, a, b]) + bytes(data) + bytes([chk, 0xF4])


def exec_frame(code: str) -> bytes:
    c = code.encode("utf-8")
    data = bytes([0x00, 0x28, 0x04, 0x00, 0x00]) + struct.pack("<H", len(c)) + c
    return frame(data)


HEARTBEAT = frame(bytes([0x00, 0x0D, 0x00, 0x00]))


def open_port():
    return serial.Serial(PORT, BAUD, timeout=1)


def send_exec(ser, code, wait=1.0):
    """Envoie une commande exec et renvoie ce que le robot repond (brut)."""
    ser.reset_input_buffer()
    ser.write(HEARTBEAT)
    time.sleep(0.05)
    ser.write(exec_frame(code))
    ser.flush()
    time.sleep(wait)
    return ser.read(ser.in_waiting or 1)


def strip_frames(resp: bytes) -> bytes:
    """Retire les trames F3..F4, laisse le texte brut (sortie print du robot)."""
    out, i = bytearray(), 0
    while i < len(resp):
        if resp[i] == 0xF3:
            j = resp.find(b"\xf4", i + 1)
            if j < 0:
                break
            i = j + 1
        else:
            out.append(resp[i]); i += 1
    return bytes(out)


def run_program(ser, code: str, log=print, chunk: int = 180):
    """Execute un programme Python de taille ARBITRAIRE sur le robot.

    Le code est transmis en base64 par morceaux (_c += '...'), puis exec.
    Marche pour des programmes > 240 octets (contournement de la limite de trame).
    """
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    log(f"Envoi du programme ({len(code)} o de code, {len(b64)} o base64)...")
    send_exec(ser, "_c=''", wait=0.4)
    for i in range(0, len(b64), chunk):
        send_exec(ser, "_c+='" + b64[i:i + chunk] + "'", wait=0.25)
    log("Decodage + execution sur le robot...")
    ser.reset_input_buffer()
    ser.write(HEARTBEAT)
    time.sleep(0.03)
    ser.write(exec_frame("import ubinascii\nexec(ubinascii.a2b_base64(_c))"))
    ser.flush()
    time.sleep(0.6)
    out = strip_frames(ser.read(ser.in_waiting or 1)).decode("latin1", "replace").strip()
    if out:
        log("Sortie robot: " + out)
    log("Programme lance sur le robot.")


# auto-test des trames de reference (doit reproduire la capture)
if __name__ == "__main__":
    # reproduit la trame exec "try:\n    import config\nexcept:\n    pass"
    ref = bytes.fromhex(
        "f3 20 2d 00 28 04 00 00 27 00 74 72 79 3a 0a 20 20 20 20 69 6d 70 6f 72 74 20 "
        "63 6f 6e 66 69 67 0a 65 78 63 65 70 74 3a 0a 20 20 20 20 70 61 73 73 b5 f4".replace(" ", ""))
    code = "try:\n    import config\nexcept:\n    pass"
    mine = exec_frame(code)
    print("reference :", ref.hex(" "))
    print("reconstruit:", mine.hex(" "))
    print("IDENTIQUE  :", mine == ref)
