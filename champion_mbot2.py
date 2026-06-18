# === Suiveur de ligne mBot2 - champion CoppeliaSim transpile ==============
# Issu d'un sweep de 170+ configs en simu synchrone (reproductible).
# Champion simu : PD kp=11 kd=0 base=11 rad/s
#   -> tour complet en 13.8s, 100% sur la ligne, ROBUSTE au bruit capteur.
#
# Loi de commande (normalisee, donc transferable & sure) :
#   e = offset_ligne / OFFSET_MAX   (borne a [-1,1])
#   c = SIGN * BASE * (KP*e + KD*de)         correction bornee a +-KP*BASE
#   roues : drive_speed(BASE - c, BASE + c)
# Calibration robot reel : 3 constantes seulement -> OFFSET_MAX, SIGN, BASE.
import mbuild, mbot2, cyberpi, time

BASE       = 50     # vitesse de croisiere (RPM). Monte-la quand ca suit bien.
OFFSET_MAX = 100.0           # plage de get_offset_track (calibrer : |offset| max observe)
KP         = 0.85       # correction proportionnelle (fraction de BASE a offset plein)
KD         = 0.0       # derive (ratio kd/kp du champion = 0.00)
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
