"""
miniBlock - un "mBlock-like" ultra simplifie pour piloter le mBot en LIVE
=========================================================================
- Editeur de code Python (API mbot simple)
- Selection du port COM (+ rafraichir)
- Bouton RUN (live) / STOP
- Panneau de logs (octets envoyes, reponses capteurs, erreurs)
- Marche sur la SIMULATION (com0com COM5 -> CoppeliaSim COM6)
  ET sur le VRAI ROBOT (port USB/Bluetooth du mBot, firmware Makeblock d'origine)

Aucune dependance hors pyserial :  python -m pip install pyserial
Lancer :  python C:\\mbot-sim\\miniBlock.py

API disponible dans ton code :
    mbot.forward(v)      avancer        (v = -255..255)
    mbot.backward(v)     reculer
    mbot.left(v)         tourner gauche
    mbot.right(v)        tourner droite
    mbot.motor(port, v)  un moteur (port 9=M1 gauche, 10=M2 droite)
    mbot.joystick(l, r)  deux moteurs d'un coup
    mbot.stop()          arret
    mbot.ultrasonic()    -> distance en cm (capteur ultrason)
    mbot.linefollower()  -> 0..3 (suiveur de ligne)
    mbot.wait(s)         pause en secondes (interruptible par STOP)
    print(...)           ecrit dans les logs
"""

import struct
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, font

import serial
import serial.tools.list_ports

# --- Protocole Makeblock / Orion -------------------------------------------
HEADER = bytes([0xFF, 0x55])
GET, RUN = 0x01, 0x02
DEV_ULTRASONIC, DEV_JOYSTICK, DEV_MOTOR, DEV_LINEFOLLOWER = 0x01, 0x05, 0x0A, 0x11
PORT_M1, PORT_M2 = 0x09, 0x0A


class StopExecution(Exception):
    pass


class MBot:
    """API exposee au code utilisateur. Ecrit le protocole sur le port serie."""

    def __init__(self, ser, log, stop_event):
        self.ser = ser
        self._log = log
        self._stop = stop_event
        self._idx = 0

    # -- bas niveau --
    def _check_stop(self):
        if self._stop.is_set():
            raise StopExecution()

    def _frame(self, action, device, data=b""):
        self._idx = (self._idx + 1) & 0xFF
        payload = bytes([self._idx, action, device]) + bytes(data)
        return HEADER + bytes([len(payload)]) + payload

    def _send(self, action, device, data=b""):
        self._check_stop()
        f = self._frame(action, device, data)
        self.ser.write(f)
        self.ser.flush()
        self._log("TX " + f.hex(" "))

    @staticmethod
    def _i16(v):
        v = max(-255, min(255, int(v)))
        return v.to_bytes(2, "little", signed=True)

    # -- mouvements --  (gauche cable a l'envers sur mBot)
    def joystick(self, left, right):
        self._send(RUN, DEV_JOYSTICK, self._i16(left) + self._i16(right))

    def forward(self, v=100):
        self._log(f"-> AVANCE {v}")
        self.joystick(-v, v)

    def backward(self, v=100):
        self._log(f"-> RECULE {v}")
        self.joystick(v, -v)

    def left(self, v=100):
        self._log(f"-> GAUCHE {v}")
        self.joystick(v, v)

    def right(self, v=100):
        self._log(f"-> DROITE {v}")
        self.joystick(-v, -v)

    def motor(self, port, v):
        self._send(RUN, DEV_MOTOR, bytes([port]) + self._i16(v))

    def stop(self):
        self._log("-> STOP")
        self.joystick(0, 0)

    # -- capteurs (lecture = envoi GET puis lecture reponse, avec retry) --
    def _read_float(self, device, port, timeout=0.4, retries=4):
        for _ in range(retries):
            self._check_stop()
            try:
                self.ser.reset_input_buffer()
            except Exception:
                pass
            self._send(GET, device, bytes([port]))
            buf = bytearray()
            deadline = time.time() + timeout
            while time.time() < deadline:
                n = self.ser.in_waiting
                if n:
                    buf += self.ser.read(n)
                    i = buf.find(b"\xff\x55")
                    # reponse: ff 55 idx 02 f1 f2 f3 f4 0d 0a
                    if i >= 0 and len(buf) >= i + 8 and buf[i + 3] == 0x02:
                        val = struct.unpack("<f", bytes(buf[i + 4:i + 8]))[0]
                        self._log(f"RX capteur = {val}")
                        return val
                time.sleep(0.01)
        self._log(f"RX capteur = (pas de reponse apres {retries} essais)")
        return None

    def ultrasonic(self):
        return self._read_float(DEV_ULTRASONIC, 0x03)

    def linefollower(self):
        return self._read_float(DEV_LINEFOLLOWER, 0x02)

    def wait(self, seconds):
        end = time.time() + float(seconds)
        while time.time() < end:
            self._check_stop()
            time.sleep(0.02)


