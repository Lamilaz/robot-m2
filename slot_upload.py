"""
Ecrit un programme Python dans un SLOT mainN.py de la flash CyberPi via REPL,
puis le firmware le lance (molette CyberPi) AVEC l'init mBuild -> capteurs actifs.

Ecriture robuste : base64 par morceaux alignes sur 4 (chaque morceau se decode
seul), chaque exec auto-suffisant (aucune variable partagee entre execs).
Verification par relecture de la taille.
"""
import base64
import time

import protocol


def _exec(ser, code, t=0.8):
    ser.reset_input_buffer()
    ser.write(protocol.HEARTBEAT)
    time.sleep(0.04)
    ser.write(protocol.exec_frame(code))
    ser.flush()
    b = bytearray()
    t0 = time.time()
    while time.time() - t0 < t:
        if ser.in_waiting:
            b += ser.read(ser.in_waiting)
        time.sleep(0.03)
    return protocol.strip_frames(bytes(b)).decode("latin1", "replace").strip()


def write_slot(ser, code, slot=1, log=print, chunk=160):
    path = "/flash/main%d.py" % slot
    b64 = base64.b64encode(code.encode("utf-8")).decode("ascii")
    assert chunk % 4 == 0
    log("Ecriture de %d o (%d b64) dans %s ..." % (len(code), len(b64), path))
    first = True
    for i in range(0, len(b64), chunk):
        c = b64[i:i + chunk]
        mode = "wb" if first else "ab"
        cmd = ("import ubinascii as u\n"
               "f=open('%s','%s');f.write(u.a2b_base64('%s'));f.close()" % (path, mode, c))
        _exec(ser, cmd, t=0.5)
        first = False
    # verification taille
    got = _exec(ser, "import os;print('SZ=%%d'%%os.stat('%s')[6])" % path)
    exp = len(code.encode("utf-8"))
    ok = ("SZ=%d" % exp) in got
    log("  taille attendue=%d, robot dit: %s -> %s" % (exp, got, "OK" if ok else "MISMATCH"))
    # relit le debut pour controle visuel
    head = _exec(ser, "print(repr(open('%s').read()[:60]))" % path)
    log("  debut: " + head.encode("ascii", "replace").decode())
    return ok


def restore_factory(ser, slot=1, log=print):
    """Restaure mainN.py depuis factoryN.py (filet de securite)."""
    cmd = ("d=open('/flash/factory%d.py').read()\n"
           "f=open('/flash/main%d.py','w');f.write(d);f.close();print('restored')" % (slot, slot))
    log("Restauration slot %d depuis factory%d.py: %s" % (slot, slot, _exec(ser, cmd)))


SENSOR_TEST = """import mbuild, cyberpi, time
q = mbuild.quad_rgb_sensor
while True:
    o = q.get_offset_track(1)
    g1 = q.get_gray(1)
    g2 = q.get_gray(2)
    cyberpi.display.show_label('off=%d' % o, 24, 'center', 'top')
    cyberpi.display.show_label('g %d %d' % (g1, g2), 16, 'center', 'middle')
    cyberpi.led.on(255, 0, 0) if g1 < 30 else cyberpi.led.on(0, 200, 0)
    time.sleep(0.05)
"""

if __name__ == "__main__":
    import sys
    ser = protocol.open_port()
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "restore":
            restore_factory(ser, 1)
        else:
            ok = write_slot(ser, SENSOR_TEST, slot=1)
            print("UPLOAD", "OK" if ok else "ECHEC")
    finally:
        ser.close()
