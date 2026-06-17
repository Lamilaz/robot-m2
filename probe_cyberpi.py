import serial, time

PORT = "COM3"
for baud in (115200,):
    print(f"--- Test {PORT} @ {baud} ---")
    try:
        ser = serial.Serial(PORT, baud, timeout=1)
    except Exception as e:
        print("  open error:", e); continue
    time.sleep(0.4)
    ser.reset_input_buffer()
    # Interrompre un eventuel programme en cours et demander un prompt REPL
    ser.write(b"\r\x03\x03")   # Enter + Ctrl-C x2
    time.sleep(0.4)
    ser.write(b"\x02")          # Ctrl-B -> REPL normal (si raw)
    time.sleep(0.3)
    ser.write(b'\r\nprint("HELLO_REPL_42")\r\n')
    time.sleep(0.9)
    data = ser.read(6000)
    print("  bytes recus:", len(data))
    print("  repr:", repr(data[:800]))
    try:
        print("  texte:", data.decode("utf-8", "replace")[:800])
    except Exception:
        pass
    ser.close()
