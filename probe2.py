import serial, time

PORT = "COM3"
print(f"=== Sonde REPL MicroPython sur {PORT} (robot allume) ===")

def try_open(dtr, rts, label):
    print(f"\n--- tentative {label} (dtr={dtr}, rts={rts}) ---")
    try:
        s = serial.Serial()
        s.port = PORT
        s.baudrate = 115200
        s.timeout = 1
        s.dtr = dtr
        s.rts = rts
        s.open()
    except Exception as e:
        print("  open error:", e)
        return
    time.sleep(0.3)
    s.reset_input_buffer()
    # 1) ecoute passive courte (banner eventuel)
    time.sleep(0.3)
    passive = s.read(s.in_waiting or 1)
    # 2) Ctrl-C x3 pour interrompre un programme, puis Enter
    s.write(b"\x03\x03\x03\r\n")
    time.sleep(0.4)
    # 3) Ctrl-B (sortie raw REPL si besoin)
    s.write(b"\x02")
    time.sleep(0.2)
    # 4) commande test
    s.write(b'\r\nprint("PROBE_OK_777")\r\n')
    time.sleep(0.8)
    data = passive + s.read(s.in_waiting or 1)
    print("  octets:", len(data))
    print("  repr:", repr(data[:400]))
    txt = data.decode("utf-8", "replace")
    if ">>>" in txt:
        print("  >>> PROMPT REPL DETECTE <<<")
    if "PROBE_OK_777" in txt:
        print("  >>> LE REPL EXECUTE NOS COMMANDES <<<")
    if "MicroPython" in txt:
        print("  >>> Banner MicroPython detecte <<<")
    s.close()

# sans toucher DTR/RTS (evite reset/bootloader involontaire)
try_open(False, False, "neutre")
# certains CH340/ESP32 ont besoin des lignes hautes
try_open(True, True, "dtr+rts")
