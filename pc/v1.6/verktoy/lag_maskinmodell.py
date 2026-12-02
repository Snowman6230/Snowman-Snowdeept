# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Lagar fotomodellen av trakkemaskina til 3D (v1.6.186) frå eigaren sitt bilete med fire visingar.

Bruk:  python3 verktoy/lag_maskinmodell.py <bilete med fire visingar.png>
Skriv vendor/trakkemaskin-3d-{front,bak,venstre,hogre}.webp og vendor/trakkemaskin-3d.json.

- Visingane blir funne som samanhengande område i alfakanalen: øvst til venstre = front, øvst til høgre = bak,
  midt til venstre = venstre side (front mot venstre), nedst til høgre = høgre side (front mot høgre).
- Ankerpunkt på langs for kvar sidevising: fremste punkt (skjeret), fremste og bakaste punkt der beltet står på
  bakken, og bakaste punkt (flapsen). Dei blir knytte til MFIG i driver.html (skjer −4,25, belte ±2,3, flaps 4,45 m),
  så fotomodellen passar med kartet og fotoet ovanfrå (om lag 20 % kortare enn biletet, som fotoet ovanfrå).
- Omrisset frå høgre side: for kvar kolonne øvste punkt der minst 85 % av dei neste 40 cm er tett (rekkverk og
  slangar blir då ikkje ein kloss), og nedste punkt.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

MFIG = {"bladeFront": -4.25, "trackHalf": 2.3, "flapBack": 4.45}
H_M = 3.1          # m frå bakken til toppen av varsellysa
OUT = Path(__file__).resolve().parent.parent / "vendor"


def views(path):
    a = np.array(Image.open(path).convert("RGBA"))
    m = a[..., 3] > 40
    lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=6))
    out = {}
    for i, s in enumerate(ndimage.find_objects(lab)):
        mask = (lab == i + 1) & m
        if mask.sum() < 5000:
            continue
        rows = np.where(mask.any(1))[0]
        cols = np.where(mask.any(0))[0]
        y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
        crop = a[y0:y1, x0:x1].copy()
        crop[..., 3] = np.where(mask[y0:y1, x0:x1], crop[..., 3], 0)
        key = (y0 < a.shape[0] * 0.25, x0 < a.shape[1] * 0.4)
        name = {(True, True): "front", (True, False): "bak"}.get(key) or ("venstre" if y0 < a.shape[0] * 0.55 else "hogre")
        out[name] = crop
    assert set(out) == {"front", "bak", "venstre", "hogre"}, out.keys()
    return out


def side_meta(img, front_right):
    m = img[..., 3] > 100
    Hh, W = m.shape
    bot = np.array([np.where(m[:, x])[0][-1] if m[:, x].any() else -1 for x in range(W)])
    ground = int(bot.max())
    on = bot >= ground - 3
    lab, n = ndimage.label(on)
    best = max(range(1, n + 1), key=lambda k: (lab == k).sum())
    xs = np.where(lab == best)[0]
    t0, t1 = int(xs[0]), int(xs[-1])            # beltet på bakken
    cols = np.where(m.any(0))[0]
    e0, e1 = int(cols[0]), int(cols[-1])
    top = int(np.where(m.any(1))[0][0])
    if front_right:
        anch = [[e1, MFIG["bladeFront"]], [t1, -MFIG["trackHalf"]], [t0, MFIG["trackHalf"]], [e0, MFIG["flapBack"]]]
    else:
        anch = [[e0, MFIG["bladeFront"]], [t0, -MFIG["trackHalf"]], [t1, MFIG["trackHalf"]], [e1, MFIG["flapBack"]]]
    anch.sort(key=lambda p: p[1])
    return {"w": W, "h": Hh, "ground": ground, "top": top, "anch": anch}


def px_at(meta, z):
    a = meta["anch"]
    for (p0, z0), (p1, z1) in zip(a, a[1:]):
        if z0 <= z <= z1:
            return p0 + (p1 - p0) * (z - z0) / (z1 - z0)
    return a[0][0] if z < a[0][1] else a[-1][0]


def profile(img, meta, n=240):
    m = img[..., 3] > 100
    Hh = m.shape[0]
    ky = H_M / (meta["ground"] - meta["top"])              # meter per piksel i høgda
    run = max(4, int(round(0.4 / ky)))
    S = []
    zs = np.linspace(MFIG["bladeFront"], MFIG["flapBack"], n)
    for z in zs:
        x = int(round(px_at(meta, z)))
        x = min(max(x, 0), m.shape[1] - 1)
        c = m[:, max(0, x - 1):x + 2].any(1)
        ys = np.where(c)[0]
        if not len(ys):
            S.append(None)
            continue
        top = None
        for y in range(ys[0], ys[-1] + 1):
            seg = c[y:min(Hh, y + run)]
            if seg.mean() >= 0.85:
                top = y
                break
        if top is None:
            top = ys[0]
        S.append([round(float(z), 3), round((meta["ground"] - ys[-1]) * ky, 3), round((meta["ground"] - top) * ky, 3)])
    # Smale toppar (stolpar i rekkverket, spegelarmar) blir fjerna med ei opning (minimum, så maksimum) over 6 punkt
    # (om lag 0,2 m). Eksospipa er breiare og blir verande.
    tops = np.array([s[2] if s else np.nan for s in S])
    k = 6
    pad = np.pad(tops, k, mode="edge")
    ero = np.array([np.nanmin(pad[i:i + 2 * k // 2 + 1]) for i in range(k // 2, k // 2 + len(tops))])
    pad2 = np.pad(ero, k, mode="edge")
    opn = np.array([np.nanmax(pad2[i:i + 2 * k // 2 + 1]) for i in range(k // 2, k // 2 + len(tops))])
    for i, s in enumerate(S):
        if s is not None and np.isfinite(opn[i]):
            s[2] = round(float(max(opn[i], s[1] + 0.05)), 3)
    return S


def end_meta(img):
    m = img[..., 3] > 100
    rows = np.where(m.any(1))[0]
    cols = np.where(m.any(0))[0]
    return {"w": img.shape[1], "h": img.shape[0], "ground": int(rows[-1]), "top": int(rows[0]),
            "cx": round((cols[0] + cols[-1]) / 2, 1)}


def main(src):
    v = views(src)
    meta = {"H": H_M, "img": {}}
    for k, im in v.items():
        Image.fromarray(im).save(OUT / f"trakkemaskin-3d-{k}.webp", "WEBP", quality=88, method=6)
    meta["img"]["hogre"] = side_meta(v["hogre"], True)
    meta["img"]["venstre"] = side_meta(v["venstre"], False)
    meta["img"]["front"] = end_meta(v["front"])
    meta["img"]["bak"] = end_meta(v["bak"])
    meta["profile"] = profile(v["hogre"], meta["img"]["hogre"])
    (OUT / "trakkemaskin-3d.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(json.dumps({k: meta["img"][k] for k in meta["img"]}, indent=1))
    print("profilpunkt:", sum(1 for s in meta["profile"] if s))


if __name__ == "__main__":
    main(sys.argv[1])
