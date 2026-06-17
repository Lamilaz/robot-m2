"""Brute-force l'algo de checksum des trames F3..F4 a partir des captures."""

def load(p):
    with open(p, "rb") as f:
        return f.read()

def split_frames(data):
    frames, i, n = [], 0, len(data)
    while i < n:
        if data[i] == 0xF3:
            j = data.find(b"\xf4", i + 1)
            if j == -1:
                break
            frames.append(data[i:j + 1])
            i = j + 1
        else:
            i += 1
    return frames

def crc16(data, poly, init, refin=False, refout=False, xorout=0):
    def rev(b, w):
        r = 0
        for _ in range(w):
            r = (r << 1) | (b & 1); b >>= 1
        return r
    crc = init
    for b in data:
        if refin: b = rev(b, 8)
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ poly) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    if refout: crc = rev(crc, 16)
    return crc ^ xorout

frames_all = []
for p in ("C:\\mbot-sim\\sniff_dev3_OUT.bin", "C:\\mbot-sim\\sniff_dev3_IN.bin"):
    frames_all += split_frames(load(p))
# garde les trames uniques, longueur >= 6
uniq = []
seen = set()
for fr in frames_all:
    if len(fr) >= 6 and fr not in seen:
        seen.add(fr); uniq.append(fr)
print(f"{len(uniq)} trames uniques analysees\n")

# ---- HYPOTHESE 1 : dernier octet avant F4 = checksum 8 bits ----
print("=== Checksum 8 bits (octet avant F4) ===")
tests8 = {
    "sum(body[2:-1])&FF":   lambda b: sum(b[2:-1]) & 0xFF,
    "sum(body[:-1])&FF":    lambda b: sum(b[:-1]) & 0xFF,
    "xor(body[2:-1])":      lambda b: __import__("functools").reduce(lambda x, y: x ^ y, b[2:-1], 0),
    "xor(body[:-1])":       lambda b: __import__("functools").reduce(lambda x, y: x ^ y, b[:-1], 0),
    "(256-sum(body[2:-1]))&FF": lambda b: (256 - sum(b[2:-1])) & 0xFF,
    "sum(body[4:-1])&FF":   lambda b: sum(b[4:-1]) & 0xFF,
}
for name, fn in tests8.items():
    ok = sum(1 for fr in uniq if fn(fr[1:-1]) == fr[-2])
    print(f"  {name:28s} : {ok}/{len(uniq)}" + ("  <-- MATCH" if ok == len(uniq) else ""))

# ---- HYPOTHESE 2 : 2 octets apres F3 = checksum/CRC 16 bits ----
print("\n=== 2 octets apres F3 (LE) vs CRC16 du reste ===")
def lead_le(fr):
    b = fr[1:-1]
    return b[0] | (b[1] << 8)
def lead_be(fr):
    b = fr[1:-1]
    return (b[0] << 8) | b[1]
crc_variants = {
    "MODBUS":    dict(poly=0x8005, init=0xFFFF, refin=True, refout=True),
    "CCITT-F":   dict(poly=0x1021, init=0xFFFF),
    "XMODEM":    dict(poly=0x1021, init=0x0000),
    "CCITT-0":   dict(poly=0x1021, init=0x0000),
    "IBM/ARC":   dict(poly=0x8005, init=0x0000, refin=True, refout=True),
}
for cname, cfg in crc_variants.items():
    for payload_name, payload in (("body[2:]", lambda b: b[2:]), ("body[2:-1]", lambda b: b[2:-1])):
        for lead_name, lead in (("LE", lead_le), ("BE", lead_be)):
            ok = 0
            for fr in uniq:
                body = fr[1:-1]
                c = crc16(payload(body), **cfg)
                if c == lead(fr):
                    ok += 1
            if ok >= len(uniq) - 1:
                print(f"  CRC16-{cname} {payload_name} {lead_name}: {ok}/{len(uniq)}"
                      + ("  <-- MATCH" if ok == len(uniq) else ""))

# ---- aussi: 2 octets apres F3 = simple somme 16 bits ----
print("\n=== 2 octets apres F3 vs somme 16 bits du reste ===")
for payload_name, payload in (("sum(body[2:])", lambda b: b[2:]), ("sum(body[2:-1])", lambda b: b[2:-1])):
    okLE = sum(1 for fr in uniq if (sum(payload(fr[1:-1])) & 0xFFFF) == lead_le(fr))
    print(f"  {payload_name} LE: {okLE}/{len(uniq)}" + ("  <-- MATCH" if okLE == len(uniq) else ""))

# montre quelques trames pour inspection manuelle
print("\n=== Echantillon trames (hex) ===")
for fr in uniq[:6]:
    print(" ", fr.hex(" "))
