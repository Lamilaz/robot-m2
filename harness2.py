"""
Harness de test DIRECT (sans serie) : execute du code mbot2 natif dans
CoppeliaSim via le backend simrobot (joints pilotes par l'API distante)
et mesure la trajectoire.

    import harness2
    cop = harness2.connect()
    print(harness2.run_test(cop, CODE_MBOT2, duration=8))
"""
import math
import time

from coppelia import Coppelia
import simrobot


def connect():
    return Coppelia().connect()


def _d(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def run_test(cop, code, duration=8.0, settle=1.0, log=lambda *a: None):
    cop.stop()
    time.sleep(0.6)
    cop.start(settle=settle)

    bot = simrobot.SimMBot2(cop, log=log)
    simrobot.install_modules(bot, log=log)

    p0 = bot.position()
    path = [p0]
    err = {}

    import threading

    def runner():
        try:
            exec(compile(code, "<algo>", "exec"), {"time": time})
        except Exception as e:
            err["e"] = repr(e)

    th = threading.Thread(target=runner, daemon=True)
    th.start()

    t0 = time.time()
    while time.time() - t0 < duration and th.is_alive():
        path.append(bot.position())
        time.sleep(0.2)

    bot.EM_stop()
    time.sleep(0.2)
    pf = bot.position()
    cop.stop()
    simrobot.uninstall_modules()

    traj = sum(_d(path[i], path[i - 1]) for i in range(1, len(path)))
    return {
        "depart": [round(v, 3) for v in p0],
        "arrivee": [round(v, 3) for v in pf],
        "distance_parcourue_m": round(traj, 3),
        "deplacement_m": round(_d(p0, pf), 3),
        "temps_s": round(time.time() - t0, 2),
        "erreur_algo": err.get("e"),
    }


DEMO = """
import mbot2
mbot2.forward(80, 2)
mbot2.turn_right(60, 1)
mbot2.forward(80, 2)
mbot2.EM_stop("ALL")
"""

if __name__ == "__main__":
    cop = connect()
    print("Connecte. Test demo (backend direct)...", flush=True)
    r = run_test(cop, DEMO, duration=8.0, log=print)
    print("\n=== RESULTAT ===")
    for k, v in r.items():
        print(f"  {k}: {v}")
    cop.close()
