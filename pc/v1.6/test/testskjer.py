"""Test av snødjupne ved skjeret og profil frå sida (v1.6.157).

Køyr frå pc/v1.6:  python3 test/testskjer.py   → venta «ALT OK».
Syntetisk bakke: 20 % stigning mot nord og 10 % mot aust, med eit søkk (−1 m) 3 m fram og 1,5 m til høgre for maskina.
Snøflata under maskina ligg 1,00 m over terrenget og i same plan som bakken.
  1 Skjer V/H utan søkk: 1,00 m på begge sider, same kva veg maskina køyrer (planet følgjer bakken).
  2 Søkket til høgre: høgre side djupare enn venstre.
  3 Kurs mot aust vs. vest: venstre og høgre byter plass.
  4 Profil: lengdesnitt og tverrsnitt med terreng, plan gjennom maskina 1,00 m over terrenget der det er flatt.
  5 Nøyaktigheit frå RTKLIB-kovarians: loddrett varians blir funnen i ECEF.
"""
import math
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import terrain as T
import skjer as S

feil = []


def sjekk(namn, ok, info=""):
    print(("OK   " if ok else "FEIL ") + namn + (f" – {info}" if info else ""))
    if not ok:
        feil.append(namn)


E0, N0 = 383000.0, 6914000.0
GE, GN = 0.10, 0.20   # dz/dE, dz/dN


def terreng(E, N, sokk=True):
    h = 800 + GE * (E - E0) + GN * (N - N0)
    if sokk:   # 1 m djupt søkk med radius ~0,8 m ved (E0 + 1,5, N0 + 3) – rett fram og til høgre ved kurs nord
        h = h - 1.0 * np.exp(-(((E - E0 - 1.5) ** 2 + (N - N0 - 3.0) ** 2) / (2 * 0.5 ** 2)))
    return h


def lag(L, sokk):
    lid = "test"
    d = L.root / lid
    d.mkdir(parents=True, exist_ok=True)
    res, n = 0.1, 1200
    x0, y0 = E0 - 60, N0 + 60
    c = np.arange(n) + 0.5
    E, N = np.meshgrid(x0 + c * res, y0 - c * res)
    g = terreng(E, N, sokk).astype(np.float64)
    np.save(d / "grid.npy", g.astype(np.float32))
    L.layers[lid] = {"id": lid, "name": "Test", "type": "barmark", "res": res, "dx": res, "dy": res, "zone": 32, "x0": x0, "y0": y0,
                     "nx": n, "ny": n, "hmin": float(g.min()), "hmax": float(g.max()), "priority": 10, "active": True, "vdatum": "NN2000"}
    L._save_meta(lid)
    L._cache = {} if hasattr(L, "_cache") else None


lat, lon = T.utm_inverse(E0, N0, 32)
surface = 800 + 1.0   # snøflata midt under maskina


def g_lokal(L, la, lo):
    """Hellinga til bakken i lokale meter (aust/nord etter lengdegraden, ikkje UTM-rutenettet – UTM er dreidd ~2° her).
    Det er same ramme som IMU-en og heights_local brukar."""
    H = L.heights_local(la, lo, [-5.0, 5.0, 0.0, 0.0], [0.0, 0.0, -5.0, 5.0])[0]
    return (float(H[1] - H[0]) / 10, float(H[3] - H[2]) / 10)

with tempfile.TemporaryDirectory() as td:
    L = T.TerrainLibrary(os.path.join(td, "flat"))
    lag(L, False)
    G = g_lokal(L, lat, lon)
    for hdg in (0, 90, 200, 315):
        lin = S.skjerlinje(L, lat, lon, surface, G, hdg, 3.0)
        v, h = S.ved(lin, -2.0), S.ved(lin, 2.0)
        sjekk(f"1 utan søkk, kurs {hdg}°: 1,00 m på begge sider", abs(v - 1.0) < 0.02 and abs(h - 1.0) < 0.02, f"V {v:.3f} H {h:.3f}")
    sjekk("1 utan kurs: ingen tal", S.skjerlinje(L, lat, lon, surface, (GE, GN), None, 3.0) is None)

