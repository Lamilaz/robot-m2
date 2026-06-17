"""
Suivi de ligne v1 dans CoppeliaSim.
- Emulation quad_rgb_sensor : lit l'intensite analogique des 2 vision sensors (API distante).
- Moteurs : mbot2 emule (serie COM5).
- Algo v1 : correction proportionnelle sur l'offset de ligne.
- Mesure : distance parcourue, adherence a la ligne, position finale.

Calibration : intensite 0.0 = ligne noire, ~0.8 = fond blanc.
"""
import importlib.util
import math
import threading
import time

import serial
import sim

SCENE = r"C:\mBot-simulation\V-REP scenes\Line follower.ttt"
_spec = importlib.util.spec_from_file_location("mb", r"C:\mbot-sim\miniBlock.py")
mb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mb)


class QuadRGBSim:
    """Emule mbuild.quad_rgb_sensor a partir des 2 capteurs de la simu."""
    def __init__(self, cid, lf_l, lf_r):
        self.cid, self.l, self.r = cid, lf_l, lf_r
        sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_streaming)
        sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_streaming)
        time.sleep(0.3)

    def intensities(self):
        _, _, al = sim.simxReadVisionSensor(self.cid, self.l, sim.simx_opmode_buffer)
        _, _, ar = sim.simxReadVisionSensor(self.cid, self.r, sim.simx_opmode_buffer)
        il = al[0][10] if (al and al[0]) else 1.0
        ir = ar[0][10] if (ar and ar[0]) else 1.0
        return il, ir

    def get_gray(self, i):                 # 0-100 comme le vrai capteur
        il, ir = self.intensities()
        return (il if i <= 2 else ir) * 100

    def get_offset_track(self):            # >0 ligne a droite, <0 a gauche
        il, ir = self.intensities()
        return (1 - ir) - (1 - il)

    def is_line(self, i):
        il, ir = self.intensities()
        return (il if i <= 2 else ir) < 0.3


# ---------- ALGO v1 (correction proportionnelle) ----------
BASE = 30      # vitesse de croisiere (RPM)
KP = 55        # gain proportionnel


def control(quad, m2):
    off = quad.get_offset_track()
    c = KP * off
    m2.drive_speed(BASE + c, BASE - c)
    return off


def run(duration=25.0):
    sim.simxFinish(-1)
    cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
    sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
    time.sleep(0.5)
    sim.simxLoadScene(cid, SCENE, 0, sim.simx_opmode_blocking)
    time.sleep(1.0)
    _, lf_l = sim.simxGetObjectHandle(cid, 'Line_follower_left', sim.simx_opmode_blocking)
    _, lf_r = sim.simxGetObjectHandle(cid, 'Line_follower_right', sim.simx_opmode_blocking)
    _, mbot = sim.simxGetObjectHandle(cid, 'mBot', sim.simx_opmode_blocking)
    sim.simxStartSimulation(cid, sim.simx_opmode_blocking)
    time.sleep(1.5)
    sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_streaming)
    time.sleep(0.3)

    ser = serial.Serial("COM5", 115200, timeout=1)
    m = mb.MBot(ser, lambda *a: None, threading.Event())
    m2 = mb._Mbot2Sim(m, lambda *a: None)
    quad = QuadRGBSim(cid, lf_l, lf_r)

    path, on_line = [], 0
    t0 = time.time()
    n = 0
    while time.time() - t0 < duration:
        off = control(quad, m2)
        il, ir = quad.intensities()
        if min(il, ir) < 0.3:
            on_line += 1
        n += 1
        _, pos = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_buffer)
        path.append((pos[0], pos[1]))
        time.sleep(0.03)

    m2.EM_stop()
    time.sleep(0.2)
    ser.close()
    sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
    sim.simxFinish(cid)

    dist = sum(math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
               for i in range(1, len(path)))
    return {
        "distance_m": round(dist, 2),
        "adherence_ligne_%": round(100 * on_line / max(n, 1), 1),
        "position_finale": [round(path[-1][0], 2), round(path[-1][1], 2)] if path else None,
        "iterations": n,
        "BASE": BASE, "KP": KP,
    }


if __name__ == "__main__":
    print(f"Suivi de ligne v1  (BASE={BASE}, KP={KP})...")
    print("RESULTAT:", run())
