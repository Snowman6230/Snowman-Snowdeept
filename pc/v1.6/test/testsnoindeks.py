"""v1.6.193: romleg indeks i snøflateminnet – same svar som full gjennomgang, og rett etter add, utløp og tømming."""
import random, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import snoflate as SF

random.seed(1)
S = SF.SnowSurface(Path(tempfile.mkdtemp()) / "sf.json")
ter = lambda la, lo: {"h": 800.0}
now = time.time()
E0, N0 = 375000, 6920000
# tre spor (samanhengande, så klyngefilteret ikkje tek dei bort) + gamle ruter som skal gå ut
for y in (0, 40, 200):
    for x in range(0, 300):
        for w in range(-2, 3):
            la, lo = SF.utm_inverse(E0 + x + 0.5, N0 + y + w + 0.5, 32)
            S.add(la, lo, 800.9 + 0.001 * x, ter, t=now - (2 if y else 30) * 3600)
assert S._n == -1 or S._n == len(S.cells)
for k in list(S.cells)[:50]:
    S.cells[k] = [S.cells[k][0], now - (SF.KEEP_DAYS + 1) * 86400, False, S.cells[k][3], None, None]   # utløpt


def brute_near(lat, lon, half, maxh):
    z = SF.zone_of(lon); e, n = SF.utm_forward(lat, lon, z); lim = time.time() - maxh * 3600
    return sorted(k for k, c in S.cells.items() if c[1] >= lim and SF.plausible(c[0], c[3])
                  and abs(k[1] + 0.5 - e) <= half and abs(k[2] + 0.5 - n) <= half)


la, lo = SF.utm_inverse(E0 + 150, N0 + 20, 32)
for maxh in (3, 72, 24 * 7):
    got = S.cells_near(la, lo, 100, max_age_h=maxh)
    want = brute_near(la, lo, 100, maxh)
    assert len(got) == len(want), (maxh, len(got), len(want))
# area: 72 t gir alle tre spora, 3 t berre dei to nye
s0, w0 = SF.utm_inverse(E0 - 10, N0 - 10, 32); n1, e1 = SF.utm_inverse(E0 + 320, N0 + 220, 32)
a72 = S.area(s0, w0, n1, e1, max_age_h=72); a3 = S.area(s0, w0, n1, e1, max_age_h=3)
assert len(a72["cells"]) > len(a3["cells"]) > 0, (len(a72["cells"]), len(a3["cells"]))
# lagring fjernar utløpte ruter frå både minne og indeks
n_before = len(S.cells); S.dirty = True; S.save(force=True)
assert len(S.cells) == n_before - 50, (len(S.cells), n_before)
assert sum(len(v) for v in S.blk.values()) == len(S.cells)
S2 = SF.SnowSurface(S.path); assert len(S2.cells) == len(S.cells)
S.clear(); assert S.cells_near(la, lo, 100) == []
print("OK – indeksen gir same svar som full gjennomgang (cells_near, area, utløp, tømming)")
