"""Small drawings of cells and structures, 72 by 72. Colors come from CSS classes:
c cytoplasm, n nucleus, l pale space, s line, a accent, m matrix."""
import math


def _row(n, w, one):
    return "".join(f'<g transform="translate({6 + i * w} 0)">{one}</g>' for i in range(n))


def _svg(body):
    return f'<svg class="glyph" viewBox="0 0 72 72" aria-hidden="true">{body}</svg>'


_BASE = '<path class="s" d="M4 62H68"/>'
_LYMPH = '<circle class="c" cx="36" cy="36" r="21"/><circle class="n" cx="36" cy="36" r="15.5"/>'
_HAIRS = "".join(f'<path class="s" d="M{x} 18V9"/>' for x in (3, 7, 11, 15))

_PARTS = {
    "columnar": _row(4, 15, '<rect class="c" x=".5" y="14" width="14" height="47" rx="3"/><ellipse class="n" cx="7.5" cy="46" rx="4.4" ry="8"/>') + _BASE,
    "ciliated": _row(3, 20, '<rect class="c" x=".5" y="18" width="19" height="43" rx="3"/><ellipse class="n" cx="10" cy="44" rx="5.4" ry="8"/>' + _HAIRS) + _BASE,
    "goblet": '<path class="c" d="M26 61V46Q14 36 17 14H55Q58 36 46 46V61Z"/><path class="l" d="M22 17H50Q53 33 43 40H29Q19 33 22 17Z"/><ellipse class="n" cx="36" cy="52" rx="8" ry="5"/>' + _BASE,
    "squamous": "".join(f'<path class="c" d="M{x} {y}q16 -8 32 0q-16 8 -32 0Z"/><ellipse class="n" cx="{x + 16}" cy="{y}" rx="5" ry="2.6"/>' for x, y in [(4, 16), (36, 16), (20, 27), (4, 38), (36, 38)]) + _row(4, 15, '<rect class="c" x=".5" y="47" width="14" height="14" rx="3"/><circle class="n" cx="7.5" cy="54" r="4"/>') + _BASE,
    "cuboidal": _row(3, 20, '<rect class="c" x=".5" y="41" width="19" height="20" rx="3"/><circle class="n" cx="10" cy="51" r="6"/>') + _BASE,
    "luminal": '<circle class="c" cx="36" cy="36" r="30"/><circle class="l" cx="36" cy="36" r="11"/>' + "".join(f'<g transform="rotate({a} 36 36)"><path class="s" d="M36 6V25"/><ellipse class="n" cx="36" cy="15" rx="4" ry="6" transform="rotate(20 36 36)"/></g>' for a in range(0, 360, 40)),
    "myoepithelial": '<circle class="a" cx="36" cy="36" r="31"/><circle class="c" cx="36" cy="36" r="24"/><circle class="l" cx="36" cy="36" r="10"/>' + "".join(f'<ellipse class="n" cx="36" cy="8.6" rx="7" ry="2.6" transform="rotate({a} 36 36)"/>' for a in range(0, 360, 45)),
    "basal": _row(4, 15, '<path class="c" d="M.5 61V46Q7 30 14 46V61Z"/><circle class="n" cx="7.3" cy="52" r="4.6"/>') + _BASE,
    "tumor": '<path class="c" d="M12 20Q24 4 40 9Q62 8 62 28Q70 46 54 58Q38 70 22 60Q4 54 8 38Q4 28 12 20Z"/><path class="n" d="M22 24Q32 14 45 20Q56 26 51 40Q46 54 32 50Q16 46 22 24Z"/><circle class="l" cx="40" cy="30" r="4"/><circle class="l" cx="31" cy="41" r="2.6"/>',
    "pneumocyte1": '<path class="s" d="M4 48Q36 34 68 48"/><path class="c" d="M4 44Q24 36 30 28Q36 22 42 28Q48 36 68 44Q48 40 36 40Q24 40 4 44Z"/><ellipse class="n" cx="36" cy="32" rx="8" ry="4.4"/>',
    "pneumocyte2": '<path class="c" d="M12 58V34Q14 16 36 14Q58 16 60 34V58Z"/><circle class="n" cx="36" cy="42" r="10"/>' + "".join(f'<circle class="l" cx="{x}" cy="{y}" r="3.4"/>' for x, y in [(22, 30), (32, 23), (43, 24), (52, 32), (20, 42), (52, 45)]) + '<path class="s" d="M4 60H68"/>',
    "tcell": _LYMPH + '<path class="ar" d="M36 15V5M31 4V8M41 4V8M57 36H67M15 36H5M36 57V67"/>',
    "bcell": _LYMPH + "".join(f'<path class="ar" transform="rotate({a} 36 36)" d="M36 15V9M36 9L31 3M36 9L41 3"/>' for a in (0, 72, 144, 216, 288)),
    "plasma": '<ellipse class="c" cx="36" cy="36" rx="30" ry="21"/><circle class="n" cx="24" cy="36" r="13"/>' + "".join(f'<circle class="l" cx="{x}" cy="{y}" r="2.2"/>' for x, y in [(24, 28), (31, 33), (29, 42), (19, 42), (17, 33)]) + '<ellipse class="l" cx="42" cy="36" rx="5" ry="7"/>',
    "nk": '<circle class="c" cx="36" cy="36" r="26"/><ellipse class="n" cx="30" cy="35" rx="14" ry="16"/>' + "".join(f'<circle class="ad" cx="{x}" cy="{y}" r="2.3"/>' for x, y in [(50, 26), (54, 35), (49, 44), (43, 53), (56, 42)]),
    "macrophage": '<path class="c" d="M8 30Q10 14 26 15Q36 4 48 13Q64 14 63 30Q72 42 58 50Q52 66 36 59Q18 66 14 50Q2 42 8 30Z"/><path class="n" d="M34 24Q50 20 52 33Q52 46 40 43Q36 38 34 24Z"/>' + "".join(f'<circle class="l" cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in [(20, 28, 4), (24, 42, 5), (36, 51, 3.4), (16, 38, 2.6)]),
    "dendritic": '<path class="c" d="M36 24Q38 12 32 3Q43 11 45 25Q56 20 66 9Q61 26 50 33Q60 40 70 41Q56 47 47 43Q48 56 57 67Q41 59 38 47Q28 54 20 67Q21 52 27 43Q14 45 2 39Q16 37 25 33Q18 22 7 14Q22 16 36 24Z"/><ellipse class="n" cx="37" cy="35" rx="8.6" ry="7"/>',
    "neutrophil": '<circle class="c" cx="36" cy="36" r="27"/><path class="sn" d="M24 27Q32 34 38 25T50 34T40 48T26 44"/><circle class="n" cx="24" cy="27" r="7"/><circle class="n" cx="39" cy="24" r="7"/><circle class="n" cx="50" cy="35" r="7"/><circle class="n" cx="38" cy="48" r="7"/>',
    "mast": '<ellipse class="c" cx="36" cy="36" rx="29" ry="23"/>' + "".join(f'<circle class="ad" cx="{x}" cy="{y}" r="3"/>' for x, y in [(16, 32), (19, 43), (25, 22), (28, 50), (37, 18), (39, 54), (49, 22), (50, 49), (57, 31), (57, 42), (22, 33), (51, 36)]) + '<circle class="n" cx="37" cy="36" r="9.5"/>',
    "fibroblast": '<path class="sm" d="M4 14Q24 22 40 12T68 14M4 58Q24 66 40 56T68 60"/><path class="c" d="M2 38Q22 26 36 27Q50 26 70 34Q50 46 36 46Q22 46 2 38Z"/><ellipse class="n" cx="36" cy="36.5" rx="13" ry="5.4"/>',
    "collagen": "".join(f'<path class="sm" d="M2 {y}Q20 {y - 9} 36 {y}T70 {y}"/>' for y in (14, 25, 36, 47, 58)),
    "vessel": '<circle class="a" cx="36" cy="36" r="31"/><circle class="l" cx="36" cy="36" r="25"/>' + "".join(f'<ellipse class="n" cx="36" cy="8" rx="7" ry="2.4" transform="rotate({a} 36 36)"/>' for a in range(0, 360, 60)) + "".join(f'<circle class="r" cx="{x}" cy="{y}" r="6.4"/>' for x, y in [(30, 26), (46, 31), (27, 42), (42, 47)]),
    "adipocyte": '<circle class="c" cx="36" cy="36" r="31"/><circle class="l" cx="36" cy="36" r="28"/><ellipse class="n" cx="62" cy="27" rx="3" ry="8" transform="rotate(-18 62 27)"/>',
    "muscle": "".join(f'<path class="c" d="M2 {y}Q20 {y - 9} 36 {y - 8}T70 {y}Q50 {y + 8} 36 {y + 8}T2 {y}Z"/><ellipse class="n" cx="36" cy="{y}" rx="12" ry="3"/>' for y in (16, 36, 56)),
    "nerve": '<circle class="a" cx="36" cy="36" r="31"/><circle class="l" cx="36" cy="36" r="27"/>' + "".join(f'<circle class="c" cx="{x}" cy="{y}" r="7"/><circle class="n" cx="{x}" cy="{y}" r="2.6"/>' for x, y in [(36, 20), (52, 29), (51, 46), (36, 53), (21, 45), (20, 28), (36, 36.5)]),
    "membrane": '<path class="c" d="M2 8H70V28H2Z"/><path class="a" d="M2 30H70V38H2Z"/>' + "".join(f'<path class="sm" d="M2 {y}Q20 {y - 6} 36 {y}T70 {y}"/>' for y in (47, 56, 65)),
    "cartilage": '<rect class="m" x="3" y="6" width="66" height="60" rx="14"/>' + "".join(f'<circle class="l" cx="{x}" cy="{y}" r="8.4"/><circle class="n" cx="{x}" cy="{y}" r="4"/>' for x, y in [(19, 22), (34, 25), (55, 24), (24, 47), (48, 47)]),
    "antibody": '<path class="ab" d="M36 66V36L16 10M36 36L56 10"/><path class="ab2" d="M9 17L25 36M63 17L47 36"/>',
    "receptor": '<path class="c" d="M2 38H70V52H2Z"/><path class="s" d="M2 38H70M2 52H70"/><path class="ab" d="M36 64V30M36 30L24 14M36 30L48 14"/><circle class="ad" cx="36" cy="12" r="7"/>',
    "dna": '<path class="ab" d="M20 4C20 24 52 24 52 38S20 54 20 70"/><path class="ab2" d="M52 4C52 24 20 24 20 38S52 54 52 70"/><path class="s" d="M24 13H48M30 21H42M23 34H49M24 43H48M29 53H43M23 63H49"/>',
}


def _duct(filling, gap=False):
    """A duct in cross-section: basement membrane, myoepithelial rim, then whatever grows inside."""
    rim = "".join(f'<ellipse class="n" cx="36" cy="8.4" rx="6" ry="2.2" transform="rotate({a} 36 36)"/>'
                  for a in range(0, 360, 45) if not (gap and a in (45, 90, 135)))
    ring = '<circle class="a" cx="36" cy="36" r="31"/>'
    if gap:  # the rim is lost on the right and cells spill out
        ring = '<path class="a" d="M52 9.5A31 31 0 1 0 52 62.5L48 56A24 24 0 1 1 48 16Z"/>'
    return ring + '<circle class="c" cx="36" cy="36" r="24.5"/>' + rim + filling


def _nuclei(spots, cls="n"):
    return "".join(f'<ellipse class="{cls}" cx="{x}" cy="{y}" rx="{a}" ry="{b}" transform="rotate({t} {x} {y})"/>' for x, y, a, b, t in spots)


_RING = [(36 + r * math.cos(t), 36 + r * math.sin(t)) for r, n in ((19, 11), (11, 6)) for t in (2 * math.pi * i / n for i in range(n))]
_RING = [(round(x, 1), round(y, 1)) for x, y in _RING]
_UGLY = [(24, 24, 5.5, 4, 20), (37, 20, 4.4, 6, 40), (49, 27, 6, 4.4, 70), (21, 38, 4, 6, 10), (33, 34, 6.4, 5, 30), (46, 41, 4.4, 6, 60), (29, 49, 6, 4, 15), (41, 53, 5, 4.2, 80)]
_PARTS["ducthyper"] = _duct(_nuclei([(x, y, 3 + i % 3 * .6, 2.3 + i % 2, i * 47) for i, (x, y) in enumerate(_RING)]) + '<path class="l" d="M33 34Q38 30 41 35Q40 41 35 40Q31 38 33 34Z"/>')
_PARTS["ductatypia"] = _duct(_nuclei([(x, y, 3, 3, 0) for x, y in _RING]) + "".join(f'<circle class="l" cx="{x}" cy="{y}" r="3.4"/>' for x, y in [(36, 36), (30, 21.5), (50, 35), (29, 50)]))
_PARTS["ductinsitu"] = _duct(_nuclei(_UGLY))
_PARTS["ductinvasive"] = _duct(_nuclei(_UGLY), gap=True) + '<path class="c" d="M50 22Q64 16 70 26Q72 36 66 46Q62 58 50 52Z"/>' + _nuclei([(60, 27, 5, 4, 30), (62, 40, 4.4, 5.4, 10), (55, 49, 4, 3.4, 0)])
GLYPHS = {name: _svg(body) for name, body in _PARTS.items()}
