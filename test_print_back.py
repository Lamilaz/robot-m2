import time
import protocol

ser = protocol.open_port()
time.sleep(0.6)
ser.reset_input_buffer()
ser.write(protocol.HEARTBEAT)
time.sleep(0.05)
ser.write(protocol.exec_frame('print("HELLOPROBE", 6*7)'))
ser.flush()
time.sleep(1.5)
raw = ser.read(ser.in_waiting or 1)
print("raw hex:", raw.hex(" "))
print("raw txt:", raw.decode("latin1", "replace"))
print("\n>>> 'HELLOPROBE' present dans le retour :", b"HELLOPROBE" in raw)
print(">>> '42' present :", b"42" in raw)
ser.close()
