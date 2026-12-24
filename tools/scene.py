"""Draw the home page's tissue section as SVG. Same seed, same tissue, every build."""
import math
import random

W, H = 1400, 620

# id, button label, marker shown in the fluorescence view, one line about it, lesson that covers it
CAST = [
    ("luminal", "Luminal epithelium", "KRT8", "The inner ring of a normal duct. These cells face the hollow center.", 2),
    ("myo", "Myoepithelium", "KRT14", "A thin outer layer that squeezes the duct. Losing it is a warning sign.", 2),
    ("tumor", "Tumor cells", "Pan-cytokeratin", "Crowded epithelium with large, uneven nuclei that has pushed into the stroma.", 4),
    ("tcell", "T cells", "CD3", "Small, dark and round. In H&E you can't tell one lymphocyte from another.", 8),
    ("bcell", "B cells", "CD20", "They look just like T cells until you stain them. Here they form a cluster.", 16),
    ("mac", "Macrophages", "CD68", "Large, pale and irregular. They eat debris and shape the tumor around them.", 20),
    ("fib", "Fibroblasts", "PDGFRA", "Thin spindle cells lying along the collagen fibers they make.", 28),
    ("vessel", "Blood vessel", "CD31", "A ring of flat endothelial cells, with red blood cells inside.", 34),
    ("fat", "Fat cells", "PLIN1", "Each empty-looking circle is one cell. Processing washed its fat away.", 37),
]


def f(n):
    return f"{n:.0f}" if abs(n - round(n)) < 0.05 else f"{n:.1f}"


def blob(rng, cx, cy, rx, ry, points=9, wobble=0.14, cls="", turn=0.0):
    """A closed, softly irregular outline."""
    pts = []
    for i in range(points):
        a = 2 * math.pi * i / points
        k = 1 + rng.uniform(-wobble, wobble)
        x, y = rx * k * math.cos(a), ry * k * math.sin(a)
        pts.append((cx + x * math.cos(turn) - y * math.sin(turn), cy + x * math.sin(turn) + y * math.cos(turn)))
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:] + pts[:1])]
    d = f"M{f(mid[-1][0])} {f(mid[-1][1])}"
    for p, m in zip(pts, mid):
        d += f"Q{f(p[0])} {f(p[1])} {f(m[0])} {f(m[1])}"
    return f'<path class="{cls}" d="{d}Z"/>'


def ell(x, y, rx, ry, deg, cls):
    turn = f' transform="rotate({f(deg)} {f(x)} {f(y)})"' if rx != ry else ""
    return f'<ellipse class="{cls}" cx="{f(x)}" cy="{f(y)}" rx="{f(rx)}" ry="{f(ry)}"{turn}/>'


def flow(x, y):
    """Direction of the collagen at a point, in radians."""
    return 0.38 * math.sin(x / 210 + y / 160) + 0.12 * math.sin(y / 60)


