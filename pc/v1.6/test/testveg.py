# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Veg på tvers av ein bratt bakke (v1.6.183): snødjupna ved kvar kant.

Køyr frå pc/v1.6:  python3 test/testveg.py   → venta «ALT OK».
Terrenget stig 40 % mot aust. Maskina køyrer mot nord (høgre = aust = mot fjellsida) på ein flat veg: snøflata er
vassrett 601,7 m, terrenget midt under er 600,0 m → 1,7 m snø midt, 0,5 m ved høgre kant og 2,9 m ved venstre
kant (3 m frå midten). Maskina står vassrett (IMU: roll 0).
Før v1.6.183 vart breidda lagra med hellinga til terrenget → 1,7 m over heile vegen.
"""
import math
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import skjer as SK
import snoflate as SF
import terrain as T

feil = []


def sjekk(namn, ok, info=""):
    print(("OK   " if ok else "FEIL ") + namn + (f" – {info}" if info else ""))
    if not ok:
        feil.append(namn)


with tempfile.TemporaryDirectory() as td:
    L = T.TerrainLibrary(os.path.join(td, "terreng"))
    n, res = 400, 0.5
    x0, y0 = 383000.0, 6915000.0
    c = np.arange(n) + 0.5
    E, N = np.meshgrid(x0 + c * res, y0 - c * res)
    Emid = x0 + n * res / 2
    g = (600 + 0.4 * (E - Emid)).astype(np.float32)
    d = L.root / "b"
    d.mkdir(parents=True)
    np.save(d / "grid.npy", g)
    L.layers["b"] = {"id": "b", "name": "Bakke 40 %", "type": "barmark", "res": res, "dx": res, "dy": res, "zone": 32, "x0": x0,
                     "y0": y0, "nx": n, "ny": n, "priority": 10, "active": True, "vdatum": "NN2000"}
    Nmid = y0 - n * res / 2
    la, lo = T.utm_inverse(Emid, Nmid, 32)
    sjekk("terreng midt 600,0 m", abs(L.height(la, lo)["h"] - 600.0) < 0.01)
    S = SF.SnowSurface(os.path.join(td, "sno.json"))
    surf = 601.7
    # maskina står vassrett: g = (0, 0) → sidehelling 0
    hdg = 0.0
    gE, gN = 0.0, 0.0
    hr = math.radians(hdg)
    side = gE * math.cos(hr) - gN * math.sin(hr)
    S.add_swath(la, lo, hdg, 6.0, surf, L.height, side_slope=side)

    # snødjupne i lagra ruter: overflate − terreng
    def lagra_djupne(xm):
        a, b = T.utm_inverse(Emid + xm, Nmid, 32)
        z = SF.zone_of(b)
        Ee, Nn = SF.utm_forward(a, b, z)
        k = (z, int(math.floor(Ee)), int(math.floor(Nn)))
        cell = S.cells.get(k) if hasattr(S, "cells") else None
        if cell is None:
            return None
        return cell[0] - L.height(*T.utm_inverse(math.floor(Ee) + 0.5, math.floor(Nn) + 0.5, 32))["h"]

    dh = lagra_djupne(2.6)
    dv = lagra_djupne(-2.6)
    dm = lagra_djupne(0.0)
    sjekk("lagra midt ≈ 1,7 m", dm is not None and abs(dm - 1.7) < 0.25, f"{dm}")
    sjekk("lagra høgre kant (mot fjellsida) ≈ 0,6 m", dh is not None and abs(dh - (1.7 - 0.4 * 2.6)) < 0.25, f"{dh}")
    sjekk("lagra venstre kant (mot dalsida) ≈ 2,7 m", dv is not None and abs(dv - (1.7 + 0.4 * 2.6)) < 0.25, f"{dv}")
    # utan målt helling: som før (følgjer terrenget → lik djupne)
    S2 = SF.SnowSurface(os.path.join(td, "sno2.json"))
    S2.add_swath(la, lo, hdg, 6.0, surf, L.height)
    S, S_ = S2, S
    d2h, d2v = lagra_djupne(2.6), lagra_djupne(-2.6)
    S = S_
    sjekk("utan målt helling: som før (følgjer terrenget)", d2h is not None and abs(d2h - d2v) < 0.25, f"høgre {d2h}, venstre {d2v}")
    # linja under beltet (til sporet): x + = høgre
    tv = SK.skjerlinje(L, la, lo, surf, (gE, gN), hdg, 0.0, 0.0)
    xs, ds = tv["x"], tv["d"]
    at = lambda x: ds[xs.index(x)]
    sjekk("linja: midt 1,7 m", abs(at(0.0) - 1.7) < 0.01, f"{at(0.0)}")
    sjekk("linja: +3 m (høgre, fjellsida) 0,5 m", abs(at(3.0) - 0.5) < 0.01, f"{at(3.0)}")
    sjekk("linja: −3 m (venstre, dalsida) 2,9 m", abs(at(-3.0) - 2.9) < 0.01, f"{at(-3.0)}")
    # maskina hallar med bakken (som før vegen vart laga): roll gir sidehelling 0,4 mot høgre → lik djupne
    tv2 = SK.skjerlinje(L, la, lo, surf, (0.4, 0.0), hdg, 0.0, 0.0)
    sjekk("maskina hallar med bakken: lik djupne over breidda", abs(tv2["d"][tv2["x"].index(3.0)] - tv2["d"][tv2["x"].index(-3.0)]) < 0.01)
    L.grids.clear()

print("ALT OK" if not feil else f"{len(feil)} FEIL: {feil}")
sys.exit(1 if feil else 0)
