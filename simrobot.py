"""
Backend simulation DIRECT (API remote -> joints), sans pont serie.
=================================================================
On ecrit du code `mbot2` natif ; ce backend l'emule en pilotant
DIRECTEMENT les joints des roues du mBot dans CoppeliaSim via l'API
distante. Beaucoup plus robuste que le pont serie com0com->Lua :
- pas de com0com, pas de dependance au script Lua / parametre "Robot power"
- fonctionne en mode HEADLESS (ideal pour le batch de tests)

Usage :
    from coppelia import Coppelia
    from simrobot import SimMBot2, install_modules
    cop = Coppelia().connect(); cop.start()
    bot = SimMBot2(cop)
    install_modules(bot)         # enregistre import mbot2 / mbuild / cyberpi
    exec(code_mbot2)             # le code natif tourne tel quel
"""
import sys
import time

import sim


class SimMBot2:
    """Emule l'API mbot2 en commandant les joints roues (rad/s) via l'API distante."""

    K = 0.1   # vitesse mbot2 (~RPM) -> rad/s du joint  (50 -> 5 rad/s)

    def __init__(self, cop, log=print,
                 left="Wheel_Left_Joint", right="Wheel_Right_Joint", body="mBot"):
        self.cop = cop
        self.log = log
        self.jl = cop.handle(left)
        self.jr = cop.handle(right)
        self.body = cop.handle(body)

    # --- bas niveau ---
    def _set(self, vl, vr):
        sim.simxSetJointTargetVelocity(self.cop.cid, self.jl, float(vl), sim.simx_opmode_oneshot)
        sim.simxSetJointTargetVelocity(self.cop.cid, self.jr, float(vr), sim.simx_opmode_oneshot)

    def drive_speed(self, left, right):
        self._set(self.K * left, self.K * right)

    def drive_power(self, left, right):
        self.drive_speed(left, right)

    def _move(self, l, r, t):
        self.drive_speed(l, r)
        if t is not None:
            time.sleep(t)
            self.EM_stop()

    # --- API mbot2 ---
    def forward(self, speed, t=None):
        self.log(f"sim.forward({speed},{t})"); self._move(speed, speed, t)

    def backward(self, speed, t=None):
        self.log(f"sim.backward({speed},{t})"); self._move(-speed, -speed, t)

    def turn_left(self, speed, t=None):
        self.log(f"sim.turn_left({speed},{t})"); self._move(-speed, speed, t)

    def turn_right(self, speed, t=None):
        self.log(f"sim.turn_right({speed},{t})"); self._move(speed, -speed, t)

    def turn(self, angle):
        # rotation sur place approximative
        self.log(f"sim.turn({angle})")
        s = 40
        self._move(s, -s, abs(angle) / 90.0 * 0.9) if angle >= 0 else \
            self._move(-s, s, abs(angle) / 90.0 * 0.9)

    def straight(self, distance):
        self.log(f"sim.straight({distance})")
        s = 50 if distance >= 0 else -50
        self._move(s, s, abs(distance) / 25.0)

    def EM_stop(self, which="ALL"):
        self._set(0, 0)

    def stop(self):
        self._set(0, 0)

    # --- pose (pour les mesures du harness) ---
    def position(self):
        return self.cop.position(self.body)

    def __getattr__(self, name):
        def _f(*a, **k):
            # toute fonction mbot2 non simulee -> no-op tracee
            self.log(f"[mbot2.{name} non simule]")
        return _f


class _QuadRGB:
    """Emule mbuild.quad_rgb_sensor via les 2 vision sensors de la scene."""
    def __init__(self, cop, log=print):
        self.cop = cop
        self.log = log
        self.hl = cop.handle("Line_follower_left")
        self.hr = cop.handle("Line_follower_right")

    def _gray(self, h):
        v = self.cop.vision_intensity(h)        # 0=noir .. 1=blanc
        return 0 if v is None else int(round(v * 100))

    def get_gray(self, index=1, *a, **k):
        return self._gray(self.hl if index <= 1 else self.hr)

    def get_offset_track(self, *a, **k):
        # >0 a droite, <0 a gauche (ligne noire = faible intensite)
        l = self.cop.vision_intensity(self.hl) or 0
        r = self.cop.vision_intensity(self.hr) or 0
        return (1 - r) - (1 - l)

    def is_line(self, index=1, *a, **k):
        return self.get_gray(index) < 50

    def __getattr__(self, n):
        return lambda *a, **k: None


class _Noop:
    def __getattr__(self, n): return _Noop()
    def __call__(self, *a, **k): return None


class _MbuildSim:
    def __init__(self, cop, log=print):
        self.quad_rgb_sensor = _QuadRGB(cop, log)
    def __getattr__(self, n): return _Noop()


class _CyberPiSim:
    def __init__(self, log=print):
        self._log = log
    def __getattr__(self, n): return _Noop()


def install_modules(bot, log=print):
    """Enregistre mbot2/mbuild/cyberpi pour que `import mbot2` cible la simu."""
    sys.modules["mbot2"] = bot
    sys.modules["mbuild"] = _MbuildSim(bot.cop, log)
    sys.modules["cyberpi"] = _CyberPiSim(log)


def uninstall_modules():
    for m in ("mbot2", "mbuild", "cyberpi"):
        sys.modules.pop(m, None)
