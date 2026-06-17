# ============================================================
#  mBot2 (mBot Neo / CyberPi) - programmes de demarrage Python
# ============================================================
#  COMMENT L'UTILISER :
#   1. Ouvre mBlock 5 (ou https://ide.mblock.cc)
#   2. Appareils -> ajoute "CyberPi" (= cerveau du mBot2) -> Connect
#   3. Passe en mode PYTHON, colle UN des programmes ci-dessous
#   4. Clique TELEVERSER (Upload) -> le robot tourne tout seul
#      (MicroPython embarque, n'ecrase PAS le firmware)
#
#  Vitesses mBot2 : 0..100  (et negatif pour l'inverse)
#  NB: selon ta version de mBlock, le nom exact d'une fonction peut
#      changer -> glisse le bloc equivalent et regarde l'onglet </> Python.
# ============================================================

import cyberpi
import mbot2
import mbuild
import time


# ------------------------------------------------------------
# PROGRAMME 1 - Mouvements de base (decommente pour l'utiliser)
# ------------------------------------------------------------
# cyberpi.display.show_label("Mouvements", 16, "center")
# cyberpi.led.on(0, 60, 0)            # LED verte
#
# mbot2.forward(50)                   # avance (vitesse 0-100)
# time.sleep(2)
# mbot2.turn_right(50)               # tourne a droite
# time.sleep(1)
# mbot2.backward(50)                # recule
# time.sleep(1)
# mbot2.EM_stop("ALL")              # arret des moteurs
# cyberpi.led.off()


# ------------------------------------------------------------
# PROGRAMME 2 - Evitement d'obstacle (capteur Ultrasonic 2)
# ------------------------------------------------------------
SPEED = 40          # vitesse de croisiere
SEUIL_CM = 20       # on evite si un obstacle est a moins de 20 cm

cyberpi.display.show_label("mBot2 pret", 16, "center")
time.sleep(1)

while True:
    # distance en cm (capteur Ultrasonic 2 du mBot2)
    dist = mbuild.ultrasonic2.get(1)
    cyberpi.display.show_label("dist: %d cm" % dist, 16, "top")

    if dist < SEUIL_CM:
        # obstacle -> stop, recule, tourne
        cyberpi.led.on(60, 0, 0)            # rouge
        mbot2.EM_stop("ALL")
        time.sleep(0.2)
        mbot2.backward(SPEED)
        time.sleep(0.5)
        mbot2.turn_right(SPEED)
        time.sleep(0.5)
    else:
        # voie libre -> on avance
        cyberpi.led.on(0, 60, 0)            # vert
        mbot2.forward(SPEED)

    time.sleep(0.1)
