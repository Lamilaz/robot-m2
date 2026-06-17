"""
Compare plusieurs algorithmes mBot2 sur la meme scene et les classe.
Demonstration du but final : trouver le meilleur algorithme par la mesure.
"""
import time

import harness
import sim

# Plusieurs strategies (code mBot2 natif). Objectif : aller le plus loin possible.
ALGOS = {
    "tout_droit": """
import mbot2
mbot2.forward(100, 6)
mbot2.EM_stop("ALL")
""",
    "zigzag": """
import mbot2
for _ in range(4):
    mbot2.forward(100, 1.0)
    mbot2.turn_right(60, 0.4)
mbot2.EM_stop("ALL")
""",
    "prudent_ultrason": """
import mbot2, mbuild, time
t = time.time()
while time.time() - t < 6:
    d = mbuild.ultrasonic2.get(1)
    if d is not None and 0 < d < 25:
        mbot2.turn_right(70, 0.5)   # obstacle -> evite
    else:
        mbot2.forward(100, 0.3)     # voie libre -> avance
mbot2.EM_stop("ALL")
""",
}

if __name__ == "__main__":
    cid = harness.connect()
    results = {}
    for name, code in ALGOS.items():
        print(f"\n--- TEST: {name} ---")
        r = harness.run_test(cid, code, duration=8.0)
        results[name] = r
        print(f"  deplacement={r['deplacement_m']} m  "
              f"distance={r['distance_parcourue_m']} m  temps={r['temps_s']}s "
              f"err={r['erreur_algo']}")
        time.sleep(1.0)  # laisse la simu se stabiliser entre 2 tests
    sim.simxFinish(cid)

    print("\n========== CLASSEMENT (deplacement decroissant) ==========")
    rank = sorted(results.items(), key=lambda x: -x[1]["deplacement_m"])
    for i, (name, r) in enumerate(rank, 1):
        print(f"  {i}. {name:18s} deplacement={r['deplacement_m']} m   temps={r['temps_s']} s")
    print(f"\n>>> MEILLEUR : {rank[0][0]} ({rank[0][1]['deplacement_m']} m)")
