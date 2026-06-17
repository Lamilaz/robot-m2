"""Passe 2 : raffinage autour du champion (base 9-11) + variantes TURBO.
   Objectif : tour le plus rapide en restant a >=93% sur ligne et boucle bouclee."""
import json

import lf_tournament as T

configs = []
# A) grille fine autour du champion
for base in (9, 10, 11):
    for kp in (6, 8, 10):
        for kd in (0.5, 1, 1.5):
            configs.append({"kind": "PD", "kp": kp, "kd": kd, "base": base})
# B) variantes TURBO (boost sur droite, base plus basse en virage)
for base in (6, 7, 8):
    for turbo in (3, 5, 7):
        configs.append({"kind": "PD", "kp": 8, "kd": 1, "base": base, "turbo": turbo})

print(f"PASSE 2 : {len(configs)} configs", flush=True)
rows = T.run_configs(configs, budget=35.0, append=True)

# classement : completee, ratio>=0.93 d'abord, puis tour rapide
def good(r):
    return r["res"]["boucle_completee"] and r["res"]["ratio_sur_ligne"] >= 0.93

rows.sort(key=lambda r: (0 if good(r) else 1,
                         r["res"]["duree_s"] if good(r) else 1e9,
                         r["res"]["steer_rms"]))
print("\n=== CLASSEMENT PASSE 2 (top 10, propre & rapide) ===", flush=True)
for r in rows[:10]:
    print(f"  {r['cfg']}  ->  t={r['res']['duree_s']}s "
          f"ratio={r['res']['ratio_sur_ligne']} loop={r['res']['boucle_completee']} "
          f"rms={r['res']['steer_rms']}", flush=True)

best = rows[0]
print("\nCHAMPION (passe 1+2):", json.dumps(best["cfg"]), best["res"], flush=True)
with open("lf_champion.json", "w") as f:
    json.dump(best, f, indent=2)