with tempfile.TemporaryDirectory() as td:
    L = T.TerrainLibrary(os.path.join(td, "sokk"))
    lag(L, True)
    G = g_lokal(L, *T.utm_inverse(E0 - 20, N0 - 20, 32))   # same helling, langt frå søkket
    lin = S.skjerlinje(L, lat, lon, surface, G, 0, 3.0)
    v, h = S.ved(lin, -1.5), S.ved(lin, 1.5)
    sjekk("2 søkk til høgre (kurs nord): høgre djupare", h > v + 0.8 and abs(v - 1.0) < 0.02, f"V {v:.3f} H {h:.3f}")
    # kurs sør med skjeret 3 m fram: søkket ligg då bak – ingen skilnad
    lin = S.skjerlinje(L, lat, lon, surface, G, 180, 3.0)
    v, h = S.ved(lin, -1.5), S.ved(lin, 1.5)
    sjekk("3 kurs sør: søkket er bak maskina, begge 1,00", abs(v - 1.0) < 0.02 and abs(h - 1.0) < 0.02, f"V {v:.3f} H {h:.3f}")
    # flytt maskina slik at søkket er 3 m fram ved kurs aust (søkket til venstre når ein køyrer aust frå (E0−1.5, N0+1.5))
    la2, lo2 = T.utm_inverse(E0 - 1.5, N0 + 4.5, 32)
    s2 = 800 + GE * -1.5 + GN * 4.5 + 1.0
    lin = S.skjerlinje(L, la2, lo2, s2, G, 90, 3.0)
    v, h = S.ved(lin, -1.5), S.ved(lin, 1.5)
    sjekk("3 kurs aust: søkket (mot sør) er til høgre", h > v + 0.8, f"V {v:.3f} H {h:.3f}")
    lin = S.skjerlinje(L, *T.utm_inverse(E0 + 4.5, N0 + 1.5, 32), 800 + GE * 4.5 + GN * 1.5 + 1.0, G, 270, 3.0)
    v, h = S.ved(lin, -1.5), S.ved(lin, 1.5)
    sjekk("3 kurs vest: søkket (mot nord) er til høgre", h > v + 0.8, f"V {v:.3f} H {h:.3f}")

    pr = S.profil(L, lambda la, lo: None, lat, lon, 0, surface, G)
    la_, tv = pr["langs"], pr["tvers"]
    i0 = la_["s"].index(0.0)
    sjekk("4 lengdesnitt: 51 punkt frå −15 til +35 m", len(la_["s"]) == 51 and la_["s"][0] == -15 and la_["s"][-1] == 35)
    sjekk("4 planet 1,00 m over terrenget under maskina", abs(la_["plan"][i0] - la_["ter"][i0] - 1.0) < 0.02,
          f"{la_['plan'][i0] - la_['ter'][i0]:.3f}")
    sjekk("4 lengdesnitt stig som bakken mot nord", abs((la_["ter"][-1] - la_["ter"][0]) / 50 - G[1]) < 0.005)
    sjekk("4 tverrsnitt stig som bakken mot aust (høgre)", abs((tv["ter"][-1] - tv["ter"][0]) / 24 - G[0]) < 0.005)
    sjekk("4 planet følgjer bakken der det er flatt (20 m fram)", abs(la_["plan"][-1] - la_["ter"][-1] - 1.0) < 0.02)
    sjekk("4 utan snøflateminne: sno er tom", all(v is None for v in la_["sno"]))
    pr = S.profil(L, lambda la, lo: {"d": 0.5}, lat, lon, 0, None, None)
    sjekk("4 med snøflateminne og utan FIX: sno = terreng + 0,5, plan tomt",
          abs(pr["langs"]["sno"][0] - pr["langs"]["ter"][0] - 0.5) < 1e-6 and all(v is None for v in pr["langs"]["plan"]))

# 5 kovarians frå RTKLIB (ECEF): 1 cm horisontalt, 2 cm loddrett ved 62,4° N 6,58° Ø
import rtkmotor as RM


class Sol:
    pass


la, lo = math.radians(62.39), math.radians(6.58)
u = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
e = np.array([-math.sin(lo), math.cos(lo), 0.0])
n = np.cross(u, e)
R = np.vstack([e, n, u]).T
Q = R @ np.diag([0.01 ** 2, 0.01 ** 2, 0.02 ** 2]) @ R.T
s = Sol()
s.qr = [Q[0, 0], Q[1, 1], Q[2, 2], Q[0, 1], Q[1, 2], Q[2, 0]]
s.rr = list(6371000.0 * u)
sd = RM.RtkMotor._sd(s)
sjekk("5 RTKLIB: høgd 2,0 cm", sd and abs(sd["v"] - 0.02) < 0.001, str(sd))
sjekk("5 RTKLIB: horisontalt 1,4 cm (√2 · 1 cm)", sd and abs(sd["h"] - 0.01414) < 0.001)
sjekk("5 RTKLIB: 3D 2,4 cm", sd and abs(sd["d3"] - math.sqrt(0.0006)) < 0.001)
s.qr = [0, 0, 0, 0, 0, 0]
sjekk("5 RTKLIB: utan kovarians → None", RM.RtkMotor._sd(s) is None)

print()
print("ALT OK" if not feil else f"{len(feil)} FEIL: " + ", ".join(feil))
sys.exit(1 if feil else 0)
