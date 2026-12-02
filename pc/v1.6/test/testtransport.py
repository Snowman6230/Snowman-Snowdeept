# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Transportgrense og stillståande maskin i trakka område og prep-tid (v1.6.184).

Køyr frå pc/v1.6:  python3 test/testtransport.py   → venta «ALT OK».
Ei økt mot nord, 1 posisjon i sekundet, 5 m fresbreidd:
  A) 20 s i 3 m/s · B) stopp i 120 s, første punkt etter stoppet 8 m vidare · C) 20 s i 3 m/s · D) 10 s i 45 km/t · E) 10 s i 60 km/t.
Med transportgrense 49 km/t skal A–D vere preparert (heilt spor også over stoppet), E transport.
Med 40 km/t skal D òg vere transport. Prep-tida skal ikkje telje pausen på 120 s.
"""
import json
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import drivstoff as DS
import trasear as TR

feil = []


def sjekk(namn, ok, info=""):
    print(("OK   " if ok else "FEIL ") + namn + (f" – {info}" if info else ""))
    if not ok:
        feil.append(namn)


lat0, lon0 = 62.39, 6.58
ML = 111320.0
pts, t, y = [], 1_800_000_000.0, 0.0


def add(dy, dt):
    global t, y
    t += dt
    y += dy
    pts.append({"lat": lat0 + y / ML, "lng": lon0, "t": int(t * 1000), "depth": 0.8})


add(0, 0)
for _ in range(20):
    add(3, 1)            # A
stopp_y = y
add(8, 120)              # B: stod 120 s – første punkt etter stoppet er 8 m unna
for _ in range(20):
    add(3, 1)            # C
d_start = y
for _ in range(10):
    add(12.5, 1)         # D: 45 km/t
d_slutt = y
for _ in range(10):
    add(16.67, 1)        # E: 60 km/t

with tempfile.TemporaryDirectory() as td:
    sd = os.path.join(td, "okter")
    os.makedirs(sd)
    with open(os.path.join(sd, "drive-1.json"), "w", encoding="utf-8") as f:
        json.dump({"id": "drive-1", "width": 5.0, "points": pts}, f)
    T = TR.Trasear(os.path.join(td, "trasear.json"), sd)
    sp = {"v": None}
    TR.set_speed_source(lambda: sp["v"])
    sjekk("standard transportgrense 49 km/t", abs(TR.transport_kmh() - 49) < 1e-9)
    c = T.coverage(since_s=0)
    W, H, cell = c["W"], c["H"], c["cell"]
    passes = np.frombuffer(__import__("base64").b64decode(c["passes"]), np.uint8).reshape(H, W)
    L = TR.Local(c["lat0"], c["lon0"])

    def dekt(ym):
        x, yy = L.xy(np.array([lat0 + ym / ML]), np.array([lon0]))
        ci = int(np.floor((x[0] - c["x0"]) / cell)); ri = int(np.floor((yy[0] - c["y0"]) / cell))
        return 0 <= ri < H and 0 <= ci < W and passes[ri, ci] > 0

    sjekk("sporet er heilt over stoppet (120 s)", all(dekt(stopp_y + k * 0.5) for k in range(0, 17)))
    sjekk("45 km/t er preparert med grensa 49", dekt((d_start + d_slutt) / 2))
    sjekk("60 km/t er transport", not dekt(d_slutt + 60))
    a49 = c["area"]
    sp["v"] = 40
    c = T.coverage(since_s=0)
    sjekk("med grensa 40 km/t blir 45 km/t transport", c["area"] < a49 - 100, f"areal {a49} → {c['area']} m²")
    sp["v"] = 49
    arr = np.array([[p["lat"], p["lng"], p["t"] / 1000.0, p["depth"]] for p in pts])
    st = DS.track_stats(arr, 5.0)
    sjekk("prep-tid tel ikkje pausen på 120 s", st["secs"] <= 51, f"{st['secs']:.0f} s")
    sjekk("transport er berre E (om lag 150 m)", 140 < st["transport"] < 170, f"{st['transport']:.0f} m")
    TR.set_speed_source(None)

print("ALT OK" if not feil else f"{len(feil)} FEIL: {feil}")
sys.exit(1 if feil else 0)
