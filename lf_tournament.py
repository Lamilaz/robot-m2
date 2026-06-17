"""
Tournoi de controleurs de suivi de ligne.
Execute une liste de configs sur la piste, classe par : boucle completee
d'abord, puis tour le plus RAPIDE, puis le plus propre (steer_rms).
Ecrit les resultats au fil de l'eau dans lf_results.csv (resiste a tout arret).
"""
import json
import sys
import time

import lf_harness as H

RESULTS = "lf_results.csv"


def rank_key(r):
    # tri : completee (1 d'abord), puis duree courte, puis dist longue
    return (0 if r["res"]["boucle_completee"] else 1,
            r["res"]["duree_s"] if r["res"]["boucle_completee"] else 1e9,
            -r["res"]["dist_sur_ligne_m"])


def run_configs(configs, budget=40.0, append=False):
    env = H.Env()
    rows = []
    mode = "a" if append else "w"
    with open(RESULTS, mode) as f:
        if not append:
            f.write("kind,kp,kd,base,turbo,boucle,perdu,duree_s,dist_ligne,ratio,steer_rms,score\n")
        for i, cfg in enumerate(configs):
            ctl = H.make_controller(cfg["kind"], kp=cfg.get("kp", 5), kd=cfg.get("kd", 2),
                                    base=cfg["base"], sign=1.0, turbo=cfg.get("turbo", 0.0))
            r = H.run(env, ctl, budget=budget)
            rows.append({"cfg": cfg, "res": r})
            f.write("{kind},{kp},{kd},{base},{turbo},{b},{p},{d},{dl},{ra},{sr},{sc}\n".format(
                kind=cfg["kind"], kp=cfg.get("kp", 5), kd=cfg.get("kd", 2), base=cfg["base"],
                turbo=cfg.get("turbo", 0.0), b=int(r["boucle_completee"]), p=int(r["perdu"]),
                d=r["duree_s"], dl=r["dist_sur_ligne_m"], ra=r["ratio_sur_ligne"],
                sr=r["steer_rms"], sc=r["score"]))
            f.flush()
            tag = "LOOP" if r["boucle_completee"] else ("LOST" if r["perdu"] else "----")
            print(f"[{i+1:2d}/{len(configs)}] {tag} {cfg['kind']:8s} "
                  f"kp={cfg.get('kp',5):<4} kd={cfg.get('kd',2):<4} base={cfg['base']:<4} "
                  f"-> t={r['duree_s']:>5}s ligne={r['dist_sur_ligne_m']:>5}m "
                  f"ratio={r['ratio_sur_ligne']} rms={r['steer_rms']}", flush=True)
    env.close()
    rows.sort(key=rank_key)
    return rows


if __name__ == "__main__":
    # PASSE 1 (coarse) : balayage large PD + baselines P/bangbang
    configs = []
    for base in (6, 9, 12):
        for kp in (4, 8, 12):
            for kd in (1, 3):
                configs.append({"kind": "PD", "kp": kp, "kd": kd, "base": base})
    # baselines
    configs += [
        {"kind": "P", "kp": 6, "base": 6},
        {"kind": "P", "kp": 10, "base": 9},
        {"kind": "bangbang", "kp": 5, "base": 6},
    ]
    print(f"PASSE 1 : {len(configs)} configs\n", flush=True)
    rows = run_configs(configs, budget=40.0)
    print("\n=== CLASSEMENT (top 8) ===", flush=True)
    for r in rows[:8]:
        print(f"  {r['cfg']}  ->  {r['res']}", flush=True)
    best = rows[0]
    print("\nCHAMPION passe 1:", json.dumps(best["cfg"]), best["res"], flush=True)
    with open("lf_champion.json", "w") as f:
        json.dump(best, f, indent=2)
