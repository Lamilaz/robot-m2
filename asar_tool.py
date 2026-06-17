import json, struct, sys, os, re

ASAR = r"C:\Users\Public\Programs\mblock\resources\app.asar"

def load_index(path):
    f = open(path, "rb")
    assert struct.unpack("<I", f.read(4))[0] == 4
    header_size = struct.unpack("<I", f.read(4))[0]
    struct.unpack("<I", f.read(4))[0]              # json pickle len
    json_len = struct.unpack("<I", f.read(4))[0]   # json string len
    header = f.read(json_len).decode("utf-8", "replace")
    base = 8 + header_size
    return f, json.loads(header), base

def walk(node, prefix=""):
    out = []
    for name, meta in node.get("files", {}).items():
        p = prefix + "/" + name
        if "files" in meta:
            out += walk(meta, p)
        else:
            out.append((p, meta.get("size", 0), meta.get("offset")))
    return out

def read_file(f, base, offset, size):
    f.seek(base + int(offset))
    return f.read(size)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    f, idx, base = load_index(ASAR)
    files = walk(idx)

    if cmd == "list":
        pat = sys.argv[2].lower() if len(sys.argv) > 2 else ""
        for p, size, off in files:
            if pat in p.lower():
                print(f"{size:>10}  {p}")
        print(f"--- total {len(files)} fichiers ---")

    elif cmd == "grep":
        kw = sys.argv[2]
        rx = re.compile(re.escape(kw), re.I)
        hits = 0
        for p, size, off in files:
            if off is None or size > 8_000_000:
                continue
            if not p.lower().endswith((".js", ".json", ".ts", ".mjs", ".cjs")):
                continue
            try:
                data = read_file(f, base, off, size).decode("utf-8", "ignore")
            except Exception:
                continue
            n = len(rx.findall(data))
            if n:
                print(f"{n:>4} hits  {p}")
                hits += 1
        print(f"--- {hits} fichiers contiennent '{kw}' ---")

    elif cmd == "extract":
        target = sys.argv[2]
        for p, size, off in files:
            if p == target and off is not None:
                out = r"C:\mbot-sim\asar_out" + p.replace("/", "_")
                with open(out, "wb") as o:
                    o.write(read_file(f, base, off, size))
                print("ecrit:", out, size, "octets")
                break
