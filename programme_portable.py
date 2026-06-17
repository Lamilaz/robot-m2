# === ENTETE UNIVERSELLE : ce meme code marche en SIMU et sur le VRAI mBot2 ===
# - Dans miniBlock (simulation) : 'robot' est deja fourni -> l'entete ne fait rien.
# - Sur le vrai mBot2 (mBlock -> Televerser) : l'entete construit 'robot' avec
#   l'API mbot2/cyberpi. Tu ecris ton programme UNE fois, il tourne des 2 cotes.
try:
    robot
except NameError:                       # -> vrai mBot2 (CyberPi / MicroPython)
    import mbot2, mbuild
    from time import sleep as _sleep
    class _Robot:
        def forward(self, s, t=None):
            mbot2.forward(s, t) if t else mbot2.drive_speed(s, s)
        def backward(self, s, t=None):
            mbot2.backward(s, t) if t else mbot2.drive_speed(-s, -s)
        def turn_left(self, s, t=None):
            mbot2.turn_left(s, t) if t else mbot2.drive_speed(-s, s)
        def turn_right(self, s, t=None):
            mbot2.turn_right(s, t) if t else mbot2.drive_speed(s, -s)
        def stop(self):
            mbot2.drive_speed(0, 0)
        def distance(self):
            return mbuild.ultrasonic2.get(1)
        def wait(self, t):
            _sleep(t)
    robot = _Robot()

# ============================================================================
#  TON PROGRAMME (portable simu <-> robot)
#  API : robot.forward(v, t)  backward(v, t)  turn_left(v, t)  turn_right(v, t)
#        robot.stop()   robot.distance()   robot.wait(t)
#  v = vitesse (~0..100),  t = duree en secondes (optionnel : si absent = continu)
# ============================================================================

robot.forward(60, 2)        # avance 2 s
robot.turn_right(60, 1)     # tourne a droite 1 s
robot.backward(60, 1)       # recule 1 s
robot.stop()

# robot.distance()  -> distance ultrason en cm (si capteur present)
