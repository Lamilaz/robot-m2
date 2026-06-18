"""
Sweep COMPLET et reproductible (harness synchrone) du suiveur de ligne.
Classe par : boucle completee, ratio>=0.97, puis tour le plus RAPIDE, puis propre.
Resultats incrementaux dans lf_results.csv ; champion dans lf_champion.json.
"""
import json
import lf_harness as H

RESULTS = "lf_results.csv"


def build_configs():
    cfgs = []
    for base in (6, 8, 10, 12, 14, 16):
        for kp in (4, 6, 8, 10, 12):
            for kd in (0, 1, 2, 3):
                cfgs.append({"kind": "PD", "kp": kp, "kd": kd, "base": base})
    # turbo : vise des tours rapides (boost sur les droites)
    for base in (6, 8, 10):
        for turbo in (4, 8, 12):
            for kp in (8, 10):
                cfgs.append({"kind": "PD", "kp": kp, "kd": 2, "base": base, "turbo": turbo})
    return cfgs


def quality(r):
    return (r["boucle_completee"] and not r["perdu"] and r["ratio_sur_ligne"] >= 0.97)


def rank_key(r):
    res = r["res"]
    return (0 if quality(res) else 1,
            res["duree_s"] if quality(res) else 1e9,
            res["steer_rms"],
            -res["dist_sur_ligne_m"])


if __name__ == "__main__":
    configs = build_configs()
    env = H.Env()
    print(f"SWEEP : {len(configs)} configs (dt={env.dt:.3f}, ctrl={env.ctrl_dt:.3f})", flush=True)
    rows = []
    with open(RESULTS, "w") as f:
        f.write("kind,kp,kd,base,turbo,boucle,perdu,duree_s,dist_ligne,ratio,steer_rms,score\n")
        for i, cfg in enumerate(configs):
            ctl = H.make_controller(cfg["kind"], kp=cfg.get("kp", 5), kd=cfg.get("kd", 2),
                                    base=cfg["base"], sign=1.0, turbo=cfg.get("turbo", 0.0))
            r = H.run(env, ctl, budget=45.0)
            rows.append({"cfg": cfg, "res": r})
            f.write("{k},{p},{d},{b},{t},{lo},{pe},{du},{dl},{ra},{sr},{sc}\n".format(
                k=cfg["kind"], p=cfg.get("kp", 5), d=cfg.get("kd", 2), b=cfg["base"],
                t=cfg.get("turbo", 0), lo=int(r["boucle_completee"]), pe=int(r["perdu"]),
                du=r["duree_s"], dl=r["dist_sur_ligne_m"], ra=r["ratio_sur_ligne"],
                sr=r["steer_rms"], sc=r["score"]))
            f.flush()
            tag = "LOOP" if r["boucle_completee"] else ("LOST" if r["perdu"] else "----")
            print(f"[{i+1:3d}/{len(configs)}] {tag} kp={cfg.get('kp'):<3} kd={cfg.get('kd'):<3} "
                  f"base={cfg['base']:<3} turbo={cfg.get('turbo',0):<3} "
                  f"-> t={r['duree_s']:>6}s ratio={r['ratio_sur_ligne']:<5} "
                  f"rms={r['steer_rms']}", flush=True)
    env.close()

    rows.sort(key=rank_key)
    print("\n=== TOP 12 (tour rapide & propre) ===", flush=True)
    for r in rows[:12]:
        c, res = r["cfg"], r["res"]
        print(f"  base={c['base']:<3} kp={c.get('kp'):<3} kd={c.get('kd'):<3} "
              f"turbo={c.get('turbo',0):<3} | t={res['duree_s']}s ratio={res['ratio_sur_ligne']} "
              f"loop={res['boucle_completee']} rms={res['steer_rms']}", flush=True)
    best = rows[0]
    print("\nCHAMPION:", json.dumps(best["cfg"]), best["res"], flush=True)
    with open("lf_champion.json", "w") as f:
        json.dump(best, f, indent=2)