class SimRobot:
    """API unifiee 'robot.*' (memes noms que le vrai mBot2) -> protocole simu.

    Vitesse en 'RPM' style mBot2 (~0..100) convertie en valeur moteur simu.
    forward(s)      : avance en continu
    forward(s, t)   : avance pendant t secondes puis stop  (comme mbot2.forward)
    """

    SCALE = 2.0  # vitesse mBot2 -> valeur moteur simu (-255..255)

    def __init__(self, m):
        self.m = m

    def _v(self, s):
        return max(-255, min(255, int(s * self.SCALE)))

    def forward(self, s, t=None):
        self.m.forward(self._v(s))
        if t is not None:
            self.m.wait(t)
            self.m.stop()

    def backward(self, s, t=None):
        self.m.backward(self._v(s))
        if t is not None:
            self.m.wait(t)
            self.m.stop()

    def turn_left(self, s, t=None):
        self.m.left(self._v(s))
        if t is not None:
            self.m.wait(t)
            self.m.stop()

    def turn_right(self, s, t=None):
        self.m.right(self._v(s))
        if t is not None:
            self.m.wait(t)
            self.m.stop()

    def stop(self):
        self.m.stop()

    def distance(self):
        return self.m.ultrasonic()

    def wait(self, t):
        self.m.wait(t)


# ===========================================================================
#  COUCHE DE CONVERSION  mbot2 / cyberpi / mbuild  ->  simulation legacy
#  Permet d'ecrire du code mBot2 NATIF qui (1) s'emule dans la simu et
#  (2) s'uploade tel quel sur le vrai robot.
# ===========================================================================
class _Noop:
    def __getattr__(self, n):
        return _Noop()
    def __call__(self, *a, **k):
        return None


class _Mbot2Sim:
    """Emule la lib mbot2 (vitesses en RPM) en pilotant le protocole legacy."""
    SCALE = 2.0  # RPM mBot2 -> valeur moteur simu

    def __init__(self, m, log):
        self.m = m
        self._log = log

    def _v(self, s):
        return max(-255, min(255, int(s * self.SCALE)))

    def drive_speed(self, left, right):
        # vrai mBot2 : gauche & droite positifs = avance ; simu : joystick(-L, R)
        self.m.joystick(-self._v(left), self._v(right))

    def drive_power(self, left, right):
        self.drive_speed(left, right)

    def _move(self, l, r, t):
        self.drive_speed(l, r)
        if t is not None:
            self.m.wait(t)
            self.EM_stop()

    def forward(self, speed, t=None):
        self._log(f"mbot2.forward({speed}, {t})"); self._move(speed, speed, t)

    def backward(self, speed, t=None):
        self._log(f"mbot2.backward({speed}, {t})"); self._move(-speed, -speed, t)

    def turn_left(self, speed, t=None):
        self._log(f"mbot2.turn_left({speed}, {t})"); self._move(-speed, speed, t)

    def turn_right(self, speed, t=None):
        self._log(f"mbot2.turn_right({speed}, {t})"); self._move(speed, -speed, t)

    def turn(self, angle):
        self._log(f"mbot2.turn({angle}) [approx simu]")
        s = 50
        self.drive_speed(s, -s) if angle >= 0 else self.drive_speed(-s, s)
        self.m.wait(abs(angle) / 90.0 * 0.8)
        self.EM_stop()

    def straight(self, distance):
        self._log(f"mbot2.straight({distance}) [approx simu]")
        s = 50 if distance >= 0 else -50
        self.drive_speed(s, s)
        self.m.wait(abs(distance) / 20.0)
        self.EM_stop()

    def EM_stop(self, which="ALL"):
        self.m.stop()

    def __getattr__(self, name):
        # toute autre fonction mbot2 non simulee -> no-op signale
        def _f(*a, **k):
            self._log(f"[mbot2.{name} non simule]")
        return _f


