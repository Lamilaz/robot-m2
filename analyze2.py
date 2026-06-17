import functools

def load(p):
    with open(p, "rb") as f: return f.read()

def split_frames(data):
    frames, i, n = [], 0, len(data)
    while i < n:
        if data[i] == 0xF3:
            j = data.find(b"\xf4", i + 1)
            if j == -1: break
            frames.append(data[i:j + 1]); i = j + 1
        else: i += 1
    return frames

def fletcher16(data):
    s1 = s2 = 0
    for b in data:
        s1 = (s1 + b) % 255
        s2 = (s2 + s1) % 255
    return s1, s2  # (low-ish, high-ish)

def rev(b, w):
    r = 0
    for _ in range(w):
        r = (r << 1) | (b & 1); b >>= 1
    return r

def crc16(data, poly, init, refin=False, refout=False, xorout=0):
    crc = init
    for b in data:
        if refin: b = rev(b, 8)
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ poly) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    if refout: crc = rev(crc, 16)
    return crc ^ xorout

frames = []
seen = set()
for p in ("C:\\mbot-sim\\sniff_dev3_OUT.bin", "C:\\mbot-sim\\sniff_dev3_IN.bin"):
    for fr in split_frames(load(p)):
        if len(fr) >= 6 and fr not in seen:
            seen.add(fr); frames.append(fr)
print(f"{len(frames)} trames\n")

ranges = {
    "body[2:-1]": lambda b: b[2:-1],
    "body[2:]":   lambda b: b[2:],
    "body[2:-1]+only_after_len?": lambda b: b[2:-1],
}

# Fletcher16
print("=== Fletcher16 ===")
for rn, rf in {"body[2:-1]": lambda b: b[2:-1], "body[2:]": lambda b: b[2:]}.items():
    okA = okB = 0
    for fr in frames:
        b = fr[1:-1]
        s1, s2 = fletcher16(rf(b))
        if (b[0], b[1]) == (s1, s2): okA += 1
        if (b[0], b[1]) == (s2, s1): okB += 1
    print(f"  {rn}: (s1,s2)={okA}/{len(frames)}  (s2,s1)={okB}/{len(frames)}")

# CRC catalogue
cats = {
    "CCITT-FALSE": (0x1021,0xFFFF,False,False,0x0000),
    "XMODEM":      (0x1021,0x0000,False,False,0x0000),
    "ARC":         (0x8005,0x0000,True,True,0x0000),
    "MODBUS":      (0x8005,0xFFFF,True,True,0x0000),
    "KERMIT":      (0x1021,0x0000,True,True,0x0000),
    "USB":         (0x8005,0xFFFF,True,True,0xFFFF),
    "MAXIM":       (0x8005,0x0000,True,True,0xFFFF),
    "X25":         (0x1021,0xFFFF,True,True,0xFFFF),
    "DNP":         (0x3D65,0x0000,True,True,0xFFFF),
}
print("\n=== CRC16 catalogue (lead en LE et BE) ===")
for cn, (poly, init, ri, ro, xo) in cats.items():
    for rn, rf in {"body[2:-1]": lambda b: b[2:-1], "body[2:]": lambda b: b[2:]}.items():
        okLE = okBE = 0
        for fr in frames:
            b = fr[1:-1]
            c = crc16(rf(b), poly, init, ri, ro, xo)
            le = b[0] | (b[1] << 8); be = (b[0] << 8) | b[1]
            if c == le: okLE += 1
            if c == be: okBE += 1
        if okLE == len(frames) or okBE == len(frames):
            print(f"  CRC16-{cn} {rn}: LE={okLE} BE={okBE}  <-- MATCH")
        elif okLE >= len(frames)-1 or okBE >= len(frames)-1:
            print(f"  CRC16-{cn} {rn}: LE={okLE} BE={okBE} (presque)")

# Aussi : 2e octet = longueur ? 1er octet = sum8 ?
print("\n=== Hypotheses longueur/sum ===")
for fr in frames:
    b = fr[1:-1]
    print(f"  lead={b[0]:02x} {b[1]:02x}  len(body[2:-1])={len(b[2:-1])}  "
          f"sum8(body[2:-1])={sum(b[2:-1])&0xFF:02x}  "
          f"sum8(body[2:])={sum(b[2:])&0xFF:02x}")
