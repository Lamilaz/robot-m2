"""
Valide la TRANSPILATION : lance du code mBot2 NATIF (via l'emulation de
miniBlock) directement contre la simulation CoppeliaSim sur COM5.

Pre-requis : CoppeliaSim en Play (scene chargee, mBotScript Com port name=COM6,
Robot power=true) ET COM5 libre (miniBlock non connecte).
"""
import importlib.util
import sys
import threading
import time

import serial

# Charge l'emulation depuis miniBlock (sans lancer la GUI)
spec = importlib.util.spec_from_file_location("mb", r"C:\mbot-sim\miniBlock.py")
mb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mb)

PORT = "COM5"

def log(*a):
    print("   ", *a)

try:
    ser = serial.Serial(PORT, 115200, timeout=1)
except Exception as e:
    sys.exit(f"[X] {PORT} : {e}\n    -> CoppeliaSim en Play ? miniBlock deconnecte de COM5 ?")

stop = threading.Event()
m = mb.MBot(ser, log, stop)
m2 = mb._Mbot2Sim(m, log)
mu = mb._MbuildSim(m, log)
sys.modules["mbot2"] = m2
sys.modules["mbuild"] = mu
time.sleep(0.5)

# ---- PROGRAMME mBot2 NATIF (identique a ce qu'on uploaderait sur le robot) ----
PROG = """
import mbot2, mbuild, time
print(">> distance avant:", mbuild.ultrasonic2.get(1), "cm")
mbot2.forward(60, 2)        # avance 2 s
mbot2.turn_right(60, 1)     # tourne 1 s
mbot2.backward(60, 1)       # recule 1 s
mbot2.EM_stop("ALL")
print(">> distance apres:", mbuild.ultrasonic2.get(1), "cm")
"""

print("=== Execution du code mBot2 NATIF contre la simu (COM5) ===")
try:
    exec(compile(PROG, "<valid>", "exec"),
         {"mbot2": m2, "mbuild": mu, "time": time, "print": print})
    print("=== OK : le code mbot2 natif a bien pilote la simulation ===")
except Exception as e:
    import traceback
    print("[ERREUR]", traceback.format_exc())
finally:
    try:
        m.stop()
    except Exception:
        pass
    ser.close()