class _Disp:
    def __init__(self, log): self._log = log
    def show_label(self, text, *a, **k): self._log(f"[ecran] {text}")
    def __getattr__(self, n): return _Noop()


class _Led:
    def __init__(self, log): self._log = log
    def on(self, r=0, g=0, b=0, *a, **k): self._log(f"[LED] {r},{g},{b}")
    def off(self, *a, **k): self._log("[LED] off")
    def __getattr__(self, n): return _Noop()


class _Ctrl:
    def __init__(self, log): self._log = log
    def is_press(self, btn, *a, **k):
        self._log(f"[bouton {btn}] simu -> True")
        return True
    def __getattr__(self, n): return _Noop()


class _CyberPiSim:
    def __init__(self, log):
        self.display = _Disp(log)
        self.led = _Led(log)
        self.controller = _Ctrl(log)
    def __getattr__(self, n): return _Noop()


class _Ultra:
    def __init__(self, m): self.m = m
    def get(self, index=1, *a, **k): return self.m.ultrasonic()


class _MbuildSim:
    def __init__(self, m, log):
        self.ultrasonic2 = _Ultra(m)
    def __getattr__(self, n): return _Noop()


DEFAULT_CODE = """\
# Code mBot2 NATIF : il s'EMULE ici (simu) et s'UPLOADE tel quel sur le robot.
import mbot2, time

mbot2.forward(50, 2)        # avance a 50 RPM pendant 2 s
mbot2.turn_right(50, 1)     # tourne a droite 1 s
mbot2.backward(50, 1)       # recule 1 s
mbot2.EM_stop("ALL")        # arret

# import mbuild
# print(mbuild.ultrasonic2.get(1))   # distance ultrason en cm
"""


