"""Run unique avec trace -> mesure lap + carte ASCII de la piste reelle."""
import sys
import lf_harness as H


def ascii_from_trace(trace, w=56, h=28):
    xs = [t[0] for t in trace]; ys = [t[1] for t in trace]
    if not xs:
        return "(trace vide)"
    x0, x1 = min(xs), max(xs); y0, y1 = min(ys), max(ys)
    sx = (w - 1) / (x1 - x0 + 1e-9); sy = (h - 1) / (y1 - y0 + 1e-9)
    grid = [[" "] * w for _ in range(h)]
    for i, (x, y, L, R) in enumerate(trace):
        cx = int((x - x0) * sx); cy = h - 1 - int((y - y0) * sy)
        grid[cy][cx] = "o" if (L + R) / 2 < 0.45 else "."
    # depart / arrivee
    gx = int((trace[0][0] - x0) * sx); gy = h - 1 - int((trace[0][1] - y0) * sy)
    grid[gy][gx] = "S"
    ex = int((trace[-1][0] - x0) * sx); ey = h - 1 - int((trace[-1][1] - y0) * sy)
    grid[ey][ex] = "E"
    head = f"  x:[{x0:.2f},{x1:.2f}] y:[{y0:.2f},{y1:.2f}]  S=depart E=fin o=sur-ligne"
    return head + "\n" + "\n".join("".join(r) for r in grid)


if __name__ == "__main__":
    kind = sys.argv[1] if len(sys.argv) > 1 else "PD"
    kp = float(sys.argv[2]) if len(sys.argv) > 2 else 5.0
    kd = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
    base = float(sys.argv[4]) if len(sys.argv) > 4 else 5.0
    budget = float(sys.argv[5]) if len(sys.argv) > 5 else 90.0

    env = H.Env()
    ctl = H.make_controller(kind, kp=kp, kd=kd, base=base, sign=1.0)
    trace = []
    r = H.run(env, ctl, budget=budget, trace=trace)
    env.close()
    print(f"config: {kind} kp={kp} kd={kd} base={base}", flush=True)
    print("resultat:", r, flush=True)
    art = ascii_from_trace(trace)
    print(art, flush=True)
    with open("lap_map.txt", "w") as f:
        f.write(f"{kind} kp={kp} kd={kd} base={base}\n{r}\n{art}\n")
