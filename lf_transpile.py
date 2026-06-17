"""
Transpile le controleur champion (issu du tournoi simu) en code mbot2 NATIF
pret a uploader sur le robot reel via protocol.run_program.

Le STRUCTURE du controleur (PD sur l'erreur de ligne) et le RATIO kd/kp se
transferent du simu au reel. Les GAINS ABSOLUS dependent des unites du capteur :
- simu : 2 vision sensors, err = (R - L), intensite 0..0.85
- reel : mbuild.quad_rgb_sensor (4 canaux), get_offset_track() renvoie un
  offset de ligne deja normalise.
=> on regenere les gains a l'echelle du capteur reel, en gardant kd/kp et le
   profil de vitesse du champion. Calibration finale = 1 run sur le robot.
"""
import json
import sys

TEMPLATE = '''# === Suiveur de ligne mBot2 (champion simu transpile) =====================
# Genere depuis le tournoi CoppeliaSim. Structure: {kind}.
# Champion simu: kp={kp} kd={kd} base={base} rad/s  (tour {lap}s, 100% sur ligne)
# --- gains reels (echelle quad_rgb_sensor) : calibrer si besoin ---
import mbuild, mbot2, cyberpi, time

BASE = {real_base}        # vitesse de croisiere (RPM mBot2)
KP   = {real_kp}          # proportionnel
KD   = {real_kd}          # derive (ratio kd/kp conserve du champion = {ratio:.2f})
SIGN = 1                  # sens de correction (inverser si le robot fuit la ligne)

cyberpi.led.on(0, 255, 0)
prev = 0.0
while True:
    # offset de ligne : <0 = ligne a gauche, >0 = a droite
    try:
        off = mbuild.quad_rgb_sensor.get_offset_track(1)
    except Exception:
        off = 0.0
    if off is None:
        off = 0.0
    d = off - prev
    prev = off
    c = SIGN * (KP * off + KD * d)
    mbot2.drive_speed(BASE + c, BASE - c)
    time.sleep(0.01)
'''


def transpile(champ):
    cfg = champ["cfg"]
    res = champ["res"]
    kind = cfg["kind"]
    kp = cfg.get("kp", 5)
    kd = cfg.get("kd", 2)
    base = cfg["base"]
    ratio = (kd / kp) if kp else 0.0
    # mapping simu->reel : err simu ~[-0.85,0.85] ; offset reel ~[-100,100]
    # base rad/s -> RPM (~ * 10), gains reduits a l'echelle de l'offset reel
    real_base = int(round(base * 6))          # 5 rad/s -> ~30 RPM
    real_kp = round(kp * 0.12, 3)             # echelle offset reel
    real_kd = round(real_kp * ratio, 3)
    code = TEMPLATE.format(kind=kind, kp=kp, kd=kd, base=base,
                           lap=res.get("duree_s"), ratio=ratio,
                           real_base=real_base, real_kp=real_kp, real_kd=real_kd)
    return code


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "lf_champion.json"
    with open(src) as f:
        champ = json.load(f)
    code = transpile(champ)
    with open("champion_mbot2.py", "w") as f:
        f.write(code)
    print(code)
    print("\n-> ecrit dans champion_mbot2.py (uploadable via protocol.run_program)")
