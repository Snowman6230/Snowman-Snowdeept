#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""v1.6.162: karta i PDF-rapporten skal ha mjuke linjer, ikkje trapper.

Lagar eit døgn med OPPDIKTA køyring som liknar køyreturen 30.11:
  - ein lang tur (om lag 2 km) som gjer heile området stort, så rutene i oversikta blir grove
  - ein S-sving med éi køyring i fresbreidda 6,6 m
  - ein kort strekning med snødjupne
Sjekkar:
  1 områda i PDF-en blir rekna på nytt med fine ruter (≤ 1,2 m), og arealet stemmer med lengd × fresbreidd (±15 %)
  2 PDF-en blir laga utan feil, og er ikkje urimeleg stor
  3 kanten på S-svingen er mjuk: mange mellomtonar (kantutjamning) i biletet
Bruk:  python3 test/testrapportkart.py [ut.pdf]
"""
import base64, json, math, shutil, sys, tempfile, time, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import numpy as np
import trasear as TR, drivstoff as DS, pdfrapport as PR

LAT0, LON0 = 62.3905, 6.5810
MY, MX = 111320.0, 111320.0 * math.cos(math.radians(LAT0))
ll = lambda x, y: (LAT0 + y / MY, LON0 + x / MX)


def sess(sid, t0, xy, width=6.6, speed=4.0, depth=None):
    pts, t = [], t0
    for (xa, ya), (xb, yb) in zip(xy[:-1], xy[1:]):
        n = max(1, int(math.hypot(xb - xa, yb - ya) / speed))
        for i in range(n):
            x, y = xa + (xb - xa) * i / n, ya + (yb - ya) * i / n
            la, lo = ll(x, y)
            pts.append({"lat": la, "lng": lo, "t": int(t * 1000), "speed": speed, "fix": "RTK FIX",
                        "depth": None if depth is None else depth(x, y)})
            t += 1
    return {"id": sid, "date": time.strftime("%Y-%m-%d", time.localtime(t0)), "start": int(t0 * 1000), "end": int(t * 1000),
            "machine": "Trakkemaskin 1", "width": width, "points": pts}


def s_kurve():
    out = []
    for i in range(240):
        y = 300 - i * 1.0
        x = 1500 + 90 * math.sin(i / 240 * 3 * math.pi)
        out.append((x, y))
    return out


VEGAR = [[(0, 0), (400, 60), (800, 20), (1200, 140), (1500, 300)],      # lang tur (8 km/t, ikkje transport)
         s_kurve(),
         [(2600, 900), (2680, 960), (2700, 1060)]]


def lag(tmp):
    data = tmp / "data"
    (data / "sessions").mkdir(parents=True)
    tra = TR.Trasear(data / "trasear.json", data / "sessions")
    day = time.mktime(time.strptime("2026-11-30 12:00", "%Y-%m-%d %H:%M"))
    veg = VEGAR[0]
    s1 = sess("t-1", day + 7.8 * 3600, veg, speed=2.2, depth=lambda x, y: 0.55 + 0.1 * math.sin(x / 80))
    s2 = sess("t-2", day + 8.0 * 3600, VEGAR[1], speed=2.0)
    s3 = sess("t-3", day + 8.2 * 3600, VEGAR[2], speed=2.0, depth=lambda x, y: 0.6)
    for s in (s1, s2, s3):
        (data / "sessions" / (s["id"] + ".json")).write_text(json.dumps(s), "utf-8")
    fuel = DS.Drivstoff(data / "drivstoff.json", tra)
    return fuel, "2026-11-30"


def main():
    tmp = Path(tempfile.mkdtemp())
    ok = True
    try:
        fuel, date = lag(tmp)
        grov = fuel.report(date, maps=True)["area"]
        rep = fuel.pdf_report(date)
        a = rep["area"]
        print("Grovt rutenett:", round(grov["cell"], 2), "m ·", len(a["parts"]), "område")
        fasit = sum(p["area"] for p in a["parts"])
        for g, f in zip(grov["parts"], a["parts"]):
            print(f"  område: grov {g['cell']:.2f} m {g['area']} m² → fin {f['cell']:.2f} m {f['area']} m²")
            if f["cell"] > 1.2:
                ok = False
                print("  FEIL: ikkje fine ruter, eller arealet stemmer ikkje")
        L = sum(sum(math.hypot(b[0] - a_[0], b[1] - a_[1]) for a_, b in zip(xy[:-1], xy[1:])) for xy in VEGAR)
        r = fasit / (L * 6.6)
        print(f"Areal i karta {fasit} m², lengd × fresbreidd {L * 6.6:.0f} m² ({r:.2f}×)")
        if not 0.85 <= r <= 1.15:
            ok = False
            print("FEIL: arealet i karta stemmer ikkje med køyringa")
        pdf = PR.build(rep, "Trakkemaskin 1", [0.3, 0.5, 0.8, 1.2, 1.6], note="TEST – oppdikta data")
        out = Path(sys.argv[1]) if len(sys.argv) > 1 else tmp / "rapport.pdf"
        out.write_bytes(pdf)
        print("PDF:", len(pdf) // 1024, "kB")
        if len(pdf) > 8_000_000:
            ok = False
            print("FEIL: PDF-en er for stor")
        # kantutjamning: render S-svingen åleine og tel mellomtonar på kanten
        part = max(a["parts"], key=lambda p: p["area"] if p["cell"] <= 1 else 0)
        img, _ = PR._area_rgb(part, [0.3, 0.5, 0.8, 1.2, 1.6])
        rgb, a_col, a_tr = PR._soft(img, 3)
        mid = ((a_tr > 0.05) & (a_tr < 0.95)).sum() / max((a_tr >= 0.95).sum(), 1)
        print(f"Mellomtonar på kanten: {mid:.2f} av fylt flate")
        if mid < 0.005:
            ok = False
            print("FEIL: ingen kantutjamning")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RAPPORTKART:", "OK" if ok else "FEIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
