"""
Raffinage : (1) plafond de vitesse base 10-12, (2) ROBUSTESSE au bruit capteur.
Le champion doit etre rapide ET survivre au bruit (transfert robot reel).
"""
import json
import random

import lf_harness as H


def noisy_controller(base_ctl, sigma, seed=1):
    rng = random.Random(seed)
    def ctl(L, R, st):
        return base_ctl(L + rng.gauss(0, sigma), R + rng.gauss(0, sigma), st)
    return ctl


def evaluate(env, cfg, noises=(0.0, 0.05, 0.10)):
    """Retourne la perf nominale + le comportement sous bruit."""
    out = {"cfg": cfg}
    for s in noises:
        base_ctl = H.make_controller(cfg["kind"], kp=cfg.get("kp", 8), kd=cfg.get("kd", 1),
                                     base=cfg["base"], sign=1.0, turbo=cfg.get("turbo", 0))
        ctl = base_ctl if s == 0 else noisy_controller(base_ctl, s)
        r = H.run(env, ctl, budget=45.0)
        out[f"n{s}"] = r
    return out


if __name__ == "__main__":
    env = H.Env()
    # 1) plafond de vitesse
    refine = []
    for base in (10, 11, 12):
        for kp in (9, 11, 13, 15):
            for kd in (0, 1, 2):
                refine.append({"kind": "PD", "kp": kp, "kd": kd, "base": base})
    print(f"--- RAFFINAGE VITESSE : {len(refine)} configs ---", flush=True)
    speed_ok = []
    for cfg in refine:
        ctl = H.make_controller("PD", kp=cfg["kp"], kd=cfg["kd"], base=cfg["base"], sign=1.0)
        r = H.run(env, ctl, budget=45.0)
        ok = r["boucle_completee"] and r["ratio_sur_ligne"] >= 0.99
        if ok:
            speed_ok.append((r["duree_s"], r["steer_rms"], cfg, r))
        tag = "LOOP" if r["boucle_completee"] else ("LOST" if r["perdu"] else "----")
        print(f"  {tag} base={cfg['base']:<3} kp={cfg['kp']:<3} kd={cfg['kd']:<3} "
              f"t={r['duree_s']}s ratio={r['ratio_sur_ligne']} rms={r['steer_rms']}", flush=True)
    speed_ok.sort()
    print("\n--- candidats 100%% les plus rapides ---", flush=True)
    for t, rms, cfg, r in speed_ok[:8]:
        print(f"  t={t}s rms={rms} {cfg}", flush=True)

    # 2) robustesse au bruit sur le top-6
    print("\n--- ROBUSTESSE AU BRUIT (top candidats) ---", flush=True)
    cand = [c for _, _, c, _ in speed_ok[:6]]
    # ajoute 2 valeurs sures connues (lisses)
    cand += [{"kind": "PD", "kp": 10, "kd": 0, "base": 10},
             {"kind": "PD", "kp": 8, "kd": 1, "base": 8}]
    scored = []
    for cfg in cand:
        ev = evaluate(env, cfg)
        # robuste = boucle a tous les niveaux de bruit
        robust = all(ev[k]["boucle_completee"] for k in ("n0.0", "n0.05", "n0.1"))
        t = ev["n0.0"]["duree_s"]
        worst_ratio = min(ev[k]["ratio_sur_ligne"] for k in ("n0.0", "n0.05", "n0.1"))
        scored.append((not robust, t, -worst_ratio, cfg, ev))
        print(f"  base={cfg['base']:<3} kp={cfg.get('kp'):<3} kd={cfg.get('kd'):<3} | "
              f"t={t}s robuste={robust} | "
              f"n0={ev['n0.0']['boucle_completee']}/{ev['n0.0']['ratio_sur_ligne']} "
              f"n.05={ev['n0.05']['boucle_completee']}/{ev['n0.05']['ratio_sur_ligne']} "
              f"n.1={ev['n0.1']['boucle_completee']}/{ev['n0.1']['ratio_sur_ligne']}", flush=True)
    env.close()

    scored.sort(key=lambda x: x[:3])
    best = scored[0]
    champ = {"cfg": best[3], "res": best[4]["n0.0"], "robustesse": {
        k: best[4][k] for k in ("n0.0", "n0.05", "n0.1")}}
    print("\n=== CHAMPION FINAL (rapide + robuste) ===", flush=True)
    print(json.dumps(best[3]), "tour", best[4]["n0.0"]["duree_s"], "s", flush=True)
    with open("lf_champion.json", "w") as f:
        json.dump(champ, f, indent=2)
