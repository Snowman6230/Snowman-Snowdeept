"""v1.6.211: «Siste trakking» – tenesta finn den siste trakkinga før økta som går no (opphald over 3 t skil to
trakkingar), same kor lenge sidan, og minnet held på ruter i 60 døgn. Køyr: python3 test/testsisttrakking.py"""
import sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import snoflate as SF

feil = 0
def sjekk(namn, ok, info=""):
    global feil
    print(("OK  " if ok else "FEIL") + " " + namn + (": " + info if info else "")); feil += not ok

S = SF.SnowSurface(Path(tempfile.mkdtemp()) / "sf.json")
ter = lambda la, lo: {"h": 800.0}
now = time.time()
E0, N0 = 375000, 6920000
def spor(y, t0, t1, n=200):
    """eit spor på n m langs x, tida går jamt frå t0 til t1 (sekund sidan no, negative)"""
    for x in range(n):
        for w in range(-2, 3):
            la, lo = SF.utm_inverse(E0 + x + 0.5, N0 + y + w + 0.5, 32)
            S.add(la, lo, 800.9, ter, t=now + t0 + (t1 - t0) * x / n)
D = 86400; H = 3600
spor(0, -20 * D, -20 * D + 2 * H)            # gammal trakking for 20 døgn sidan
spor(100, -5 * D - 6 * H, -5 * D - 4 * H)    # trakking for 5 døgn sidan, del 1
spor(200, -5 * D - 3 * H, -5 * D)            # same natt, del 2 (opphald 1 t < 3 t)
spor(300, -0.5 * H, 0)                       # økta som går no (starta for 30 min sidan)

r = S.summary([3, 72], before=now - 0.6 * H)  # økta starta for 36 min sidan
si = r["sist"]
sjekk("siste trakking funnen", si is not None)
alder = (now - si["slutt"]) / D
sjekk("siste trakking er for 5 døgn sidan (ikkje økta no)", 4.9 < alder < 5.1, f"{alder:.2f} døgn")
sjekk("trakkinga byrja med del 1 (same natt)", 5.2 < (now - si["start"]) / D < 5.3, f"{(now - si['start']) / H:.1f} t")
sjekk("timar tilbake dekkjer heile natta", 5 * 24 + 6 <= si["h"] <= 5 * 24 + 6.2, f"{si['h']} t")
venta = 2 * 200 * 5 + 200 * 5                 # natta (2 spor) + økta no
sjekk("areal = natta + økta no, utan trakkinga for 20 døgn sidan", si["area"] == venta, f"{si['area']} m² (venta {venta})")
sjekk("72 t gir berre økta no", r["areas"]["72"] == 200 * 5, str(r["areas"]["72"]))
# utan økt: før = no → den nyaste trakkinga er økta som går no
r2 = S.summary([3], before=None)
sjekk("utan økt: siste trakking er den nyaste", (now - r2["sist"]["slutt"]) < 60, f"{now - r2['sist']['slutt']:.0f} s")
# minnet held på ruter i 60 døgn
sjekk("KEEP_DAYS 60", SF.KEEP_DAYS == 60)
S.dirty = True; S.save(force=True)
sjekk("trakkinga for 20 døgn sidan er ikkje sletta", S.summary([3])["areas"]["3"] >= 0 and sum(1 for c in S.cells.values() if c[1] < now - 19 * D) == 1000)
tom = SF.SnowSurface(Path(tempfile.mkdtemp()) / "t.json")
sjekk("tomt minne: sist = None", tom.summary([3])["sist"] is None)
print("Alle OK" if not feil else f"{feil} feil"); sys.exit(1 if feil else 0)
