"""Explore les valeurs ANALOGIQUES des capteurs de ligne (vision sensors) via l'API distante."""
import time
import sim

sim.simxFinish(-1)
cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
if cid == -1:
    raise SystemExit("connexion echouee")

_, lf_l = sim.simxGetObjectHandle(cid, 'Line_follower_left', sim.simx_opmode_blocking)
_, lf_r = sim.simxGetObjectHandle(cid, 'Line_follower_right', sim.simx_opmode_blocking)
_, mbot = sim.simxGetObjectHandle(cid, 'mBot', sim.simx_opmode_blocking)
print("handles:", lf_l, lf_r, mbot)

sim.simxStartSimulation(cid, sim.simx_opmode_blocking)
time.sleep(1.0)
sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_streaming)
sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_streaming)
sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_streaming)
time.sleep(0.6)

print("\n=== Lecture analogique des capteurs de ligne ===")
print("(aux : 15 valeurs ; l'intensite moyenne = index 10, 0=noir/ligne 1=blanc)")
for i in range(12):
    rcl, dsl, auxl = sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_buffer)
    rcr, dsr, auxr = sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_buffer)
    _, pos = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_buffer)
    if auxl and auxr:
        # paquet par defaut : [..., intensite/R/G/B/depth min(5), max(5), avg(5)]
        gl = auxl[0]
        gr = auxr[0]
        avg_int_l = gl[10] if len(gl) > 10 else None
        avg_int_r = gr[10] if len(gr) > 10 else None
        print(f"  t{i:2d}  gauche_avg={avg_int_l:.3f}  droite_avg={avg_int_r:.3f}  "
              f"detect(G/D)={dsl}/{dsr}  pos=({pos[0]:.2f},{pos[1]:.2f})")
    else:
        print(f"  t{i:2d}  pas de donnees aux (sensor pas encore calcule)")
    time.sleep(0.3)

sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
sim.simxFinish(cid)
