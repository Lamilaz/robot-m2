"""
Demontre la donnee ANALOGIQUE riche des capteurs de ligne :
fait avancer le robot et logge l'intensite continue gauche/droite.
Moteurs via serie (mbot2 emule), capteurs via API distante.
"""
import importlib.util
import threading
import time

import serial
import sim

# emulation mbot2
_spec = importlib.util.spec_from_file_location("mb", r"C:\mbot-sim\miniBlock.py")
mb = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(mb)

sim.simxFinish(-1)
cid = sim.simxStart('127.0.0.1', 19997, True, True, 5000, 5)
_, lf_l = sim.simxGetObjectHandle(cid, 'Line_follower_left', sim.simx_opmode_blocking)
_, lf_r = sim.simxGetObjectHandle(cid, 'Line_follower_right', sim.simx_opmode_blocking)

sim.simxStartSimulation(cid, sim.simx_opmode_blocking)
time.sleep(1.0)
sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_streaming)
sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_streaming)
time.sleep(0.4)

# moteurs (serie)
ser = serial.Serial("COM5", 115200, timeout=1)
stop = threading.Event()
m = mb.MBot(ser, lambda *a: None, stop)
m2 = mb._Mbot2Sim(m, lambda *a: None)

def analog():
    rcl, dsl, al = sim.simxReadVisionSensor(cid, lf_l, sim.simx_opmode_buffer)
    rcr, dsr, ar = sim.simxReadVisionSensor(cid, lf_r, sim.simx_opmode_buffer)
    gl = al[0][10] if al else None
    gr = ar[0][10] if ar else None
    return gl, gr

print("=== Le robot avance, lecture analogique continue ===")
print(" t     gauche  droite   (0=sur la ligne noire, 1=fond blanc)")
m2.drive_speed(40, 40)  # avance doucement
t0 = time.time()
while time.time() - t0 < 6:
    gl, gr = analog()
    bar_l = "#" * int((1 - gl) * 20) if gl is not None else "?"
    print(f" {time.time()-t0:4.1f}  {gl:.3f}  {gr:.3f}   |{bar_l:<20}|")
    time.sleep(0.25)

m.stop()
ser.close()
sim.simxStopSimulation(cid, sim.simx_opmode_blocking)
sim.simxFinish(cid)
print("\n=> Valeurs CONTINUES : on peut deduire position ET epaisseur du trait.")
