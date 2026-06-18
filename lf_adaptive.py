"""Test du controleur ADAPTATIF (vite sur droites, lent en virage) vs champion P."""
import json
import random
import lf_harness as H


def noisy(base_ctl, sigma, seed=1):
    rng = random.Random(seed)
    def ctl(L, R, st):
        return base_ctl(L + rng.gauss(0, sigma), R + rng.gauss(0, sigma), st)
    return ctl


env = H.Env()
configs = []
for base in (9, 10, 11):
    for turbo in (4, 6, 9):
        for kp in (11, 13):
            configs.append({"kind": "adaptive", "kp": kp, "kd": 0, "base": base, "turbo": turbo})

print(f"ADAPTATIF : {len(configs)} configs", flush=True)
best = None
for cfg in configs:
    ctl = H.make_controller("adaptive", kp=cfg["kp"], kd=0, base=cfg["base"],
                            sign=1.0, turbo=cfg["turbo"])
    r = H.run(env, ctl, budget=45.0)
    tag = "LOOP" if r["boucle_completee"] else ("LOST" if r["perdu"] else "----")
    ok = r["boucle_completee"] and r["ratio_sur_ligne"] >= 0.99
    print(f"  {tag} base={cfg['base']:<3} turbo={cfg['turbo']:<3} kp={cfg['kp']:<3} "
          f"t={r['duree_s']}s ratio={r['ratio_sur_ligne']} rms={r['steer_rms']}"
          f"{'  <= 100%' if ok else ''}", flush=True)
    if ok and (best is None or r["duree_s"] < best[0]):
        best = (r["duree_s"], cfg, r)

# robustesse du meilleur adaptatif
print("\n--- robustesse au bruit du meilleur adaptatif ---", flush=True)
if best:
    cfg = best[1]
    for s in (0.0, 0.05, 0.1):
        bc = H.make_controller("adaptive", kp=cfg["kp"], kd=0, base=cfg["base"],
                               sign=1.0, turbo=cfg["turbo"])
        c = bc if s == 0 else noisy(bc, s)
        r = H.run(env, c, budget=45.0)
        print(f"  bruit={s}: loop={r['boucle_completee']} t={r['duree_s']}s "
              f"ratio={r['ratio_sur_ligne']}", flush=True)
    print(f"\nMEILLEUR ADAPTATIF: {cfg} tour {best[0]}s (champion P actuel = 13.8s)", flush=True)
else:
    print("aucun adaptatif 100%% -> le champion P (13.8s) reste le meilleur", flush=True)
env.close()