class App:
    def __init__(self, root):
        self.root = root
        self.ser = None
        self.stop_event = threading.Event()
        self.worker = None
        root.title("miniBlock - mBot live")
        root.geometry("900x620")

        mono = font.Font(family="Consolas", size=11)

        # --- Barre du haut : port + baud + boutons ---
        top = ttk.Frame(root, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Port COM:").pack(side="left")
        self.port_var = tk.StringVar()
        self.port_cb = ttk.Combobox(top, textvariable=self.port_var, width=14)
        self.port_cb.pack(side="left", padx=4)
        ttk.Button(top, text="Rafraichir", command=self.refresh_ports).pack(side="left")

        ttk.Label(top, text="  Baud:").pack(side="left")
        self.baud_var = tk.StringVar(value="115200")
        ttk.Combobox(top, textvariable=self.baud_var, width=8,
                     values=["115200", "57600", "9600"]).pack(side="left", padx=4)

        self.run_btn = ttk.Button(top, text="▶ RUN (live)", command=self.run_code)
        self.run_btn.pack(side="left", padx=(16, 4))
        self.stop_btn = ttk.Button(top, text="■ STOP", command=self.stop_code,
                                   state="disabled")
        self.stop_btn.pack(side="left")
        ttk.Button(top, text="▶ Robot (direct)", command=self.run_on_robot).pack(
            side="left", padx=(16, 0))
        ttk.Button(top, text="→ Robot (mBlock)", command=self.to_robot).pack(
            side="left", padx=(4, 0))
        ttk.Button(top, text="Vider logs", command=self.clear_logs).pack(side="right")

        # --- Cible (info) ---
        info = ttk.Frame(root, padding=(8, 0))
        info.pack(fill="x")
        ttk.Label(info, foreground="#888",
                  text="Simulation: choisis COM5 (CoppeliaSim ecoute sur COM6, Play actif). "
                       "Vrai robot: choisis le port USB/BT du mBot.").pack(side="left")

        # --- Zone code + logs ---
        paned = ttk.Panedwindow(root, orient="vertical")
        paned.pack(fill="both", expand=True, padx=8, pady=8)

        code_frame = ttk.Labelframe(paned, text="Code Python")
        self.code = tk.Text(code_frame, font=mono, wrap="none", undo=True,
                            bg="#1e1e1e", fg="#dcdcdc", insertbackground="white")
        self.code.pack(fill="both", expand=True)
        self.code.insert("1.0", DEFAULT_CODE)
        paned.add(code_frame, weight=3)

        log_frame = ttk.Labelframe(paned, text="Logs")
        self.logs = tk.Text(log_frame, font=mono, height=10, state="disabled",
                            bg="#101010", fg="#9cdcfe")
        self.logs.pack(fill="both", expand=True)
        paned.add(log_frame, weight=2)

        self.refresh_ports()

    # --- ports ---
    def refresh_ports(self):
        ports = []
        for p in serial.tools.list_ports.comports():
            ports.append(p.device)
        # com0com peut manquer dans la liste standard -> on lit aussi le registre
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r"HARDWARE\DEVICEMAP\SERIALCOMM")
            i = 0
            while True:
                try:
                    _, val, _ = winreg.EnumValue(k, i)
                    if val not in ports:
                        ports.append(val)
                    i += 1
                except OSError:
                    break
        except Exception:
            pass
        ports = sorted(set(ports), key=lambda s: (len(s), s))
        self.port_cb["values"] = ports
        if ports and not self.port_var.get():
            # prefere COM5 (simulation) si present
            self.port_var.set("COM5" if "COM5" in ports else ports[0])
        self.log(f"Ports detectes: {', '.join(ports) if ports else '(aucun)'}")

    # --- logs ---
    def log(self, msg):
        self.root.after(0, self._append, str(msg))

    def _append(self, msg):
        self.logs.configure(state="normal")
        self.logs.insert("end", time.strftime("%H:%M:%S ") + msg + "\n")
        self.logs.see("end")
        self.logs.configure(state="disabled")

    def clear_logs(self):
        self.logs.configure(state="normal")
        self.logs.delete("1.0", "end")
        self.logs.configure(state="disabled")

    # --- run / stop ---
    def run_code(self):
        if self.worker and self.worker.is_alive():
            return
        port = self.port_var.get().strip()
        if not port:
            self.log("[X] Choisis un port COM.")
            return
        try:
            baud = int(self.baud_var.get())
        except ValueError:
            baud = 115200
        try:
            self.ser = serial.Serial(port, baud, timeout=1)
        except serial.SerialException as e:
            if "Access is denied" in str(e):
                self.log(f"[X] {port} occupe (mBlock ou un autre programme le tient). "
                         f"Deconnecte-le.")
            else:
                self.log(f"[X] Ouverture {port} impossible: {e}")
            return

        self.stop_event.clear()
        code = self.code.get("1.0", "end")
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.log(f"=== RUN sur {port} @ {baud} ===")
        self.worker = threading.Thread(target=self._exec, args=(code,), daemon=True)
        self.worker.start()

    def _exec(self, code):
        mbot = MBot(self.ser, self.log, self.stop_event)

        def user_print(*a, **k):
            self.log(" ".join(str(x) for x in a))

        robot = SimRobot(mbot)
        # couche mbot2/cyberpi/mbuild -> simu, enregistree pour 'import mbot2'
        m2 = _Mbot2Sim(mbot, self.log)
        cyberpi = _CyberPiSim(self.log)
        mbuild = _MbuildSim(mbot, self.log)
        sys.modules["mbot2"] = m2
        sys.modules["cyberpi"] = cyberpi
        sys.modules["mbuild"] = mbuild
        env = {"mbot": mbot, "robot": robot, "mbot2": m2,
               "cyberpi": cyberpi, "mbuild": mbuild, "time": time,
               "print": user_print, "log": user_print}
        try:
            exec(compile(code, "<miniBlock>", "exec"), env)
            self.log("=== Termine ===")
        except StopExecution:
            self.log("=== STOP (interrompu) ===")
        except Exception as e:
            import traceback
            self.log("[ERREUR] " + "".join(
                traceback.format_exception_only(type(e), e)).strip())
        finally:
            for _m in ("mbot2", "cyberpi", "mbuild"):
                sys.modules.pop(_m, None)
            try:
                mbot.joystick(0, 0)  # securite: arret moteurs
            except Exception:
                pass
            try:
                self.ser.close()
            except Exception:
                pass
            self.root.after(0, self._on_done)

    def _on_done(self):
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")

    def stop_code(self):
        self.stop_event.set()
        self.log("Arret demande...")

    ROBOT_PORT = "COM3"

    def run_on_robot(self):
        """Execute le code directement sur le mBot2 via le protocole F3..F4 (sans mBlock)."""
        if getattr(self, "_robot_busy", False):
            return
        code = self.code.get("1.0", "end")

        def worker():
            self._robot_busy = True
            self.log(f"=== RUN SUR ROBOT (direct, {self.ROBOT_PORT}) ===")
            try:
                import os
                import sys as _sys
                _sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import protocol
            except Exception as e:
                self.log(f"[X] protocol.py introuvable: {e}")
                self._robot_busy = False
                return
            try:
                ser = serial.Serial(self.ROBOT_PORT, 115200, timeout=1)
            except serial.SerialException as e:
                self.log(f"[X] {self.ROBOT_PORT}: {e} (robot branche ? mBlock deconnecte ?)")
                self._robot_busy = False
                return
            try:
                protocol.run_program(ser, code, log=self.log)
            except Exception as e:
                self.log(f"[X] erreur upload robot: {e}")
            finally:
                try:
                    ser.close()
                except Exception:
                    pass
                self._robot_busy = False

        threading.Thread(target=worker, daemon=True).start()

    MBLOCK_EXE = r"C:\Users\Public\Programs\mblock\mBlock.exe"

    def to_robot(self):
        """Copie le code portable dans le presse-papier et ouvre mBlock pour upload."""
        code = self.code.get("1.0", "end")
        self.root.clipboard_clear()
        self.root.clipboard_append(code)
        self.root.update()
        self.log("=== VERS LE ROBOT ===")
        self.log("Code copie dans le presse-papier.")
        self.log("Dans mBlock : appareil CyberPi/mBot2 -> mode Python ->")
        self.log("  colle (Ctrl+V) -> Televerser. (le robot doit etre sur COM3)")
        import os
        import subprocess
        if os.path.exists(self.MBLOCK_EXE):
            try:
                subprocess.Popen([self.MBLOCK_EXE])
                self.log("mBlock lance.")
            except Exception as e:
                self.log(f"Lancement mBlock impossible: {e}")
        else:
            self.log("mBlock introuvable - ouvre-le manuellement.")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
