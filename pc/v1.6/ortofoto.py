# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""
SNOWMAN Snowdeep – terrengfargar (dronefoto / ortofoto) som eige lag (v1.6.219)

Fargane blir aldri lagde i høgderutenettet. Ei fil med fargar (RGB/RGBA 8 bit, eller fargeband i ei fil med høgder) blir
gjord om til ein flisepyramide i Web Mercator – same flisene som Leaflet-kartet brukar:
    data/ortofoto/<id>/{z}/{x}/{y}.webp   +   meta.json
Kartet hentar berre flisene som synest, i rett oppløysing for zoomnivået. Tenesta les berre ferdige filer under køyring.

Importen går i EIGEN PROSESS med låg prioritet (ikkje tråd i tenesta): ho kan ikkje halde Python-låsen i tenesta og
stoppe lesinga av mottakaren (sjå v1.6.218). Kjeldefila blir lesen éin gong frå topp til botn (stripe for stripe eller
flis for flis), nedskalert til eit mellombels rutenett på disk (minnekartlagt), og så skriven som fliser. Kjeldefila blir
aldri endra.

Avhengigheiter: numpy, tifffile, imagecodecs (finst alt i SNOWMAN).
"""
import json, math, os, shutil, subprocess, sys, threading, time, uuid
from pathlib import Path

try:
    import numpy as np
    import tifffile
    import imagecodecs
    AVAILABLE, IMPORT_ERROR = True, ""
except Exception as e:  # tenesta skal framleis køyre utan fargelag
    np = tifffile = imagecodecs = None
    AVAILABLE, IMPORT_ERROR = False, f"Fargelag manglar bibliotek ({e})"

import terrain as T

TILE = 256
ZMIN = 14                 # grovaste flisnivå (ca. 4,5 m per piksel ved 62° N)
ZCAP = 20                 # finaste flisnivå (ca. 7 cm per piksel ved 62° N)
MAAL_RES = 0.07           # m – finare enn dette blir ikkje lagra (meir gir berre større filer, ikkje betre bilete i maskina)
WEBP_KVAL = 82
MERC = 156543.03392804097  # m per piksel ved ekvator på nivå 0


# ---------------------------------------------------------------------------------------------- Web Mercator
def tile_res(z, lat):
    return MERC * math.cos(math.radians(lat)) / (2 ** z)


def lonlat_to_tilef(lon, lat, z):
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def tile_lat(y, z):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / 2 ** z))))


def tile_lon(x, z):
    return x / 2 ** z * 360.0 - 180.0


# ---------------------------------------------------------------------------------------------- lesing av kjelda
def _georef(tf, side):
    tags = {t.code: t.value for t in tf.pages[0].tags.values()}
    tags.update({t.code: t.value for t in tf.pages[side].tags.values()})
    sc, tie = tags.get(33550), tags.get(33922)
    if not sc or not tie:
        return None
    dx, dy = float(sc[0]), float(sc[1])
    gk = T._geokeys(tags.get(34735))
    x0 = float(tie[3]) - float(tie[0]) * dx
    y0 = float(tie[4]) + float(tie[1]) * dy
    if gk.get(1025) == 2:   # tiepunktet er midt i pikselen
        x0, y0 = x0 - dx / 2, y0 + dy / 2
    return {"x0": x0, "y0": y0, "dx": dx, "dy": dy, "epsg": gk.get(3072), "rot": 34264 in tags}


def _segs(page):
    """Segmentoppsett for ei side: (flishøgd, flisbreidd, segment per plan, flis-kolonnar, planar)."""
    H, W = T._hw(page)
    planar = page.samplesperpixel > 1 and page.planarconfig == 2
    if page.is_tiled:
        th, tw = page.tilelength, page.tilewidth
    else:
        th, tw = min(page.rowsperstrip or H, H), W
    ntx, nty = (W + tw - 1) // tw, (H + th - 1) // th
    return th, tw, ntx, nty, planar


class Lesar:
    """Les rader frå ei side, alle band, rad-band for rad-band. Kvart segment blir pakka ut éin gong."""

    def __init__(self, path, side):
        self.tf = tifffile.TiffFile(path)
        self.page = self.tf.pages[side]
        self.raw = open(path, "rb")
        self.offs, self.cnts, self.jt = self.page.dataoffsets, self.page.databytecounts, self.page.jpegtables
        self.H, self.W = T._hw(self.page)
        self.S = self.page.samplesperpixel
        self.th, self.tw, self.ntx, self.nty, self.planar = _segs(self.page)

    def close(self):
        self.raw.close()
        self.tf.close()

    def _seg(self, idx):
        off, n = int(self.offs[idx]), int(self.cnts[idx])
        if not n:
            return None
        self.raw.seek(off)
        seg, _, _ = self.page.decode(self.raw.read(n), idx, jpegtables=self.jt)
        return None if seg is None else np.asarray(seg)

    def rader(self, r0, r1):
        """Rad r0:r1, full breidd, (rader, W, S) i kjeldetypen."""
        out = np.zeros((r1 - r0, self.W, self.S), dtype=self.page.dtype)
        per = self.ntx * self.nty
        for tr in range(r0 // self.th, (r1 - 1) // self.th + 1):
            sr = tr * self.th
            for tc in range(self.ntx):
                sc = tc * self.tw
                for pl in (range(self.S) if self.planar else [None]):
                    idx = tr * self.ntx + tc + (pl * per if pl is not None else 0)
                    seg = self._seg(idx)
                    if seg is None:
                        continue
                    seg = seg.reshape(-1, self.tw, 1 if pl is not None else self.S)
                    a0, a1 = max(r0, sr), min(r1, sr + seg.shape[0])
                    b1 = min(self.W, sc + self.tw)
                    if a0 >= a1:
                        continue
                    blk = seg[a0 - sr:a1 - sr, :b1 - sc]
                    if pl is None:
                        out[a0 - r0:a1 - r0, sc:b1, :] = blk
                    else:
                        out[a0 - r0:a1 - r0, sc:b1, pl] = blk[..., 0]
        return out


def _til_rgba(blk, band, flyttal):
    """(rader, W, S) → RGBA uint8. Utan alfaband: svart (0,0,0) blir gjennomsiktig (vanleg kant i ortofoto)."""
    b = [band[0], band[1], band[2]]
    rgb = blk[..., b]
    if flyttal:
        rgb = np.clip(np.nan_to_num(rgb.astype(np.float32), nan=0), 0, 255).astype(np.uint8)
    else:
        rgb = rgb.astype(np.uint8)
    if len(band) >= 4:
        a = blk[..., band[3]]
        a = np.clip(np.nan_to_num(a.astype(np.float32), nan=0), 0, 255).astype(np.uint8) if flyttal else a.astype(np.uint8)
    else:
        a = np.where(rgb.max(axis=2) == 0, 0, 255).astype(np.uint8)
    return np.dstack([rgb, a])


# ---------------------------------------------------------------------------------------------- analyse
def analyse(path):
    """Les berre hovudet i fila: finst det fargar, kvar ligg dei, kor stort blir laget?"""
    errors, warns, info = [], [], {"fil": Path(path).name}
    if not AVAILABLE:
        return {"ok": False, "errors": [IMPORT_ERROR], "warnings": [], "info": info}
    try:
        tf = tifffile.TiffFile(path)
    except Exception as e:
        return {"ok": False, "errors": [f"Kunne ikkje lese fila som GeoTIFF: {e}"], "warnings": [], "info": info}
    with tf:
        kl = T.klassifiser_geotiff(tf)
        f = kl.get("farge")
        if not f:
            return {"ok": False, "errors": ["Fann ingen fargar (RGB) i fila. Terrengfargar må vere eit dronefoto/ortofoto med "
                                            "raud, grøn og blå (8 bit)."], "warnings": [], "info": info}
        if f.get("palett"):
            return {"ok": False, "errors": ["Fila har fargepalett (indekserte fargar). Eksporter som RGB (3 eller 4 band)."],
                    "warnings": [], "info": info}
        g = _georef(tf, f["side"])
        page = tf.pages[f["side"]]
        H, W = T._hw(page)
        if not g:
            return {"ok": False, "errors": ["Fila manglar georeferanse (pikselstorleik/plassering)."], "warnings": [], "info": info}
        if g["rot"]:
            warns.append("Fila brukar transformasjonsmatrise – rotasjon blir ignorert.")
        epsg = g["epsg"]
        zone = T.CRS_ZONE.get(epsg)
        if not zone:
            return {"ok": False, "errors": [f"Koordinatsystemet (EPSG:{epsg}) er ikkje støtta. Bruk EUREF89 UTM 32 eller 33 "
                                            "(EPSG:25832/25833) eller WGS 84 UTM 32/33."], "warnings": [], "info": info}
        if epsg in (32632, 32633, 32635):
            warns.append("Fila er merkt WGS 84. I Noreg skil WGS 84 og EUREF89 no ca. 0,9 m – men droneprogram skriv ofte "
                         "«WGS 84» også når dronen brukte norsk RTK (då er det EUREF89). Kontroller fotoet mot køyresporet, og "
                         "bruk «Flytt fargelaget» om det ligg skeivt.")
        res = g["dx"]
        lat_c, lon_c = T.utm_inverse(g["x0"] + W * res / 2, g["y0"] - H * g["dy"] / 2, zone)
        zmax = ZMIN
        while zmax < ZCAP and tile_res(zmax, lat_c) > max(res, MAAL_RES) * 1.05:
            zmax += 1
        r1 = tile_res(zmax, lat_c)
        areal = W * res * H * g["dy"] / 1e6
        mpx = areal * 1e6 / (r1 * r1) / 1e6
        info.update(side=f["side"], band=f["band"], alfa=len(f["band"]) >= 4, flyttal=bool(f.get("flyttal")),
                    epsg=epsg, crs=T.CRS_NAME.get(epsg, f"EPSG:{epsg}"), zone=zone, res=res, nx=W, ny=H,
                    area_km2=round(areal, 3), zmax=zmax, lagra_res=round(r1, 3),
                    mb=round(max(0.5, mpx * 0.12 * 1.33), 1),           # ca. 0,12 byte per piksel i WebP + pyramiden
                    lagra=page.is_tiled and "fliser" or "striper", komprimering=str(page.compression),
                    x0=g["x0"], y0=g["y0"], dx=res, dy=g["dy"],
                    outline=[list(T.utm_inverse(x, y, zone)) for x, y in ((g["x0"], g["y0"]), (g["x0"] + W * res, g["y0"]),
                             (g["x0"] + W * res, g["y0"] - H * g["dy"]), (g["x0"], g["y0"] - H * g["dy"]))])
        if res > 1.0:
            warns.append(f"Grov oppløysing ({res:g} m per piksel). Dronefoto er vanlegvis 2–10 cm.")
        if not page.is_tiled and W * H > 200e6:
            warns.append("Fila er lagra i striper utan fliser – importen må lese heile fila. Det kan ta fleire minutt. "
                         "Ligg fila på Google Disk/nett, kopier ho til lokal disk først.")
        bytes_ = Path(path).stat().st_size
        info["gb"] = round(bytes_ / 1e9, 2)
    return {"ok": True, "errors": errors, "warnings": warns, "info": info}


# ---------------------------------------------------------------------------------------------- import (eigen prosess)
def _framdrift(d, fase, gjort, totalt, **kw):
    try:
        (d / "framdrift.json").write_text(json.dumps({"fase": fase, "gjort": gjort, "totalt": totalt, "t": time.time(), **kw},
                                                     ensure_ascii=False), "utf-8")
    except Exception:
        pass


def _avbrote(d):
    return (d / "avbryt").exists()


def _sample(R, u, v):
    """Bilineær sampling av RGBA (rader, kolonnar, 4) i punkta (u = kolonne, v = rad, flyttal). Utanfor: gjennomsiktig."""
    h, w = R.shape[:2]
    u0, v0 = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    fu, fv = (u - u0)[..., None], (v - v0)[..., None]
    inn = (u0 >= 0) & (v0 >= 0) & (u0 < w - 1) & (v0 < h - 1)
    u0c, v0c = np.clip(u0, 0, w - 2), np.clip(v0, 0, h - 2)
    a = R[v0c, u0c].astype(np.float32)
    b = R[v0c, u0c + 1].astype(np.float32)
    c = R[v0c + 1, u0c].astype(np.float32)
    e = R[v0c + 1, u0c + 1].astype(np.float32)
    # premultiplisert alfa, så gjennomsiktige kantar ikkje gir svarte render
    for q in (a, b, c, e):
        q[..., :3] *= q[..., 3:4] / 255.0
    out = (a * (1 - fu) + b * fu) * (1 - fv) + (c * (1 - fu) + e * fu) * fv
    al = out[..., 3:4]
    out[..., :3] = np.where(al > 0, out[..., :3] * 255.0 / np.maximum(al, 1e-6), 0)
    out[~inn] = 0
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def _skriv_flis(d, z, x, y, rgba):
    if not rgba[..., 3].any():
        return False
    p = d / str(z) / str(x)
    p.mkdir(parents=True, exist_ok=True)
    data = rgba[..., :3] if rgba[..., 3].min() == 255 else rgba
    (p / f"{y}.webp").write_bytes(imagecodecs.webp_encode(np.ascontiguousarray(data), level=WEBP_KVAL))
    return True


def importer(src, d, param):
    """Køyrer i eigen prosess. src = kjeldefil, d = mappa til laget, param = {namn, dN, dE, ...}."""
    d = Path(d)
    t0 = time.time()
    try:
        if os.name == "nt":   # låg prioritet – tenesta og nettlesaren går føre
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
        else:
            os.nice(10)
    except Exception:
        pass
    tmp = d / "_mellombels.npy"
    try:
        a = analyse(src)
        if not a["ok"]:
            raise RuntimeError("; ".join(a["errors"]))
        inf = a["info"]
        dN, dE = float(param.get("dN") or 0), float(param.get("dE") or 0)
        zone, zmax = inf["zone"], inf["zmax"]
        x0, y0, res = inf["x0"] + dE, inf["y0"] + dN, inf["dx"]
        lat_c, lon_c = T.utm_inverse(x0 + inf["nx"] * res / 2, y0 - inf["ny"] * inf["dy"] / 2, zone)
        rz = tile_res(zmax, lat_c)
        f = max(1, int(round(rz / res)))           # nedskalering av kjelda til om lag flisoppløysinga
        r1 = res * f
        L = Lesar(src, inf["side"])
        H1, W1 = L.H // f, L.W // f
        R = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.uint8, shape=(H1, W1, 4))
        # 1) les kjelda éin gong frå topp til botn, nedskaler f × f (snitt, vekta med alfa)
        blokk = max(f, (max(L.th, 64) // f) * f)
        for r0 in range(0, H1 * f, blokk):
            if _avbrote(d):
                raise RuntimeError("Avbrote")
            r1_ = min(H1 * f, r0 + blokk)
            rgba = _til_rgba(L.rader(r0, r1_), inf["band"], inf["flyttal"])[:, :W1 * f]
            if f > 1:
                q = rgba.reshape((r1_ - r0) // f, f, W1, f, 4).astype(np.float32)
                al = q[..., 3:4]
                s = (q[..., :3] * al).sum(axis=(1, 3))
                aw = al.sum(axis=(1, 3))
                rgb = np.where(aw > 0, s / np.maximum(aw, 1e-6), 0)
                a_ = q[..., 3].mean(axis=(1, 3))
                rgba = np.dstack([rgb, a_]).round().clip(0, 255).astype(np.uint8)
            R[r0 // f:r1_ // f] = rgba
            _framdrift(d, "Les fila", r1_, H1 * f, fil=Path(src).name)
        R.flush()
        L.close()
        # 2) fliser på finaste nivå
        hj = [T.utm_inverse(x, y, zone) for x, y in ((x0, y0), (x0 + W1 * r1, y0), (x0 + W1 * r1, y0 - H1 * r1), (x0, y0 - H1 * r1))]
        lat_s, lat_n = min(h[0] for h in hj), max(h[0] for h in hj)
        lon_w, lon_e = min(h[1] for h in hj), max(h[1] for h in hj)
        tx0, ty0 = lonlat_to_tilef(lon_w, lat_n, zmax)
        tx1, ty1 = lonlat_to_tilef(lon_e, lat_s, zmax)
        tx0, ty0, tx1, ty1 = int(tx0), int(ty0), int(tx1), int(ty1)
        tot = (tx1 - tx0 + 1) * (ty1 - ty0 + 1)
        gjort, laga = 0, set()
        k = (np.arange(TILE) + 0.5) / TILE
        for ty in range(ty0, ty1 + 1):
            if _avbrote(d):
                raise RuntimeError("Avbrote")
            la_n, la_s = tile_lat(ty, zmax), tile_lat(ty + 1, zmax)
            for tx in range(tx0, tx1 + 1):
                gjort += 1
                lo_w, lo_e = tile_lon(tx, zmax), tile_lon(tx + 1, zmax)
                # UTM i dei fire hjørna, bilineært mellom (flisa er 17–70 m – feilen er under 1 mm)
                c = [T.utm_forward(la, lo, zone) for la, lo in ((la_n, lo_w), (la_n, lo_e), (la_s, lo_w), (la_s, lo_e))]
                ku, kv = np.meshgrid(k, k)
                E = (c[0][0] * (1 - ku) + c[1][0] * ku) * (1 - kv) + (c[2][0] * (1 - ku) + c[3][0] * ku) * kv
                N = (c[0][1] * (1 - ku) + c[1][1] * ku) * (1 - kv) + (c[2][1] * (1 - ku) + c[3][1] * ku) * kv
                u = (E - x0) / r1 - 0.5
                v = (y0 - N) / r1 - 0.5
                if u.max() < -1 or v.max() < -1 or u.min() > W1 or v.min() > H1:
                    continue
                cu0, cv0 = max(0, int(u.min()) - 1), max(0, int(v.min()) - 1)
                cu1, cv1 = min(W1, int(u.max()) + 3), min(H1, int(v.max()) + 3)
                if cu1 - cu0 < 2 or cv1 - cv0 < 2:
                    continue
                blk = np.asarray(R[cv0:cv1, cu0:cu1])
                if not blk[..., 3].any():
                    continue
                if _skriv_flis(d, zmax, tx, ty, _sample(blk, u - cu0, v - cv0)):
                    laga.add((tx, ty))
                if gjort % 50 == 0:
                    _framdrift(d, "Lagar kartfliser", gjort, tot)
        del R
        # 3) pyramide: kvart nivå er 2 × 2 fliser frå nivået under
        z = zmax
        alle = {zmax: laga}
        while z > ZMIN:
            if _avbrote(d):
                raise RuntimeError("Avbrote")
            foreldre = {(x // 2, y // 2) for x, y in alle[z]}
            ny = set()
            for i, (px, py) in enumerate(sorted(foreldre)):
                big = np.zeros((2 * TILE, 2 * TILE, 4), np.uint8)
                for dx_ in (0, 1):
                    for dy_ in (0, 1):
                        cx_, cy_ = 2 * px + dx_, 2 * py + dy_
                        if (cx_, cy_) in alle[z]:
                            im = imagecodecs.webp_decode((d / str(z) / str(cx_) / f"{cy_}.webp").read_bytes())
                            if im.shape[2] == 3:
                                im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
                            big[dy_ * TILE:(dy_ + 1) * TILE, dx_ * TILE:(dx_ + 1) * TILE] = im
                q = big.reshape(TILE, 2, TILE, 2, 4).astype(np.float32)
                al = q[..., 3:4]
                aw = al.sum(axis=(1, 3))
                rgb = np.where(aw > 0, (q[..., :3] * al).sum(axis=(1, 3)) / np.maximum(aw, 1e-6), 0)
                small = np.dstack([rgb, q[..., 3].mean(axis=(1, 3))]).round().clip(0, 255).astype(np.uint8)
                if _skriv_flis(d, z - 1, px, py, small):
                    ny.add((px, py))
                if i % 50 == 0:
                    _framdrift(d, f"Lagar oversiktsnivå {z - 1}", i, len(foreldre))
            z -= 1
            alle[z] = ny
        mb = sum(f_.stat().st_size for f_ in d.rglob("*.webp")) / 1e6
        meta = {"id": d.name, "namn": param.get("namn") or Path(src).stem, "kjelde": str(param.get("kjeldenamn") or Path(src).name),
                "zmin": ZMIN, "zmax": zmax, "bounds": [lat_s, lon_w, lat_n, lon_e], "res": res, "lagra_res": round(rz, 3),
                "epsg": inf["epsg"], "crs": inf["crs"], "dN": dN, "dE": dE, "fliser": sum(len(v) for v in alle.values()),
                "mb": round(mb, 1), "aktiv": True, "laga": time.strftime("%Y-%m-%d %H:%M"), "sek": round(time.time() - t0)}
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), "utf-8")
        _framdrift(d, "Ferdig", 1, 1, ferdig=True, meta=meta)
    except Exception as e:
        _framdrift(d, "Feil", 0, 1, feil=str(e))
        raise
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass
        if param.get("slett_kjelde"):
            try:
                Path(src).unlink()
            except Exception:
                pass


# ---------------------------------------------------------------------------------------------- bibliotek (i tenesta)
class OrthoLibrary:
    """Fargelaga i data/ortofoto. Tenesta startar importen som eigen prosess og les berre ferdige filer."""

    def __init__(self, root, log=None):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.log = log or (lambda m: None)
        self.lock = threading.Lock()
        self.jobb = None   # {"id", "proc", "dir", "fil", "t"}
        for d in self.root.iterdir():   # rydd vekk halvferdige import frå førre køyring
            if d.is_dir() and not (d / "meta.json").exists():
                shutil.rmtree(d, ignore_errors=True)

    def listing(self):
        out = []
        for d in sorted(self.root.iterdir()):
            m = d / "meta.json"
            if m.exists():
                try:
                    out.append(json.loads(m.read_text("utf-8")))
                except Exception:
                    pass
        return out

    def status(self):
        with self.lock:
            j = self.jobb
            if not j:
                return None
            fr = {}
            try:
                fr = json.loads((j["dir"] / "framdrift.json").read_text("utf-8"))
            except Exception:
                pass
            rc = j["proc"].poll()
            s = {"id": j["id"], "fil": j["fil"], "aktiv": rc is None, "sek": round(time.time() - j["t"]), **fr}
            if rc is not None and not fr.get("ferdig"):
                s["feil"] = fr.get("feil") or f"Importen stoppa (kode {rc})"
            return s

    def start(self, src, namn, dN=0.0, dE=0.0, slett_kjelde=False, kjeldenamn=None):
        with self.lock:
            if self.jobb and self.jobb["proc"].poll() is None:
                raise RuntimeError("Ein annan import av fargelag går alt. Vent til han er ferdig.")
            lid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
            d = self.root / lid
            d.mkdir(parents=True)
            param = {"namn": namn, "dN": dN, "dE": dE, "slett_kjelde": slett_kjelde, "kjeldenamn": kjeldenamn or Path(src).name}
            kw = {}
            if os.name == "nt":
                kw["creationflags"] = 0x4000 | 0x08000000   # BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW
            logg = open(d / "import.log", "w", encoding="utf-8")
            proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "importer", str(src), str(d), json.dumps(param)],
                                    stdout=logg, stderr=subprocess.STDOUT, cwd=str(Path(__file__).resolve().parent), **kw)
            self.jobb = {"id": lid, "proc": proc, "dir": d, "fil": Path(src).name, "t": time.time()}
            self.log(f"Fargelag: import starta frå {src} (id {lid}, flytt N {dN:+.2f} m, Ø {dE:+.2f} m)")
            return lid

    def avbryt(self):
        with self.lock:
            j = self.jobb
        if j and j["proc"].poll() is None:
            (j["dir"] / "avbryt").write_text("1")
            try:
                j["proc"].wait(timeout=20)
            except Exception:
                j["proc"].kill()
            shutil.rmtree(j["dir"], ignore_errors=True)
            self.log(f"Fargelag: import avbroten ({j['fil']})")
            return True
        return False

    def rydd_feil(self):
        """Fjern mappa etter ein import som feila (kallast når førarskjermen har vist feilen)."""
        with self.lock:
            j = self.jobb
            if j and j["proc"].poll() is not None and not (j["dir"] / "meta.json").exists():
                shutil.rmtree(j["dir"], ignore_errors=True)
                self.jobb = None
            elif j and j["proc"].poll() is not None:
                self.jobb = None

    def update(self, lid, **kw):
        d = self._dir(lid)
        m = json.loads((d / "meta.json").read_text("utf-8"))
        for k in ("namn", "aktiv"):
            if kw.get(k) is not None:
                m[k] = kw[k]
        (d / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), "utf-8")
        return m

    def delete(self, lid):
        d = self._dir(lid)
        shutil.rmtree(d, ignore_errors=True)
        self.log(f"Fargelag sletta: {lid}")

    def _dir(self, lid):
        import re
        if not re.fullmatch(r"[0-9a-f\-]{10,40}", str(lid or "")):
            raise ValueError("Ukjent fargelag")
        d = self.root / lid
        if not (d / "meta.json").exists():
            raise ValueError("Ukjent fargelag")
        return d

    def flis(self, lid, z, x, y):
        """Stien til ei flis, eller None."""
        try:
            p = self._dir(lid) / str(int(z)) / str(int(x)) / f"{int(y)}.webp"
        except Exception:
            return None
        return p if p.is_file() else None


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "importer":
        importer(sys.argv[2], sys.argv[3], json.loads(sys.argv[4]))
    elif len(sys.argv) >= 3 and sys.argv[1] == "analyse":
        print(json.dumps(analyse(sys.argv[2]), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
