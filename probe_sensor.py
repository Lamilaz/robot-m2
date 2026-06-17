"""Interroge le VRAI robot (via print) pour cartographier ses capteurs."""
import time
import protocol


def strip_frames(resp):
    out, i = bytearray(), 0
    while i < len(resp):
        if resp[i] == 0xF3:
            j = resp.find(b"\xf4", i + 1)
            if j < 0:
                break
            i = j + 1
        else:
            out.append(resp[i]); i += 1
    return bytes(out)


def query(ser, code, wait=1.3):
    resp = protocol.send_exec(ser, code, wait=wait)
    return strip_frames(resp).decode("latin1", "replace").strip()


PROBES = [
    ("eval (sanity)", "print(6*7)"),
    ("firmware/version", "import cyberpi\ntry:\n print(cyberpi.get_firmware_version())\nexcept Exception as e:\n print('na', e)"),
    ("attrs cyberpi (get*)", "import cyberpi\nprint([x for x in dir(cyberpi) if x.startswith('get')])"),
    ("PHOTORESISTANCE get_lightness", "import cyberpi\ntry:\n print('lightness=', cyberpi.get_lightness())\nexcept Exception as e:\n print('err', e)"),
    ("get_bri/ambient", "import cyberpi\nfor f in ('get_bri','get_ambient_light','get_light'):\n  try: print(f,'=',getattr(cyberpi,f)())\n  except Exception as e: print(f,'->',e)"),
    ("modules mbuild", "import mbuild\nprint([x for x in dir(mbuild) if not x.startswith('_')])"),
    ("quad_rgb present?", "import mbuild\nprint('quad=', hasattr(mbuild,'quad_rgb_sensor'))"),
    ("quad methods", "import mbuild\nprint(dir(mbuild.quad_rgb_sensor)) if hasattr(mbuild,'quad_rgb_sensor') else print('absent')"),
    ("quad grayscale 1-4", "import mbuild\ntry:\n print([mbuild.quad_rgb_sensor.get_gray(i) for i in (1,2,3,4)])\nexcept Exception as e:\n print('err', e)"),
]

if __name__ == "__main__":
    ser = protocol.open_port()
    time.sleep(0.6)
    out = []
    for label, code in PROBES:
        r = query(ser, code)
        out.append(f"=== {label} ===\n{r}")
    ser.close()
    with open(r"C:\mbot-sim\probe_results.txt", "w", encoding="utf-8") as f:
        f.write("\n\n".join(out))
    print("ecrit -> probe_results.txt")
