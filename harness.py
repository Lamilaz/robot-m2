"""
Harness de test CoppeliaSim : lance un algorithme mBot2 et mesure sa performance.
- Controle la simu via l'API distante (start/stop, lecture de la pose du robot).
- L'algo pilote le robot via le canal serie mbot2 (COM5) -> identique au robot reel.

run_test(cid, algo_code, duration) -> dict de metriques.
"""
import importlib.util
import math
import sys
import threading
import time

import serial

import sim

# emulation mbot2 depuis miniBlock
_spec = importlib.util.spec_from_file_location("mb", r"C:\mbot-sim\miniBlock.py")
mb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mb)

PORT = "COM5"


def connect():
    sim.simxFinish(-1)
    cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
    if cid == -1:
        raise SystemExit("[X] Connexion API distante echouee (CoppeliaSim + port 19997 ?)")
    return cid


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def run_test(cid, algo_code, duration=8.0, settle=1.2):
    res, mbot = sim.simxGetObjectHandle(cid, "mBot", sim.simx_opmode_blocking)

    sim.simxStartSimulation(cid, sim.simx_opmode_blocking)
    time.sleep(settle)  # laisse le script Lua ouvrir COM6

    res, p0 = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_blocking)

    # lance l'algo via serie dans un thread
    ser = serial.Serial(PORT, 115200, timeout=1)
    stop = threading.Event()
    m = mb.MBot(ser, lambda *a: None, stop)
    m2 = mb._Mbot2Sim(m, lambda *a: None)
    mu = mb._MbuildSim(m, lambda *a: None)
    cp = mb._CyberPiSim(lambda *a: None)
    sys.modules["mbot2"] = m2
    sys.modules["mbuild"] = mu
    sys.modules["cyberpi"] = cp

    err = {}

    def runner():
        try:
            exec(compile(algo_code, "<algo>", "exec"),
                 {"mbot2": m2, "mbuild": mu, "cyberpi": cp, "time": time})
        except Exception as e:
            err["e"] = repr(e)

    th = threading.Thread(target=runner, daemon=True)
    th.start()

    # suivi de la trajectoire
    path = [p0]
    t0 = time.time()
    while time.time() - t0 < duration and th.is_alive():
        res, p = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_blocking)
        path.append(p)
        time.sleep(0.2)

    stop.set()
    time.sleep(0.2)
    res, pf = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_blocking)
    sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
    time.sleep(0.5)
    try:
        m.stop()
    except Exception:
        pass
    ser.close()
    for k in ("mbot2", "mbuild", "cyberpi"):
        sys.modules.pop(k, None)

    traj = sum(_dist(path[i], path[i - 1]) for i in range(1, len(path)))
    return {
        "depart": [round(v, 3) for v in p0],
        "arrivee": [round(v, 3) for v in pf],
        "distance_parcourue_m": round(traj, 3),
        "deplacement_m": round(_dist(p0, pf), 3),
        "temps_s": round(time.time() - t0, 2),
        "erreur_algo": err.get("e"),
    }


# ---- demo : un algo simple, mesure de la performance ----
DEMO_ALGO = """
import mbot2, time
mbot2.forward(80, 2)
mbot2.turn_right(60, 1)
mbot2.forward(80, 2)
mbot2.EM_stop("ALL")
"""

if __name__ == "__main__":
    cid = connect()
    print("Connecte. Lancement du test demo...")
    r = run_test(cid, DEMO_ALGO, duration=8.0)
    print("\n=== RESULTAT ===")
    for k, v in r.items():
        print(f"  {k}: {v}")
    sim.simxFinish(cid)
