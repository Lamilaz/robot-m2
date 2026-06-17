"""Charge la piste de suivi de ligne et lit les capteurs (calage ligne/fond)."""
import time
import sim

SCENE = r"C:\mBot-simulation\V-REP scenes\Line follower.ttt"

sim.simxFinish(-1)
cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
if cid == -1:
    raise SystemExit("connexion echouee")

# stoppe une eventuelle simu en cours puis charge la scene
sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
time.sleep(0.5)
r = sim.simxLoadScene(cid, SCENE, 0, sim.simx_opmode_blocking)
print("simxLoadScene ret:", r, "(0=ok)")
time.sleep(1.0)

_, lf_l = sim.simxGetObjectHandle(cid, 'Line_follower_left', sim.simx_opmode_blocking)
_, lf_r = sim.simxGetObjectHandle(cid, 'Line_follower_right', sim.simx_opmode_blocking)
_, mbot = sim.simxGetObjectHandle(cid, 'mBot', sim.simx_opmode_blocking)
print("handles L/R/mBot:", lf_l, lf_r, mbot)

sim.simxStartSimulation(cid, sim.simx_opmode_blocking)
time.sleep(2.0)
sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_streaming)
sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_streaming)
sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_streaming)
time.sleep(1.0)

print("\n=== Capteurs sur la piste (robot a l'arret) ===")
for i in range(10):
    _, _, al = sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_buffer)
    _, _, ar = sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_buffer)
    _, pos = sim.simxGetObjectPosition(cid, mbot, -1, sim.simx_opmode_buffer)
    gl = al[0][10] if (al and al[0]) else None
    gr = ar[0][10] if (ar and ar[0]) else None
    sl = f"{gl:.3f}" if gl is not None else "None"
    sr = f"{gr:.3f}" if gr is not None else "None"
    print(f"  gauche={sl}  droite={sr}   pos=({pos[0]:.2f},{pos[1]:.2f})")
    time.sleep(0.4)

sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
sim.simxFinish(cid)
print("\n(0=noir/ligne, 1=blanc/fond)")
