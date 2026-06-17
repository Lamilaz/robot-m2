"""
Harness de suivi de ligne (simu CoppeliaSim, backend direct joints).
====================================================================
- Env : reset propre (stop->start ramene le robot a la pose de depart
  sur la ligne), lecture des 2 capteurs, commande des roues.
- run() : execute un controleur (fonction de l'erreur capteur) pendant
  un budget de temps, mesure la performance.

Scoring (plus = mieux) :
  distance parcourue SUR la ligne, ratio de temps sur ligne, bonus si
  la boucle est completee (retour pres du depart apres un grand tour),
  penalite si perdu (les 2 capteurs blancs trop longtemps).
"""
import math
import time

import sim
from coppelia import Coppelia

LOST_INTENS = 0.6     # au-dessus = blanc (hors ligne)
ON_INTENS = 0.45      # en-dessous = sur la ligne
LOST_TIME = 1.5       # s les 2 capteurs blancs en continu => perdu


class Env:
    def __init__(self):
        self.cop = Coppelia().connect()
        c = self.cop
        self.mbot = c.handle("mBot")
        self.jl = c.handle("Wheel_Left_Joint")
        self.jr = c.handle("Wheel_Right_Joint")
        self.SL = c.handle("Line_follower_left")
        self.SR = c.handle("Line_follower_right")
        self.cid = c.cid

    def _vis(self, h):
        res = sim.simxReadVisionSensor(self.cid, h, sim.simx_opmode_buffer)
        if res[0] != 0:
            res = sim.simxReadVisionSensor(self.cid, h, sim.simx_opmode_blocking)
        aux = res[2] if len(res) > 2 else None
        if aux and aux[0] and len(aux[0]) > 10:
            return aux[0][10]
        return 1.0

    def _start_streams(self):
        sim.simxReadVisionSensor(self.cid, self.SL, sim.simx_opmode_streaming)
        sim.simxReadVisionSensor(self.cid, self.SR, sim.simx_opmode_streaming)
        sim.simxGetObjectPosition(self.cid, self.mbot, -1, sim.simx_opmode_streaming)
        time.sleep(0.05)

    def reset(self, settle=1.0):
        self.cop.stop()
        time.sleep(0.5)
        self.cop.start(settle=settle)
        self._start_streams()

    def sensors(self):
        return self._vis(self.SL), self._vis(self.SR)

    def set_wheels(self, vl, vr):
        sim.simxSetJointTargetVelocity(self.cid, self.jl, float(vl), sim.simx_opmode_oneshot)
        sim.simxSetJointTargetVelocity(self.cid, self.jr, float(vr), sim.simx_opmode_oneshot)

    def pos(self):
        r, p = sim.simxGetObjectPosition(self.cid, self.mbot, -1, sim.simx_opmode_buffer)
        if r != 0:
            r, p = sim.simxGetObjectPosition(self.cid, self.mbot, -1, sim.simx_opmode_blocking)
        return p

    def close(self):
        self.cop.close()


def run(env, controller, budget=45.0, dt=0.05, verbose=False, trace=None):
    """controller(L, R, st) -> (vl, vr) en rad/s. st: dict d'etat persistant."""
    env.reset()
    st = {}
    p_prev = env.pos()
    p0 = list(p_prev)
    path = 0.0
    on_path = 0.0
    on_samples = 0
    n = 0
    lost_acc = 0.0
    lost = False
    looped = False
    steer_hist = []
    t0 = time.time()
    while time.time() - t0 < budget:
        L, R = env.sensors()
        vl, vr = controller(L, R, st)
        env.set_wheels(vl, vr)
        steer_hist.append(vr - vl)
        time.sleep(dt)
        p = env.pos()
        d = math.hypot(p[0] - p_prev[0], p[1] - p_prev[1])
        on_line = min(L, R) < ON_INTENS
        if on_line:
            on_path += d
            on_samples += 1
        path += d
        n += 1
        if trace is not None:
            trace.append((p[0], p[1], L, R))
        # perdu ?
        if min(L, R) > LOST_INTENS:
            lost_acc += dt
            if lost_acc > LOST_TIME:
                lost = True
                break
        else:
            lost_acc = 0.0
        # boucle completee ?
        el = time.time() - t0
        if el > 6.0 and path > 1.5 and math.hypot(p[0] - p0[0], p[1] - p0[1]) < 0.18:
            looped = True
            break
        p_prev = p
    env.set_wheels(0, 0)
    dur = time.time() - t0
    on_ratio = on_samples / n if n else 0.0
    smooth = (sum((s) ** 2 for s in steer_hist) / len(steer_hist)) ** 0.5 if steer_hist else 0.0
    score = on_path * (1.0 + 0.5 * on_ratio) + (3.0 if looped else 0.0)
    return {
        "score": round(score, 3),
        "dist_sur_ligne_m": round(on_path, 3),
        "dist_totale_m": round(path, 3),
        "ratio_sur_ligne": round(on_ratio, 3),
        "boucle_completee": looped,
        "perdu": lost,
        "duree_s": round(dur, 1),
        "steer_rms": round(smooth, 2),
    }


# ---- controleurs parametrables -------------------------------------------
def make_controller(kind="P", kp=4.0, kd=1.5, base=4.0, sign=1.0, turbo=0.0):
    """err = (R - L) ; signe a determiner empiriquement.
       base = vitesse de croisiere (rad/s). turbo: bonus de vitesse si err~0."""
    def ctl(L, R, st):
        err = sign * (R - L)
        d = err - st.get("e", 0.0)
        st["e"] = err
        if kind == "bangbang":
            c = kp * (1 if err > 0 else (-1 if err < 0 else 0))
        elif kind == "PD":
            c = kp * err + kd * d
        else:  # P
            c = kp * err
        b = base + turbo * max(0.0, 1.0 - abs(err) * 3)
        return b - c, b + c
    return ctl


if __name__ == "__main__":
    env = Env()
    # test rapide : determiner le bon signe avec un P simple
    for sign in (1.0, -1.0):
        ctl = make_controller("P", kp=4.0, base=3.5, sign=sign)
        r = run(env, ctl, budget=15.0)
        print(f"sign={sign:+.0f} -> {r}", flush=True)
    env.close()
