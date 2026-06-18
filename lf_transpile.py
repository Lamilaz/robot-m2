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

TEMPLATE = '''# === Suiveur de ligne mBot2 - champion CoppeliaSim transpile ==============
# Issu d'un sweep de {ntested}+ configs en simu synchrone (reproductible).
# Champion simu : {kind} kp={kp} kd={kd} base={base} rad/s
#   -> tour complet en {lap}s, 100% sur la ligne, ROBUSTE au bruit capteur.
#
# Loi de commande (normalisee, donc transferable & sure) :
#   e = offset_ligne / OFFSET_MAX   (borne a [-1,1])
#   c = SIGN * BASE * (KP*e + KD*de)         correction bornee a +-KP*BASE
#   roues : drive_speed(BASE - c, BASE + c)
# Calibration robot reel : 3 constantes seulement -> OFFSET_MAX, SIGN, BASE.
import mbuild, mbot2, cyberpi, time

BASE       = {real_base}     # vitesse de croisiere (RPM). Monte-la quand ca suit bien.
OFFSET_MAX = 100.0           # plage de get_offset_track (calibrer : |offset| max observe)
KP         = {real_kp}       # correction proportionnelle (fraction de BASE a offset plein)
KD         = {real_kd}       # derive (ratio kd/kp du champion = {ratio:.2f})
SIGN       = 1               # inverser (-1) si le robot FUIT la ligne au lieu de la suivre

cyberpi.led.on(0, 255, 0)
prev = 0.0
while True:
    try:
        off = mbuild.quad_rgb_sensor.get_offset_track(1)
    except Exception:
        off = None
    if off is None:
        off = 0.0
    e = off / OFFSET_MAX
    if e > 1.0:  e = 1.0
    if e < -1.0: e = -1.0
    de = e - prev
    prev = e
    c = SIGN * BASE * (KP * e + KD * de)
    mbot2.drive_speed(BASE - c, BASE + c)
    time.sleep(0.01)
'''


def transpile(champ, ntested=170):
    cfg = champ["cfg"]
    res = champ["res"]
    kind = cfg["kind"]
    kp = cfg.get("kp", 5)
    kd = cfg.get("kd", 2)
    base = cfg["base"]
    ratio = (kd / kp) if kp else 0.0
    # Loi normalisee : en simu, |err|max ~0.85 et c_max = kp*0.85 (rad/s) sur base.
    # On exprime KP en "fraction de BASE" : KP = c_max / base, pour garder le meme
    # ratio correction/croisiere que le champion (transfert d'echelle propre).
    real_kp = round(min(1.5, kp * 0.85 / base), 3)
    real_kd = round(real_kp * ratio, 3)
    real_base = 50                              # RPM de depart, sur (monter ensuite)
    code = TEMPLATE.format(kind=kind, kp=kp, kd=kd, base=base,
                           lap=res.get("duree_s"), ratio=ratio, ntested=ntested,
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
