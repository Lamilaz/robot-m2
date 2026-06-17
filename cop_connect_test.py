"""Test connexion API distante CoppeliaSim + liste des objets de la scene."""
import sim

sim.simxFinish(-1)
cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
if cid == -1:
    raise SystemExit("[X] Connexion API distante echouee (CoppeliaSim lance ? port 19997 ?)")
print("Connecte. clientID =", cid)

# temps de ping
res, ping = sim.simxGetPingTime(cid)
print("ping:", ping, "ms")

# etat de la simulation
res, state = sim.simxGetIntegerSignal(cid, "dummy", sim.simx_opmode_blocking)

# liste tous les objets (handles + noms)
res, handles, intD, floatD, names = sim.simxGetObjectGroupData(
    cid, sim.sim_appobj_object_type, 0, sim.simx_opmode_blocking)
print(f"\n{len(handles)} objets dans la scene :")
for h, n in zip(handles, names):
    print(f"  handle {h:4d}  {n}")

sim.simxFinish(cid)
print("\nDeconnecte.")
