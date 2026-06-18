"""
Harness de suivi de ligne (simu CoppeliaSim, backend direct joints) — SYNCHRONE.
=============================================================================
Mode SYNCHRONE : la simu avance d'un pas exact par simxSynchronousTrigger, donc
chaque run est 100% REPRODUCTIBLE (aucune dependance a la latence API / au mur).
C'est aussi plus rapide que le temps-reel.

- Env : reset propre (stop->start ramene le robot sur la ligne) + verification.
- run() : execute un controleur pendant un budget de TEMPS SIMULE.

Scoring (plus = mieux) : distance SUR la ligne, ratio sur ligne, bonus boucle
completee, detection de perte (2 capteurs blancs trop longtemps).
"""
import math
import time

import sim
from coppelia import Coppelia

LOST_INTENS = 0.6     # au-dessus = blanc (hors ligne)
ON_INTENS = 0.45      # en-dessous = sur la ligne
LOST_TIME = 1.5       # s (simulees) les 2 capteurs blancs => perdu
STEPS_PER_CTRL = 5    # pas de simu par iteration de controle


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
        r, self.dt = sim.simxGetFloatingParameter(
            self.cid, sim.sim_floatparam_simulation_time_step, sim.simx_opmode_blocking)
        if self.dt <= 0:
            self.dt = 0.05
        self.ctrl_dt = self.dt * STEPS_PER_CTRL

    # --- pas synchrone ---
    def step(self, n=STEPS_PER_CTRL):
        for _ in range(n):
            sim.simxSynchronousTrigger(self.cid)
        sim.simxGetPingTime(self.cid)   # bloque jusqu'a la fin des pas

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

    def reset(self, settle_steps=40, tries=4):
        """Reset FIABLE et SYNCHRONE : robot remis sur la ligne, buffers purges."""
        for _ in range(tries):
            self.set_wheels(0, 0)
            self.cop.stop()
            time.sleep(0.6)
            sim.simxSynchronous(self.cid, True)
            sim.simxStartSimulation(self.cid, sim.simx_opmode_blocking)
            self._start_streams()
            # settle : avance des pas, roues a l'arret, pour stabiliser + purger
            for _ in range(settle_steps):
                self.step(1)
            self.set_wheels(0, 0)
            self.step(5)
            L, R = self.sensors()
            if min(L, R) < ON_INTENS and self.pos()[1] < 0.25:
                return True
        return False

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
        try:
            self.cop.stop()
        except Exception:
            pass
        self.cop.close()


def run(env, controller, budget=40.0, verbose=False, trace=None):
    """controller(L, R, st) -> (vl, vr) rad/s. Budget en SECONDES SIMULEES."""
    ok = env.reset()
    if not ok:
        env.set_wheels(0, 0)
        return {"score": 0.0, "dist_sur_ligne_m": 0.0, "dist_totale_m": 0.0,
                "ratio_sur_ligne": 0.0, "boucle_completee": False, "perdu": False,
                "duree_s": 0.0, "steer_rms": 0.0, "reset_echoue": True}
    st = {}
    p_prev = env.pos()
    p0 = list(p_prev)
    path = on_path = 0.0
    on_samples = n = 0
    lost_acc = 0.0
    lost = looped = False
    steer_hist = []
    sim_t = 0.0
    cdt = env.ctrl_dt
    while sim_t < budget:
        L, R = env.sensors()
        vl, vr = controller(L, R, st)
        env.set_wheels(vl, vr)
        steer_hist.append(vr - vl)
        env.step(STEPS_PER_CTRL)
        sim_t += cdt
        p = env.pos()
        d = math.hypot(p[0] - p_prev[0], p[1] - p_prev[1])
        if min(L, R) < ON_INTENS:
            on_path += d
            on_samples += 1
        path += d
        n += 1
        if trace is not None:
            trace.append((p[0], p[1], L, R))
        if min(L, R) > LOST_INTENS:
            lost_acc += cdt
            if lost_acc > LOST_TIME:
                lost = True
                break
        else:
            lost_acc = 0.0
        if sim_t > 6.0 and path > 1.5 and math.hypot(p[0] - p0[0], p[1] - p0[1]) < 0.18:
            looped = True
            break
        p_prev = p
    env.set_wheels(0, 0)
    on_ratio = on_samples / n if n else 0.0
    smooth = (sum(s * s for s in steer_hist) / len(steer_hist)) ** 0.5 if steer_hist else 0.0
    score = on_path * (1.0 + 0.5 * on_ratio) + (3.0 if looped else 0.0)
    return {
        "score": round(score, 3),
        "dist_sur_ligne_m": round(on_path, 3),
        "dist_totale_m": round(path, 3),
        "ratio_sur_ligne": round(on_ratio, 3),
        "boucle_completee": looped,
        "perdu": lost,
        "duree_s": round(sim_t, 2),
        "steer_rms": round(smooth, 2),
    }


def make_controller(kind="P", kp=4.0, kd=1.5, base=4.0, sign=1.0, turbo=0.0):
    """err = (R - L). base = croisiere (rad/s).
    turbo : bonus de vitesse sur les portions "droites".
    kind="adaptive" : detecte la ligne droite (2 capteurs noir profond) et
    accelere (base+turbo), ralentit a base en virage. Boost lisse (anti-flicker)."""
    def ctl(L, R, st):
        err = sign * (R - L)
        d = err - st.get("e", 0.0)
        st["e"] = err
        if kind == "bangbang":
            c = kp * (1 if err > 0 else (-1 if err < 0 else 0))
        else:  # P, PD, adaptive partagent le terme PD
            c = kp * err + (kd * d if kind in ("PD", "adaptive") else 0.0)
        if kind == "adaptive":
            straight = 1.0 if (L < 0.12 and R < 0.12 and abs(d) < 0.05) else 0.0
            sm = st.get("sm", 0.0) * 0.6 + straight * 0.4  # lissage anti-flicker
            st["sm"] = sm
            b = base + turbo * sm
        else:
            b = base + turbo * max(0.0, 1.0 - abs(err) * 3)
        return b - c, b + c
    return ctl


if __name__ == "__main__":
    env = Env()
    print(f"dt simu = {env.dt:.4f}s, ctrl_dt = {env.ctrl_dt:.3f}s", flush=True)
    for sign in (1.0, -1.0):
        r = run(env, make_controller("P", kp=4.0, base=3.5, sign=sign), budget=15.0)
        print(f"sign={sign:+.0f} -> {r}", flush=True)
    env.close()
