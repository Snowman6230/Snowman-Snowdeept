"""v1.6.199: farta frå GGA-posisjonane (snowman_pc._motion) – i ro med støy skal ho vere 0, hopp skal ikkje gi
transportfart, og vanleg køyring skal gi rett fart. Køyr: python3 test/testfart.py"""
import math, random, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import snowman_pc as S

LAT0, LON0 = 62.36, 6.68
def pos(n, e):
    return LAT0 + n / 111320, LON0 + e / (111320 * math.cos(math.radians(LAT0)))

def kjor(punkt, fix, hz=10):
    """punkt: liste av (nord, aust) i meter, éin per GGA. Returnerer fartene (km/t)."""
    S._prev.update(hist=[], raw=[], v=0.0, h=None)
    t = [1000.0]; ut = []
    orig = S.time.time
    S.time.time = lambda: t[0]
    try:
        for n, e in punkt:
            v, _ = S._motion(*pos(n, e), fix); ut.append(v * 3.6); t[0] += 1 / hz
    finally:
        S.time.time = orig
    return ut

random.seed(1)
feil = 0
def sjekk(namn, ok, info):
    global feil
    print(("OK  " if ok else "FEIL") + " " + namn + ": " + info); feil += not ok

# 1) i ro, RTK FLOAT, støy ±0,3 m (10 Hz i 60 s)
v = kjor([(random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3)) for _ in range(600)], "RTK FLOAT")
sjekk("i ro, FLOAT-støy ±0,3 m", max(v) < 0.5, f"høgste fart {max(v):.2f} km/t")
# 2) i ro, RTK FIX, støy ±3 cm
v = kjor([(random.uniform(-0.03, 0.03), random.uniform(-0.03, 0.03)) for _ in range(600)], "RTK FIX")
sjekk("i ro, FIX-støy ±3 cm", max(v) < 0.1, f"høgste fart {max(v):.2f} km/t")
# 3) i ro med eitt hopp på 4 m i 0,1 s og tilbake (FLOAT)
p = [(0, 0)] * 50 + [(4, 0)] * 3 + [(0, 0)] * 50
v = kjor(p, "RTK FLOAT")
sjekk("hopp på 4 m", max(v) < 49, f"høgste fart {max(v):.1f} km/t (transportgrensa er 49)")
# 4) køyring 10 km/t nordover med FIX-støy
sp = 10 / 3.6
v = kjor([(i * sp / 10 + random.uniform(-0.02, 0.02), random.uniform(-0.02, 0.02)) for i in range(300)], "RTK FIX")
snitt = sum(v[100:]) / len(v[100:])
sjekk("køyring 10 km/t", abs(snitt - 10) < 0.5 and min(v[100:]) > 8, f"snitt {snitt:.2f}, lågaste {min(v[100:]):.2f} km/t")
# 5) stoppar: farta skal vere 0 innan 3 s
p = [(i * sp / 10, 0) for i in range(100)] + [(99 * sp / 10, 0)] * 40
v = kjor(p, "RTK FIX")
sjekk("stopp", v[-1] == 0 and v[100 + 30] == 0, f"fart 3 s etter stopp {v[130]:.2f} km/t")
# 6) 1, 2, 5 og 20 GGA i sekundet: rett fart
for hz in (1, 2, 5, 20):
    v = kjor([(i * sp / hz, 0) for i in range(30 * hz)], "RTK FIX", hz)
    snitt = sum(v[5 * hz:]) / len(v[5 * hz:])
    sjekk(f"køyring {hz} Hz", abs(snitt - 10) < 0.5, f"snitt {snitt:.2f} km/t")
print("Alle OK" if not feil else f"{feil} feil"); sys.exit(1 if feil else 0)
