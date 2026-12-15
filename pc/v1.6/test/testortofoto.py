"""v1.6.219: terrengfargar (dronefoto/ortofoto) – gjenkjenning av band og sider, høgdene urørte, plassering av fargelaget.
Krav: fargar (RGB-verdiar) kan aldri bli høgder; høgdene blir byte for byte like med og utan fargar i fila.
Køyr: python3 test/testortofoto.py"""
import json, math, shutil, sys, tempfile, time
from pathlib import Path
import numpy as np
import tifffile, imagecodecs
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import terrain as T
import ortofoto as O

feil = 0
def sjekk(namn, ok, info=""):
    global feil
    print(("OK  " if ok else "FEIL") + " " + namn + (": " + info if info else "")); feil += not ok

D = Path(tempfile.mkdtemp())
H, W = 40, 60
X0, Y0 = 375000.0, 6920000.0
def geo(res=0.5, x0=X0, y0=Y0, epsg=25832):
    return [(33550, 'd', 3, (res, res, 0.0), True), (33922, 'd', 6, (0, 0, 0, x0, y0, 0), True),
            (34735, 'H', 16, (1, 1, 0, 3, 1024, 0, 1, 1, 1025, 0, 1, 1, 3072, 0, 1, epsg), True)]
hogd = (400 + np.arange(H * W, dtype=np.float32).reshape(H, W) * 0.013).astype(np.float32)
rng = np.random.default_rng(3)
rgb = rng.integers(0, 256, (H, W, 3)).astype(np.uint8)
alfa = np.full((H, W), 255, np.uint8)

def skriv(namn, arr, **kw):
    p = D / namn
    tifffile.imwrite(p, arr, extratags=geo(), **kw)
    return p

ref = skriv("1band.tif", hogd)
g_ref, *_ = T.analyse_geotiff(ref, filename="1band.tif")
sjekk("1 band høgder (som før)", g_ref is not None and g_ref.shape == (H, W))

# 5 band Float32 pikselvis (GDAL-standard) – før v1.6.219: 60 × 5 tull utan feilmelding
f5 = np.dstack([hogd, rgb.astype(np.float32), alfa.astype(np.float32)])
g, info, err, war = T.analyse_geotiff(skriv("5c.tif", f5, planarconfig="contig"), filename="5c.tif")
sjekk("5 band pikselvis: rett form", g is not None and g.shape == (H, W), str(None if g is None else g.shape))
sjekk("5 band pikselvis: høgdene byte for byte", g is not None and np.array_equal(g, g_ref))
sjekk("5 band pikselvis: fargane kjende att (band 2–5)", info.get("farge", {}).get("band") == [1, 2, 3, 4], str(info.get("farge")))
g, info, err, war = T.analyse_geotiff(skriv("5p.tif", np.moveaxis(f5, -1, 0), planarconfig="separate"), filename="5p.tif")
sjekk("5 band planar: høgdene byte for byte", g is not None and np.array_equal(g, g_ref))

# berre fargar: aldri høgder
g, info, err, war = T.analyse_geotiff(skriv("rgb.tif", rgb, photometric="rgb"), filename="rgb.tif")
sjekk("RGB 8-bit: ingen høgder", g is None and info.get("farge") and "berre fargar" in " ".join(err), str(err))
g, info, err, war = T.analyse_geotiff(skriv("rgba_umerkt.tif", np.moveaxis(np.dstack([rgb, alfa]), -1, 0), planarconfig="separate",
                                             photometric="rgb", extrasamples=[0]), filename="x.tif")
sjekk("RGB + umerkt 4. band: alfa, ingen høgder", g is None and info["farge"]["band"] == [0, 1, 2, 3])

# to sider: høgder + fargar (GDAL APPEND_SUBDATASET)
p2 = D / "2sider.tif"
with tifffile.TiffWriter(p2) as tw:
    tw.write(hogd, extratags=geo())
    tw.write(np.dstack([rgb, alfa]), photometric="rgb", extrasamples=[2], extratags=geo())
g, info, err, war = T.analyse_geotiff(p2, filename="2sider.tif")
sjekk("to sider: høgder frå side 1, byte for byte", g is not None and np.array_equal(g, g_ref))
sjekk("to sider: fargar frå side 2", info.get("farge", {}).get("side") == 1)

# uklart: Float32 der «høgdebandet» berre har heiltal 0–255 → ingen høgder
uk = np.dstack([rgb.astype(np.float32)[..., 0], rgb.astype(np.float32)])
g, info, err, war = T.analyse_geotiff(skriv("uklar.tif", uk, planarconfig="contig"), filename="uklar.tif")
sjekk("uklar fil: ingen høgder", g is None and err, str(err)[:90])

# 8-bit gråtone: same melding som før
g, info, err, war = T.analyse_geotiff(skriv("gra.tif", rgb[..., 0]), filename="gra.tif")
sjekk("8-bit gråtone: «ser ut som eit bilete»", g is None and "8-bit" in " ".join(err))

