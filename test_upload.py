import time
import protocol

ser = protocol.open_port()
time.sleep(0.6)

def show(label, code, wait=1.0):
    print(f"\n--- {label} ---")
    print("  code:", repr(code))
    resp = protocol.send_exec(ser, code, wait=wait)
    print("  reponse brute:", resp.hex(" ") if resp else "(rien)")
    txt = resp.decode("latin1", "replace")
    if "ret" in txt:
        print("  >>> ACCUSE DU ROBOT recu (ret) <<<")
    return resp

# 1) exec totalement inoffensif (un calcul)
show("Test 1 : calcul inoffensif", "x = 1 + 1")

# 2) LED verte -> confirmation VISUELLE, aucun mouvement
show("Test 2 : LED verte", "import cyberpi\ncyberpi.led.on(0, 255, 0)")
time.sleep(1)
# 3) LED eteinte
show("Test 3 : LED off", "import cyberpi\ncyberpi.led.off()")

ser.close()
print("\nTermine.")
