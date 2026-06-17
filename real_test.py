"""Validation transpilage sur robot REEL, sans mouvement (LED + lecture capteur)."""
import sys
import protocol

# Code mbot2 NATIF (identique a ce qui tourne en simu), mais sans moteurs :
# - LED verte = upload OK
# - lit la luminosite (photoresistance) et l'ultrason, les renvoie en print
CODE = """
import cyberpi, mbuild, time
cyberpi.led.on(0, 255, 0)
try:
    bri = cyberpi.get_bri()
except Exception as e:
    bri = "n/a(%s)" % e
try:
    dist = mbuild.ultrasonic2.get(1)
except Exception as e:
    dist = "n/a(%s)" % e
print("TRANSPILE_OK bri=%s dist=%s" % (bri, dist))
"""

if __name__ == "__main__":
    ser = protocol.open_port()
    try:
        protocol.run_program(ser, CODE, log=print)
    finally:
        ser.close()