# ---- fargelag: analyse og plassering
res = 0.03; N = 3000; x0, y0 = 384000.0, 6914000.0
EM, NM = 384041.37, 6913958.21
img = np.zeros((N, N, 3), np.uint8); img[..., 1] = 170
c, r, h = int((EM - x0) / res), int((y0 - NM) / res), int(0.4 / res)
img[r - h:r + h, c - h:c + h] = (255, 0, 0)
img[:, :200] = 0                                     # svart kant utan alfa → gjennomsiktig
po = D / "orto.tif"
tifffile.imwrite(po, img, photometric="rgb", rowsperstrip=8, compression="lzw", extratags=geo(res, x0, y0, 32632))
a = O.analyse(po)
sjekk("fargelag: analyse", a["ok"] and a["info"]["zmax"] == 20 and not a["info"]["alfa"], json.dumps({k: a["info"].get(k) for k in ("zmax", "alfa", "lagra_res")}))
sjekk("fargelag: WGS 84 gir åtvaring", any("WGS 84" in w for w in a["warnings"]))

def finn_merke(d, dN=0.0, dE=0.0):
    m = json.loads((d / "meta.json").read_text())
    lat, lon = T.utm_inverse(EM + dE, NM + dN, 32)
    z = m["zmax"]; fx, fy = O.lonlat_to_tilef(lon, lat, z)
    tx, ty = int(fx), int(fy)
    im = imagecodecs.webp_decode((d / str(z) / str(tx) / f"{ty}.webp").read_bytes())
    ys, xs = np.nonzero((im[..., 0] > 200) & (im[..., 1] < 90))
    if not len(xs):
        return None, m
    return math.hypot(xs.mean() + 0.5 - (fx - tx) * 256, ys.mean() + 0.5 - (fy - ty) * 256) * m["lagra_res"], m

d1 = D / "lag1"; d1.mkdir()
t = time.time(); O.importer(po, d1, {"namn": "test"}); t = time.time() - t
avvik, m = finn_merke(d1)
sjekk("fargelag: merket ligg rett (< 0,1 m)", avvik is not None and avvik < 0.1, f"{avvik:.3f} m" if avvik is not None else "fann ikkje merket")
sjekk("fargelag: pyramide z14–z20", m["zmin"] == 14 and m["zmax"] == 20 and (d1 / "14").is_dir(), f"{m['fliser']} fliser, {t:.1f} s")
# svart kant utan alfa er gjennomsiktig
lat, lon = T.utm_inverse(x0 + 2.0, y0 - 40.0, 32); fx, fy = O.lonlat_to_tilef(lon, lat, 20)
f = d1 / "20" / str(int(fx)) / f"{int(fy)}.webp"
kant = imagecodecs.webp_decode(f.read_bytes()) if f.exists() else None
sjekk("svart kant utan alfa blir gjennomsiktig", kant is not None and kant.shape[2] == 4 and kant[int((fy % 1) * 256), int((fx % 1) * 256), 3] == 0)
# flytt 1 m mot nord og 0,5 m mot aust
d2 = D / "lag2"; d2.mkdir()
O.importer(po, d2, {"namn": "flytt", "dN": 1.0, "dE": 0.5})
avvik2, _ = finn_merke(d2, 1.0, 0.5)
sjekk("flytt fargelaget N +1,0 / Ø +0,5 m", avvik2 is not None and avvik2 < 0.1, f"{avvik2:.3f} m" if avvik2 is not None else "-")

# fargelag frå ei fil med høgder: høgdene blir ikkje rørte, fargane blir henta frå side 2
d3 = D / "lag3"; d3.mkdir()
O.importer(p2, d3, {"namn": "frå fil med høgder"})
sjekk("fargelag frå fil med høgder", (d3 / "meta.json").exists())
g, *_ = T.analyse_geotiff(p2, filename="2sider.tif")
sjekk("høgdene i same fila framleis byte for byte", np.array_equal(g, g_ref))

# biblioteket: liste, endre, ugyldige id-ar og stiar
lib_root = D / "bib"; lib_root.mkdir()
shutil.copytree(d1, lib_root / "20261215-120000-abcdef")
(lib_root / "20261215-120000-abcdef" / "meta.json").write_text(json.dumps({**m, "id": "20261215-120000-abcdef"}))
(lib_root / "halvferdig-0123456789").mkdir()        # import som aldri vart ferdig
lib = O.OrthoLibrary(lib_root)
sjekk("halvferdig import blir rydda", not (lib_root / "halvferdig-0123456789").exists())
sjekk("liste", len(lib.listing()) == 1)
sjekk("slå av", lib.update("20261215-120000-abcdef", aktiv=False)["aktiv"] is False)
sjekk("flis finst", lib.flis("20261215-120000-abcdef", 14, *[int(v) for v in O.lonlat_to_tilef(lon, lat, 14)]) is not None)
sjekk("ugyldig id / sti blir avvist", lib.flis("../../etc", 1, 1, 1) is None and lib.flis("20261215-120000-abcdef", "1/..", 1, 1) is None)

shutil.rmtree(D, ignore_errors=True)
print("ALLE OK" if not feil else f"{feil} FEIL"); sys.exit(1 if feil else 0)
