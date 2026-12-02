# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Snøflateminnet blir heilt også i fart (v1.6.184).

Køyr frå pc/v1.6:  python3 test/testsnofylling.py   → venta «ALT OK».
Før vart fresbreidda berre lagra der kvar posisjon kom (1 gong i sekundet). I 30 km/t (8,3 m mellom posisjonane) vart
det berre om lag 11 % av midtlinja i 3D. No blir det fylt kvar 0,5 m mellom posisjonane, men ikkje over hopp (> 30 m),
pausar (> 5 s) eller transport (over transportgrensa).
Køyrer i ei mellombels mappe (rører ikkje data/).
"""
import json
import math
import os
import shutil
import sys
import tempfile
import time

feil = []


def sjekk(namn, ok, info=""):
    print(("OK   " if ok else "FEIL ") + namn + (f" – {info}" if info else ""))
    if not ok:
        feil.append(namn)


src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
tmp = tempfile.mkdtemp()
try:
    for f in os.listdir(src):
        if f.endswith((".py", ".bin", ".gtx", ".json", ".txt")) and os.path.isfile(os.path.join(src, f)):
            shutil.copy(os.path.join(src, f), tmp)
    for dname in ("geoide", "vendor"):
        if os.path.isdir(os.path.join(src, dname)):
            shutil.copytree(os.path.join(src, dname), os.path.join(tmp, dname))
    os.chdir(tmp)
    sys.argv = ["x"]
    sys.path.insert(0, tmp)
    import numpy as np
    import snowman_pc as S
    import snoflate as SF
    import terrain as T

    L = S.TERR
    d = L.root / "f"
    d.mkdir(parents=True, exist_ok=True)
    n = 800
    np.save(d / "grid.npy", np.full((n, n), 600.0, np.float32))
    x0, y0 = 383000.0, 6915000.0
    L.layers["f"] = {"id": "f", "name": "Flat", "type": "barmark", "res": 0.5, "dx": 0.5, "dy": 0.5, "zone": 32, "x0": x0, "y0": y0,
                     "nx": n, "ny": n, "priority": 10, "active": True, "vdatum": "NN2000"}
    S.UI_CFG.parent.mkdir(parents=True, exist_ok=True)
    S.UI_CFG.write_text(json.dumps({"cfg": {"tiller": 5.0}}))
    S._TW.update(mt=-1)
    real = time.time

    def kjor(steg, dt=1.0, antal=15, brot_etter=None):
        S.SURF.cells.clear()
        S.SURFX.pop("prev", None)
        E, N0, t0 = x0 + 200, y0 - 300, real()
        for k in range(antal):
            la, lo = T.utm_inverse(E, N0 + k * steg, 32)
            S.time.time = lambda k=k: t0 + k * dt
            if brot_etter is not None and k == brot_etter:
                S.surf_upd("NO_FIX", {}, la, lo, 600.0, 0.0, None)   # ugyldig måling midt i
            S.surf_upd("OK", {"surface": 601.0}, la, lo, 600.0, 0.0, None)
        S.time.time = real
        hit = tot = 0
        for k in range(int(steg * (antal - 1))):
            la, lo = T.utm_inverse(E, N0 + k + 0.5, 32)
            Ee, Nn = SF.utm_forward(la, lo, 32)
            tot += 1
            hit += (32, int(math.floor(Ee)), int(math.floor(Nn))) in S.SURF.cells
        return hit / max(tot, 1)

    sjekk("30 km/t: heil midtlinje", kjor(8.33) == 1.0)
    sjekk("12 km/t: heil midtlinje", kjor(3.33) == 1.0)
    sjekk("60 km/t (transport): ikkje fylt", kjor(16.7) < 0.3)
    sjekk("pause 10 s: ikkje fylt", kjor(8.33, dt=10) < 0.3)
    S.SURF.cells.clear()
finally:
    S.time.time = time.time if "S" in dir() else None
    os.chdir(src)
    shutil.rmtree(tmp, ignore_errors=True)

print("ALT OK" if not feil else f"{len(feil)} FEIL: {feil}")
sys.exit(1 if feil else 0)
