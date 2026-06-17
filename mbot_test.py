"""
TEST simulation mBot - sequence de mouvements (Python pur)
==========================================================
Pilote CoppeliaSim via com0com en envoyant le protocole Makeblock/Orion
que le script Lua de la scene decode.

    mbot_test.py --COM5-->[ com0com ]--COM6--> CoppeliaSim (mBotScript)

AVANT DE LANCER :
  1. CoppeliaSim : scene ouverte, mBotScript "Com port name"=COM6,
     "Robot power"=true, puis SIMULATION DEMARREE (Play / triangle bleu).
  2. mBlock DECONNECTE de COM5 (un seul programme par bout du cable).
  3. pyserial installe :  python -m pip install pyserial

LANCER :  python C:\\mbot-sim\\mbot_test.py
"""

import sys
import time

try:
    import serial  # pyserial
except ImportError:
    sys.exit("pyserial manquant -> lance:  python -m pip install pyserial")

PORT = "COM5"
BAUD = 115200

HEADER = bytes([0xFF, 0x55])
ACTION_RUN = 0x02
DEV_JOYSTICK = 0x05


def _i16(v):
    return int(v).to_bytes(2, "little", signed=True)


def joystick(ser, left, right):
    """Commande moteurs gauche/droite (-255..255)."""
    payload = bytes([0x00, ACTION_RUN, DEV_JOYSTICK]) + _i16(left) + _i16(right)
    ser.write(HEADER + bytes([len(payload)]) + payload)
    ser.flush()


def main():
    print(f"-> Ouverture {PORT} @ {BAUD} ...")
    try:
        ser = serial.Serial(PORT, BAUD, timeout=1)
    except serial.SerialException as e:
        if "Access is denied" in str(e) or "PermissionError" in str(e):
            sys.exit(f"\n[X] {PORT} est OCCUPE.\n"
                     f"    -> Deconnecte mBlock de {PORT} puis relance.\n")
        sys.exit(f"\n[X] Impossible d'ouvrir {PORT} : {e}\n"
                 f"    -> Verifie que la paire com0com COM5/COM6 existe.\n")

    with ser:
        time.sleep(0.5)
        seq = [
            ("AVANCE",        -100,  100, 2.5),
            ("STOP",             0,    0, 0.8),
            ("TOURNE A DROITE", -80,  -80, 1.5),
            ("STOP",             0,    0, 0.8),
            ("RECULE",         100, -100, 2.0),
            ("STOP",             0,    0, 0.5),
        ]
        for label, l, r, dur in seq:
            print(f"   {label}  (L={l}, R={r})  pendant {dur}s")
            joystick(ser, l, r)
            time.sleep(dur)
        joystick(ser, 0, 0)  # securite
    print("\n[OK] Sequence terminee. Le robot a-t-il bouge dans CoppeliaSim ?")
    print("     Si il tourne au lieu d'avancer -> inverse les signes dans la sequence.")


if __name__ == "__main__":
    main()
