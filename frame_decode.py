"""Decode les trames F3..F4 capturees (protocole upload CyberPi/mBot2)."""

def load(p):
    with open(p, "rb") as f:
        return f.read()

def split_frames(data):
    """Decoupe en trames delimitees par 0xF3 ... 0xF4."""
    frames = []
    i = 0
    n = len(data)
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

def ascii_of(b):
    return "".join(chr(c) if 32 <= c < 127 else "." for c in b)

def analyse(path, label):
    data = load(path)
    frames = split_frames(data)
    print(f"\n########## {label} : {len(frames)} trames ##########")
    for k, fr in enumerate(frames):
        body = fr[1:-1]  # sans F3/F4
        # hypothese: les 2 derniers octets de body = [checksum][?] ; ou 1 octet checksum
        print(f"\n--- trame #{k}  ({len(fr)} octets) ---")
        print("  raw:", fr.hex(" "))
        # tente de reperer un champ longueur 2o (LE) qui matche une zone ASCII
        # cherche la plus longue sous-chaine ASCII imprimable
        best = (0, 0)
        run_start = None
        for idx, c in enumerate(body):
            if 9 <= c < 127:
                if run_start is None:
                    run_start = idx
            else:
                if run_start is not None and idx - run_start > best[1]:
                    best = (run_start, idx - run_start)
                run_start = None
        if run_start is not None and len(body) - run_start > best[1]:
            best = (run_start, len(body) - run_start)
        if best[1] >= 4:
            s, ln = best
            payload = body[s:s + ln]
            header = body[:s]
            print(f"  header({len(header)}o): {header.hex(' ')}")
            print(f"  payload({ln}o): {ascii_of(payload)!r}")
            print(f"  apres-payload: {body[s+ln:].hex(' ')}")
            # cherche un champ = ln juste avant le payload (LE 16b)
            if s >= 2:
                le = header[-2] | (header[-1] << 8)
                print(f"  [len LE avant payload] = {le}  (payload={ln})  match={le==ln}")

for f, lbl in [("C:\\mbot-sim\\sniff_dev3_OUT.bin", "OUT host->robot"),
               ("C:\\mbot-sim\\sniff_dev3_IN.bin", "IN robot->host")]:
    analyse(f, lbl)