def draw():
    rng = random.Random(11)
    g = {k: [] for k in ["fiber"] + [c[0] for c in CAST]}
    taken = []  # circles already occupied

    def free(x, y, r):
        return all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in taken)

    # Collagen
    for _ in range(150):
        x, y = rng.uniform(-80, W), rng.uniform(-10, H + 10)
        d = f"M{f(x)} {f(y)}"
        for _ in range(rng.randint(5, 9)):
            a = flow(x, y)
            nx, ny = x + 34 * math.cos(a), y + 34 * math.sin(a)
            d += f"L{f(nx)} {f(ny)}"
            x, y = nx, ny
        g["fiber"].append(f'<path class="{rng.choice(["fa", "fb"])}" d="{d}" stroke-width="{rng.randint(2, 9)}"/>')

    # A normal duct
    cx, cy, n = 285, 315, 34
    taken.append((cx, cy, 208))
    g["myo"].append(f'<circle class="bm" cx="{cx}" cy="{cy}" r="194"/><circle class="myocy" cx="{cx}" cy="{cy}" r="184"/>')
    for i in range(26):
        a = 2 * math.pi * i / 26 + rng.uniform(-.04, .04)
        g["myo"].append(ell(cx + 183 * math.cos(a), cy + 183 * math.sin(a), 13, 4.4, math.degrees(a) + 90, "nu"))
    inner = [88 + rng.uniform(-9, 9) for _ in range(n)]
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r0, r1 = inner[i], inner[(i + 1) % n]
        p = [(172, a), (172, b), (r1, b), (min(r0, r1) - 7, (a + b) / 2), (r0, a)]
        q = [(cx + r * math.cos(t), cy + r * math.sin(t)) for r, t in p]
        g["luminal"].append(
            f'<path class="cy" d="M{f(q[0][0])} {f(q[0][1])}L{f(q[1][0])} {f(q[1][1])}L{f(q[2][0])} {f(q[2][1])}'
            f'Q{f(q[3][0])} {f(q[3][1])} {f(q[4][0])} {f(q[4][1])}Z"/>')
        m, r = (a + b) / 2, rng.uniform(136, 150)
        g["luminal"].append(ell(cx + r * math.cos(m), cy + r * math.sin(m), 15, 9.5, math.degrees(m), "nu"))
    g["luminal"].insert(0, f'<circle class="lumen" cx="{cx}" cy="{cy}" r="174"/>')

    # Fat, lower right
    for _ in range(900):
        x, y, r = rng.uniform(1090, 1440), rng.uniform(400, 670), rng.uniform(34, 58)
        if y > 860 - 0.33 * x and free(x, y, r - 1):
            taken.append((x, y, r))
            a = rng.uniform(0, 6.3)
            g["fat"].append(blob(rng, x, y, r, r, 10, .035, "fatcell"))
            g["fat"].append(ell(x + (r - 5) * math.cos(a), y + (r - 5) * math.sin(a), 9, 3.2, math.degrees(a) + 90, "nu"))

    # A vessel
    vx, vy, rx, ry, tilt = 655, 125, 104, 60, -14
    taken += [(vx - 50, vy + 14, 72), (vx + 50, vy - 12, 72), (vx, vy, 74)]
    vessel = [ell(vx, vy, rx, ry, tilt, "wall"), ell(vx, vy, rx - 11, ry - 11, tilt, "plasma")]
    t = math.radians(tilt)
    place = lambda a, k: (vx + (rx - k) * math.cos(a) * math.cos(t) - (ry - k) * math.sin(a) * math.sin(t),
                          vy + (rx - k) * math.cos(a) * math.sin(t) + (ry - k) * math.sin(a) * math.cos(t))
    cells = []
    for _ in range(900):
        a, k = rng.uniform(0, 6.3), math.sqrt(rng.random())
        x, y = vx + (rx - 24) * k * math.cos(a), vy + (ry - 24) * k * math.sin(a) - 0.24 * (rx - 24) * k * math.cos(a)
        if all((x - p) ** 2 + (y - q) ** 2 > 330 for p, q in cells):
            cells.append((x, y))
            vessel.append(f'<circle class="rbc" cx="{f(x)}" cy="{f(y)}" r="8.6"/><circle class="rbc2" cx="{f(x)}" cy="{f(y)}" r="3.4"/>')
    for i in range(13):
        a = 2 * math.pi * i / 13
        x, y = place(a, 6)
        slope = math.degrees(math.atan2((ry - 6) * math.cos(a), -(rx - 6) * math.sin(a))) + tilt
        vessel.append(ell(x, y, 12, 4, slope, "nu"))
    g["vessel"] = vessel

    # Tumor nests: packed, uneven cells
    nests = [(955, 330, 205, 158), (1235, 165, 92, 66), (705, 505, 78, 52), (1300, 330, 50, 38), (1120, 545, 60, 42), (860, 82, 56, 36)]
    for nx, ny, nrx, nry in nests:
        g["tumor"].append(blob(rng, nx, ny, nrx, nry, 13, .1, "cy"))
        for step in (-0.6, 0, 0.6):
            taken.append((nx + step * nrx, ny, nry * (0.98 if step == 0 else .84)))
        spots = []
        for _ in range(2600):
            a, k = rng.uniform(0, 6.3), math.sqrt(rng.random()) * .87
            x, y, r = nx + nrx * k * math.cos(a), ny + nry * k * math.sin(a), rng.uniform(9, 16)
            if all((x - p) ** 2 + (y - q) ** 2 > (r + s + 3.5) ** 2 for p, q, s in spots):
                spots.append((x, y, r))
                g["tumor"].append(blob(rng, x, y, r, r * rng.uniform(.68, .95), 7, .16, "nu", rng.uniform(0, 3)))
                if r > 12.5:
                    g["tumor"].append(f'<circle class="nucleolus" cx="{f(x + 2)}" cy="{f(y - 2)}" r="2.6"/>')

    def scatter(kind, tries, want, where, r, paint):
        made = 0
        for _ in range(tries):
            if made == want:
                break
            x, y = where()
            if -10 < x < W + 10 and -10 < y < H + 10 and free(x, y, r):
                taken.append((x, y, r))
                g[kind].append(paint(x, y))
                made += 1

    def lymph(x, y):
        return f'<circle class="cy" cx="{f(x)}" cy="{f(y)}" r="10.5"/><circle class="nu" cx="{f(x)}" cy="{f(y)}" r="7.6"/>'

    def macro(x, y):
        a = rng.uniform(0, 3)
        return (blob(rng, x, y, 24, 18, 8, .22, "cy", a) + ell(x + 5, y + 2, 9, 6, math.degrees(a), "nu")
                + "".join(f'<circle class="vac" cx="{f(x + rng.uniform(-10, -4))}" cy="{f(y + rng.uniform(-6, 6))}" r="{f(rng.uniform(1.6, 3.2))}"/>' for _ in range(4)))

    def spindle(x, y):
        a = math.degrees(flow(x, y))
        return (f'<path class="cy" transform="translate({f(x)} {f(y)}) rotate({f(a)})" d="M-40 0Q-14 -7 0 -6Q14 -7 40 0Q14 6 0 6Q-14 6 -40 0Z"/>'
                + ell(x, y, 14, 4.2, a, "nu"))

    scatter("bcell", 1500, 34, lambda: (rng.gauss(590, 42), rng.gauss(345, 40)), 10.5, lymph)
    scatter("tcell", 1500, 26, lambda: (rng.gauss(600, 90), rng.gauss(350, 80)), 10.5, lymph)

    def margin():
        a = rng.uniform(0, 6.3)
        k = rng.uniform(1.04, 1.3)
        return 955 + 215 * k * math.cos(a), 330 + 168 * k * math.sin(a)
    scatter("tcell", 1500, 44, margin, 10.5, lymph)
    for x, y in [(870, 300), (1010, 395), (1050, 290), (925, 420), (965, 245)]:  # a few reach the tumor
        g["tcell"].append(lymph(x, y))
    scatter("mac", 1500, 15, lambda: (rng.uniform(520, 1390), rng.uniform(20, 600)), 24, macro)
    scatter("fib", 5000, 74, lambda: (rng.uniform(0, W), rng.uniform(0, H)), 19, spindle)

    order = ["fiber", "fat", "fib", "vessel", "myo", "luminal", "tumor", "mac", "bcell", "tcell"]
    body = "".join(f'<g class="{k}">{"".join(g[k])}</g>' for k in order)
    return (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Illustrated breast tissue section: '
            f'a normal duct on the left, tumor nests on the right, with a blood vessel, immune cells, fibroblasts and fat between them">'
            f'<rect class="ground" width="{W}" height="{H}"/>{body}</svg>')
