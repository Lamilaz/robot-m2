"""
mBot simulation - faire avancer le robot (Python pur)
=====================================================
Pilote la simulation CoppeliaSim via le port serie virtuel com0com,
en envoyant le protocole Makeblock/Orion que le script Lua de la scene decode.

Cablage (paire com0com) :
    Ce script  --COM5-->[ com0com ]--COM6-->  CoppeliaSim (script Lua mBotScript)

Pre-requis :
  1. CoppeliaSim : scene ouverte (ex. "Line follower.ttt"),
     parametre du script mBotScript "Com port name" = COM6, "Robot power" = true,
     puis DEMARRER la simulation (Play).
  2. mBlock NE doit PAS etre connecte a COM5 en meme temps (un seul programme
     par bout du cable virtuel).
  3. Installer pyserial :  python -m pip install pyserial

Lancer :  python C:\\mbot-sim\\mbot_forward.py
"""

import time
import serial   # pip install pyserial

PORT = "COM5"        # bout du cable cote PC (CoppeliaSim ecoute sur COM6)
BAUD = 115200

# --- Protocole Makeblock/Orion ---------------------------------------------
HEADER = bytes([0xFF, 0x55])
ACTION_RUN = 0x02
DEV_JOYSTICK = 0x05   # commande "2 moteurs" : left + right d'un coup

def _i16(v):
    """int16 little-endian (signe)."""
    return int(v).to_bytes(2, "little", signed=True)

def joystick(ser, left, right):
    """Envoie une commande moteurs gauche/droite (-255..255)."""
    payload = bytes([0x00, ACTION_RUN, DEV_JOYSTICK]) + _i16(left) + _i16(right)
    frame = HEADER + bytes([len(payload)]) + payload
    ser.write(frame)
    ser.flush()

def forward(ser, speed=100):
    # mBot : moteur gauche cable a l'envers -> gauche = -speed, droite = +speed
    joystick(ser, -speed, speed)

def backward(ser, speed=100):
    joystick(ser, speed, -speed)

def turn_left(ser, speed=100):
    joystick(ser, speed, speed)

def turn_right(ser, speed=100):
    joystick(ser, -speed, -speed)

def stop(ser):
    joystick(ser, 0, 0)

# --- Programme principal ----------------------------------------------------
if __name__ == "__main__":
    print(f"Ouverture {PORT} @ {BAUD}...")
    with serial.Serial(PORT, BAUD, timeout=1) as ser:
        time.sleep(0.5)
        print("Avance pendant 3 s...")
        forward(ser, speed=100)
        time.sleep(3)
        print("Stop.")
        stop(ser)
        time.sleep(0.3)
    print("Termine.")
    # Astuce : si le robot recule ou tourne au lieu d'avancer tout droit,
    # inverse le signe dans forward() (le sens depend de l'orientation des
    # joints dans la scene).
