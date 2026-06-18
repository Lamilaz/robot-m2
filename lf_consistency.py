"""Test de reproductibilite : meme config N fois -> doit etre coherent."""
import sys
import lf_harness as H

kp = float(sys.argv[1]) if len(sys.argv) > 1 else 8.0
kd = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
base = float(sys.argv[3]) if len(sys.argv) > 3 else 9.0
N = int(sys.argv[4]) if len(sys.argv) > 4 else 5

env = H.Env()
print(f"Config PD kp={kp} kd={kd} base={base}, {N} runs", flush=True)
res = []
for i in range(N):
    ctl = H.make_controller("PD", kp=kp, kd=kd, base=base, sign=1.0)
    r = H.run(env, ctl, budget=40.0)
    res.append(r)
    print(f"  run {i+1}: loop={r['boucle_completee']} perdu={r['perdu']} "
          f"t={r['duree_s']}s ligne={r['dist_sur_ligne_m']}m ratio={r['ratio_sur_ligne']} "
          f"reset_echoue={r.get('reset_echoue', False)}", flush=True)
env.close()

loops = sum(1 for r in res if r["boucle_completee"])
times = [r["duree_s"] for r in res if r["boucle_completee"]]
print(f"\nbilan: {loops}/{N} tours complets", flush=True)
if times:
    print(f"  temps tours: min={min(times)} max={max(times)} "
          f"moy={sum(times)/len(times):.1f}", flush=True)
