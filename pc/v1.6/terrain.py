# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""
SNOWMAN Terrain Engine (v1.6)

Terrengbibliotek med fleire lag (legg til, erstatt, av/på, prioritet, slett), oppslag av terrenghøgd
ved GNSS-posisjon, og utrekning av snødjupne. Sjå docs/TERRAIN-ENGINE.md.

Internt blir kvart lag lagra som eit rutenett (numpy .npy, minnekartlagt – berre det som trengst
blir lese frå disk) + meta.json. Opplasta filer blir analyserte før import.

Avhengigheiter: numpy, tifffile, imagecodecs (alle BSD-lisens).
"""
import json, math, os, shutil, threading, time, uuid
from pathlib import Path

try:
    import numpy as np
    import tifffile
    AVAILABLE, IMPORT_ERROR = True, ""
except Exception as e:  # tenesta skal framleis køyre utan terrengmotor
    np = tifffile = None
    AVAILABLE, IMPORT_ERROR = False, f"Terrengmotor manglar bibliotek ({e}). Køyr INSTALL / pip install -r requirements.txt"

# ---------------------------------------------------------------------------------------------
# Koordinatar: GRS80 (EUREF89/ETRS89) ↔ UTM. Krüger-seriar (Karney 2011), mm-nøyaktig i sona.
# ---------------------------------------------------------------------------------------------
_A, _F = 6378137.0, 1 / 298.257222101
_K0 = 0.9996
_n = _F / (2 - _F)
_AR = _A / (1 + _n) * (1 + _n**2 / 4 + _n**4 / 64)
_ALPHA = (_n / 2 - 2 * _n**2 / 3 + 5 * _n**3 / 16, 13 * _n**2 / 48 - 3 * _n**3 / 5, 61 * _n**3 / 240)
_BETA = (_n / 2 - 2 * _n**2 / 3 + 37 * _n**3 / 96, _n**2 / 48 + _n**3 / 15, 17 * _n**3 / 480)
_DELTA = (2 * _n - 2 * _n**2 / 3 - 2 * _n**3, 7 * _n**2 / 3 - 8 * _n**3 / 5, 56 * _n**3 / 15)


def utm_forward(lat, lon, zone):
    """Breidd/lengd (grader) → (austing, nording) i UTM-sone `zone` (nordlege halvkule)."""
    lon0 = math.radians(zone * 6 - 183)
    phi, lam = math.radians(lat), math.radians(lon) - lon0
    e = math.sqrt(_F * (2 - _F))
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi_, eta_ = math.atan2(t, math.cos(lam)), math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    xi, eta = xi_, eta_
    for j, a in enumerate(_ALPHA, 1):
        xi += a * math.sin(2 * j * xi_) * math.cosh(2 * j * eta_)
        eta += a * math.cos(2 * j * xi_) * math.sinh(2 * j * eta_)
    return 500000 + _K0 * _AR * eta, _K0 * _AR * xi


def utm_inverse(E, N, zone):
    """(austing, nording) i UTM-sone → (breidd, lengd) i grader."""
    xi, eta = N / (_K0 * _AR), (E - 500000) / (_K0 * _AR)
    xi_, eta_ = xi, eta
    for j, b in enumerate(_BETA, 1):
        xi_ -= b * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
        eta_ -= b * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
    chi = math.asin(math.sin(xi_) / math.cosh(eta_))
    phi = chi + sum(d * math.sin(2 * j * chi) for j, d in enumerate(_DELTA, 1))
    lon = math.radians(zone * 6 - 183) + math.atan2(math.sinh(eta_), math.cos(xi_))
    return math.degrees(phi), math.degrees(lon)


# Godtekne koordinatsystem → UTM-sone. ETRS89/EUREF89 og WGS84 UTM, også samansette med NN2000.
CRS_ZONE = {25832: 32, 25833: 33, 25835: 35, 32632: 32, 32633: 33, 32635: 35, 5972: 32, 5973: 33, 5975: 35}
CRS_NAME = {25832: "EUREF89 UTM 32N", 25833: "EUREF89 UTM 33N", 25835: "EUREF89 UTM 35N",
            32632: "WGS84 UTM 32N", 32633: "WGS84 UTM 33N", 32635: "WGS84 UTM 35N",
            5972: "EUREF89 UTM 32N + NN2000", 5973: "EUREF89 UTM 33N + NN2000", 5975: "EUREF89 UTM 35N + NN2000"}
VDATUM = {5941: "NN2000", 5776: "NN54"}
TYPES = {"barmark": "Barmark (terreng utan snø)", "malflate": "Målflate", "snoflate": "Snøflate (oppmåling)"}

# ---------------------------------------------------------------------------------------------
# GeoTIFF-analyse
# ---------------------------------------------------------------------------------------------

def _epsg_from_name(name):
    """Kartverket-namn som dtm1_33_111_133.tif: sone 33 → EUREF89 UTM 33 (EPSG:25833)."""
    import re
    m = re.match(r"(?:dtm|dom|dtm1|dtm10|dtm50|dom1)\d*_(32|33|35)_", Path(name or "").name.lower())
    return {"32": 25832, "33": 25833, "35": 25835}[m.group(1)] if m else None


def _geokeys(tag_value):
    v = list(tag_value or [])
    keys = {}
    if len(v) >= 4:
        for i in range(v[3]):
            k, loc, cnt, val = v[4 + i * 4: 8 + i * 4]
            if loc == 0:
                keys[k] = val
    return keys


BIG_CELLS = 40_000_000  # over dette (160 MB som flyttal) blir berre eit utsnitt lese – sjå window i analyse_geotiff


def _hw(page):
    """(rader, kolonnar) for ei side – også når banda er lagra band for band (planar: shape = (band, H, W))."""
    if page.samplesperpixel > 1 and page.planarconfig == 2:
        return page.shape[-2], page.shape[-1]
    return page.shape[0], page.shape[1]


def _read_window(tf, page, r0, r1, c0, c1, band=0):
    """Les berre radene r0:r1 og kolonnane c0:c1 frå ei (stor) GeoTIFF-side, rute for rute eller stripe for stripe.
    Resten av fila blir aldri pakka ut, så ei fil på fleire GB kan klippast med lite minne.
    band: kva band som skal lesast (v1.6.219 – før vart alltid band 0 lese, også når høgda låg i eit anna band)."""
    H, W = _hw(page)
    out = np.full((r1 - r0, c1 - c0), np.nan, dtype=np.float32)
    offs, cnts, jt = page.dataoffsets, page.databytecounts, page.jpegtables   # last inn før lesinga (tifffile les etter behov)
    fh = tf.filehandle
    planar = page.samplesperpixel > 1 and page.planarconfig == 2
    if page.is_tiled:
        th, tw = page.tilelength, page.tilewidth
        ntx, nty = (W + tw - 1) // tw, (H + th - 1) // th
        cells = [(tr, tc) for tr in range(r0 // th, (r1 - 1) // th + 1) for tc in range(c0 // tw, (c1 - 1) // tw + 1)]
        segs = [(tr * ntx + tc + (band * ntx * nty if planar else 0), tr * th, tc * tw) for tr, tc in cells]
    else:
        rps = min(page.rowsperstrip or H, H)
        nst = (H + rps - 1) // rps
        segs = [(i + (band * nst if planar else 0), i * rps, 0) for i in range(r0 // rps, (r1 - 1) // rps + 1)]
    for idx, sr, sc in segs:
        off, n = int(offs[idx]), int(cnts[idx])
        if not n:
            continue
        fh.seek(off)
        seg, _, shape = page.decode(fh.read(n), idx, jpegtables=jt)
        if seg is None:
            continue
        seg = np.asarray(seg)
        if seg.ndim >= 3:
            seg = seg.reshape(seg.shape[-3], seg.shape[-2], -1)
            seg = seg[..., 0] if planar else seg[..., band]
        else:
            seg = seg.reshape(seg.shape[-2:])
        h, w = seg.shape
        a0, a1 = max(r0, sr), min(r1, sr + h)
        b0, b1 = max(c0, sc), min(c1, sc + w)
        if a0 < a1 and b0 < b1:
            out[a0 - r0:a1 - r0, b0 - c0:b1 - c0] = seg[a0 - sr:a1 - sr, b0 - sc:b1 - sc]
    return out


# ---------------------------------------------------------------------------------------------
# v1.6.219: kva side og kva band i ei GeoTIFF er høgder, og kva er fargar (dronefoto/ortofoto)?
# Regel: fargar kan aldri bli høgder. Er det uklart, blir ingen høgder lesne.
# ---------------------------------------------------------------------------------------------
_HOGD_ORD = ("height", "høgd", "hogd", "høyde", "hoyde", "elev", "dtm", "dem", "dsm", "terrain", "terreng")
_FARGE_ORD = (("red", "raud", "rød"), ("green", "grøn", "grønn"), ("blue", "blå"), ("alpha", "alfa"))


def _band_desc(tags):
    """Bandskildringar frå GDAL-metadata (tag 42112): {band: tekst i små bokstavar}."""
    import re
    out = {}
    for m in re.finditer(r'<Item name="DESCRIPTION" sample="(\d+)"[^>]*>([^<]*)</Item>', str(tags.get(42112) or "")):
        out[int(m.group(1))] = m.group(2).strip().lower()
    return out


def _prove(tf, page, band):
    """Eit utval av verdiane i eitt band (fem små ruter: midten og fire kvadrantar) – til å avgjere kva bandet er."""
    H, W = _hw(page)
    k = 128
    vals = []
    for fy, fx in ((0.5, 0.5), (0.25, 0.25), (0.25, 0.75), (0.75, 0.25), (0.75, 0.75)):
        r0, c0 = max(0, int(H * fy) - k // 2), max(0, int(W * fx) - k // 2)
        vals.append(_read_window(tf, page, r0, min(H, r0 + k), c0, min(W, c0 + k), band=band).ravel())
    return np.concatenate(vals)


def _berre_8bit(v, nodata=None):
    v = v[np.isfinite(v)]
    if nodata is not None:
        v = v[v != nodata]
    return v.size > 0 and float(v.min()) >= 0 and float(v.max()) <= 255 and bool(np.all(v == np.round(v)))


def klassifiser_geotiff(tf):
    """Finn høgder og fargar i alle sidene i fila (oversiktsbilete og masker blir hoppa over).
    Returnerer {"hogd": (side, band) | None, "farge": {"side", "band": [r, g, b(, a)]} | None, "merk": [...], "feil": tekst | None}.
    Fargar (8 bit, RGB/YCbCr, eller band som berre har heiltal 0–255) blir aldri tekne som høgder."""
    res = {"hogd": None, "farge": None, "merk": [], "feil": None}
    for i, p in enumerate(tf.pages):
        try:
            if int(p.subfiletype) & 5:            # 1 = oversiktsbilete, 4 = maske
                continue
            spp, dt, pm = p.samplesperpixel, np.dtype(p.dtype), int(p.photometric)
        except Exception:
            continue
        if dt.itemsize == 1:                      # 8 bit: bilete – aldri høgder
            if res["farge"] is None and spp >= 3:
                res["farge"] = {"side": i, "band": [0, 1, 2] + ([3] if spp >= 4 else [])}
            elif res["farge"] is None and spp == 1 and pm == 3:
                res["farge"] = {"side": i, "band": [0], "palett": True}
            elif spp == 1 and res["hogd"] is None and res["farge"] is None:
                res["merk"].append("8bit")
            continue
        if spp == 1:
            if res["hogd"] is None:
                res["hogd"] = (i, 0)
            continue
        if res["hogd"] is not None:
            continue
        # fleire band med 16/32 bit eller flyttal i same bilete: høgd + fargar (t.d. høgd, R, G, B, A som Float32)
        tags = {t.code: t.value for t in p.tags.values()}
        desc = _band_desc(tags)
        nod = tags.get(42113)
        try:
            nod = float(str(nod).strip("\x00 ")) if nod not in (None, "") else None
        except ValueError:
            nod = None
        hb = next((b for b, d in desc.items() if b < spp and any(w in d for w in _HOGD_ORD)), None)
        fb = [next((b for b, d in desc.items() if b < spp and any(w in d for w in ord_)), None) for ord_ in _FARGE_ORD]
        if hb is None:
            hb = 0
        if fb[0] is None or fb[1] is None or fb[2] is None:
            rest = [b for b in range(spp) if b != hb]
            fb = (rest + [None] * 4)[:4] if len(rest) >= 3 else [None] * 4
        if pm == 2 and hb in fb[:3]:              # merkt som RGB-bilete og «høgda» er ein fargekanal
            res["feil"] = "Fila er merkt som eit fargebilete, og det er uklart kva band som er høgder. Ingen høgder blir lesne."
            return res
        try:
            if _berre_8bit(_prove(tf, p, hb), nod):
                res["feil"] = (f"Band {hb + 1} ser ut som ein fargekanal (berre heiltal 0–255), ikkje høgder. Ingen høgder blir lesne. "
                               "Merk høgdebandet med skildring «Height» eller lagre høgdene i eiga fil.")
                return res
            farge_ok = all(b is not None for b in fb[:3]) and all(_berre_8bit(_prove(tf, p, b)) for b in fb[:3])
        except Exception as e:
            res["feil"] = f"Kunne ikkje lese banda i fila: {e}"
            return res
        res["hogd"] = (i, hb)
        if farge_ok and res["farge"] is None:
            res["farge"] = {"side": i, "band": [b for b in fb if b is not None], "flyttal": True}
        elif spp > 1:
            res["merk"].append(f"Berre band {hb + 1} (høgder) blir brukt – dei andre banda er ikkje fargar.")
    return res



def analyse_geotiff(path, window=None, filename=""):
    """Les ei GeoTIFF-fil og returner (rutenett, info, feil, åtvaringar). Rutenett er None ved feil.
    window = (E0, N0, E1, N1) i koordinatsystemet til fila: les berre dette utsnittet.
    Utan window: er fila større enn BIG_CELLS, blir ingenting lese, og info["big"] er sett (føraren vel utsnitt)."""
    errors, warns, info = [], [], {"format": "GeoTIFF"}
    try:
        tf = tifffile.TiffFile(path)
    except Exception as e:
        return None, info, [f"Kunne ikkje lese fila som GeoTIFF: {e}"], warns
    with tf:
        # v1.6.219: finn høgdesida og høgdebandet (før: alltid side 0 og band 0 – fargar kunne bli lesne som høgder)
        kl = klassifiser_geotiff(tf)
        info["farge"] = kl["farge"]
        if kl["feil"]:
            return None, info, [kl["feil"]], warns
        if kl["hogd"] is None:
            if kl["farge"]:
                return None, info, ["Fila inneheld berre fargar (dronefoto/ortofoto), ikkje høgder. Importer ho under "
                                    "«Terrengfargar» lenger ned – høgdene kjem frå terrengmodellen du alt har."], warns
            if "8bit" in kl["merk"]:
                return None, info, ["Fila ser ut som eit bilete (8-bit), ikkje høgdedata."], warns
            return None, info, ["Fann ingen høgder i fila."], warns
        hside, hband = kl["hogd"]
        page = tf.pages[hside]
        tags = {t.code: t.value for t in tf.pages[0].tags.values()}
        tags.update({t.code: t.value for t in page.tags.values()})   # georeferansen kan liggje berre på første side
        H, W = _hw(page)
        if kl["farge"]:
            warns.append("Fila har òg fargar (dronefoto/ortofoto). Dei blir ikkje brukte som høgder – importer dei under "
                         "«Terrengfargar» om du vil ha dei på kartet.")
        warns += [m for m in kl["merk"] if m != "8bit"]
        scale, tie = tags.get(33550), tags.get(33922)
        win = None
        if scale and tie:
            dx0, dy0 = float(scale[0]), float(scale[1])
            gx0 = float(tie[3]) - float(tie[0]) * dx0
            gy0 = float(tie[4]) + float(tie[1]) * dy0
            if _geokeys(tags.get(34735)).get(1025) == 2:
                gx0, gy0 = gx0 - dx0 / 2, gy0 + dy0 / 2
            if window:
                E0, N0, E1, N1 = window
                c0, c1 = max(0, int(math.floor((E0 - gx0) / dx0))), min(W, int(math.ceil((E1 - gx0) / dx0)))
                r0, r1 = max(0, int(math.floor((gy0 - N1) / dy0))), min(H, int(math.ceil((gy0 - N0) / dy0)))
                if c1 <= c0 or r1 <= r0:
                    return None, info, ["Utsnittet ligg utanfor denne fila. Flytt kartet til området fila dekkjer, eller vel den andre fila."], warns
                win = (r0, r1, c0, c1)
            elif H * W > BIG_CELLS:
                info["big"] = True
        try:
            if info.get("big"):
                arr = None
            elif win:
                arr = _read_window(tf, page, *win, band=hband)
                warns.append(f"Utsnitt av ei stor fil: {win[3] - win[2]} × {win[1] - win[0]} ruter ({(win[3] - win[2]) * dx0 / 1000:.1f} × {(win[1] - win[0]) * dy0 / 1000:.1f} km).")
            else:
                arr = page.asarray()
                if page.samplesperpixel > 1:   # v1.6.219: berre høgdebandet
                    arr = arr[hband] if page.planarconfig == 2 else arr[..., hband]
        except Exception as e:
            return None, info, [f"Kunne ikkje lese høgdene i fila: {e}"], warns
    if win:  # tiepunktet blir øvre venstre hjørne av utsnittet
        tie = (0, 0, 0, gx0 + win[2] * dx0, gy0 - win[0] * dy0, 0)
        tags[34735] = [x for x in (tags.get(34735) or [])]
        gk = _geokeys(tags[34735])
        if gk.get(1025) == 2:  # tiepunktet over er hjørne, ikkje pikselmidte
            tie = (0, 0, 0, tie[3] + dx0 / 2, tie[4] - dy0 / 2, 0)
        tags[33922] = tie
    if info.get("big"):
        gk = _geokeys(tags.get(34735))
        epsg = gk.get(3072) or _epsg_from_name(filename)
        zone = CRS_ZONE.get(epsg)
        info.update(epsg=epsg, crs=CRS_NAME.get(epsg, f"EPSG:{epsg}"), zone=zone, x0=gx0, y0=gy0, dx=dx0, dy=dy0, nx=W, ny=H, res=dx0,
                    area_km2=round(W * dx0 * H * dy0 / 1e6, 1), dtype=str(page.dtype))
        if zone:
            info["outline"] = _outline(info)
        else:
            errors.append("Fila manglar koordinatsystem (EUREF89 UTM 32/33) – kan ikkje klippast.")
        return None, info, errors, warns
    if arr.ndim != 2:
        return None, info, ["Fila er ikkje eit høgderutenett (feil dimensjonar)."], warns
    if not np.issubdtype(arr.dtype, np.number):
        return None, info, ["Fila inneheld ikkje talverdiar."], warns
    if arr.dtype == np.uint8 and arr.max() <= 255:
        errors.append("Fila ser ut som eit bilete (8-bit), ikkje høgdedata.")
    grid = arr.astype(np.float32)
    scale, tie, gk = tags.get(33550), tags.get(33922), _geokeys(tags.get(34735))
    if not scale or not tie:
        errors.append("Fila manglar georeferanse (pikselstorleik/plassering) – kan ikkje brukast.")
        return None, info, errors, warns
    dx, dy = float(scale[0]), float(scale[1])
    i0, j0, x_t, y_t = float(tie[0]), float(tie[1]), float(tie[3]), float(tie[4])
    if 34264 in tags:
        warns.append("Fila brukar transformasjonsmatrise – rotasjon blir ignorert.")
    x0, y0 = x_t - i0 * dx, y_t + j0 * dy  # øvre venstre hjørne av piksel (0,0)
    if gk.get(1025) == 2:  # RasterPixelIsPoint: tiepunkt er midt i pikselen
        x0, y0 = x0 - dx / 2, y0 + dy / 2
    epsg = gk.get(3072)
    if (not epsg or epsg == 32767) and _epsg_from_name(filename):
        epsg = _epsg_from_name(filename)
        warns.append(f"Koordinatsystemet er henta frå filnamnet ({CRS_NAME.get(epsg)}). Sjekk at fila ligg rett på kartet.")
    if not epsg or epsg == 32767:
        errors.append("Fila manglar koordinatsystem – kan ikkje brukast. Eksporter med EUREF89 UTM 32 eller 33.")
    elif epsg not in CRS_ZONE:
        errors.append(f"Koordinatsystemet (EPSG:{epsg}) er ikkje støtta. Bruk EUREF89 UTM 32 eller 33 (EPSG:25832/25833).")
    vd = gk.get(4096)
    if epsg in (5972, 5973, 5975):
        vd = 5941
    if vd == 5941:
        info["vdatum"] = "NN2000"
    elif vd == 5776:
        info["vdatum"] = "NN54"
        warns.append("Høgdesystemet er NN54 (gammalt). Det skil ofte 10–20 cm frå NN2000 – bruk helst NN2000.")
    else:
        info["vdatum"] = "ukjent"
        warns.append("Høgdesystem er ikkje oppgitt i fila. Stadfest at høgdene er NN2000 før import.")
    nod = tags.get(42113)
    if nod not in (None, ""):
        try:
            nv = float(str(nod).strip("\x00 "))
            grid[grid == nv] = np.nan
            info["nodata"] = nv
        except ValueError:
            pass
    grid[(grid < -500) | (grid > 9000)] = np.nan  # openberre ugyldige verdiar
    valid = np.isfinite(grid)
    frac = float(valid.mean()) if grid.size else 0
    if frac == 0:
        errors.append("Fila inneheld ingen gyldige høgdeverdiar.")
    elif frac < 0.5:
        warns.append(f"Berre {frac:.0%} av fila har høgdeverdiar (resten er tomt/nodata).")
    if dx > 2:
        warns.append(f"Grov oppløysing ({dx:g} m). Tilrådd er 0,25–1 m.")
    if abs(dx - dy) > 1e-6:
        warns.append(f"Ulik pikselstorleik i x/y ({dx:g} × {dy:g} m).")
    ny, nx = grid.shape
    info.update(epsg=epsg, crs=CRS_NAME.get(epsg, f"EPSG:{epsg}"), zone=CRS_ZONE.get(epsg), x0=x0, y0=y0, dx=dx, dy=dy,
                nx=nx, ny=ny, res=dx, valid=round(frac, 3),
                hmin=float(np.nanmin(grid)) if frac else None, hmax=float(np.nanmax(grid)) if frac else None,
                area_km2=round(nx * dx * ny * dy / 1e6, 3))
    if info.get("zone"):
        info["outline"] = _outline(info)
        if info["hmin"] is not None and (info["hmin"] < -50 or info["hmax"] > 2500):
            warns.append("Høgdeverdiane ser uvanlege ut for norsk terreng – sjekk høgdesystem og einingar (meter).")
    return (None if errors else grid), info, errors, warns


# ---------------------------------------------------------------------------------------------
# Topocad DTM (.dtm) – trekantmodell (TIN) frå landmålingsprogrammet Topocad (Adtollo)
# Binært format, tolka 2026-10-04 frå filer levert til prosjektet (versjon 3):
#   "Topocad DTM File", "TDTMBase", versjon, bbox (N,E,N,E,H,H),
#   punkt: [0 N][0 E][0 H] + attributt (id, kode, ...),
#   brotlinjenodar: (flagg, punktindeks, ?, førre, neste),
#   trekantar: (flagg, p1, p2, p3, nabo1, nabo2, nabo3) med 1-baserte punktindeksar,
#   til slutt innstillingar som tekst, mellom anna ProjPlaneEPSG.
# ---------------------------------------------------------------------------------------------
import struct


def parse_topocad(path):
    b = Path(path).read_bytes()
    if b[9:25] != b"Topocad DTM File" or b"TDTMBase" not in b[:60]:
        raise ValueError("Ikkje ei Topocad DTM-fil.")
    i = b.index(b"TDTMBase") + 8
    ver = struct.unpack_from("<i", b, i)[0]; i += 4
    if ver != 3:
        raise ValueError(f"Topocad DTM versjon {ver} er ikkje testa (berre versjon 3).")
    i += 1 + 48  # bbox
    _, npts = struct.unpack_from("<ii", b, i); i += 8
    P = np.empty((npts, 3), np.float64)
    for k in range(npts):
        for j in range(3):
            if b[i] != 0:
                raise ValueError(f"Uventa punktformat ved punkt {k + 1}.")
            P[k, j] = struct.unpack_from("<d", b, i + 1)[0]; i += 9
        _, _, _, sl = struct.unpack_from("<iiii", b, i); i += 16 + sl
        i += 4; d = b[i]; i += 1
        if d:
            sl2 = struct.unpack_from("<i", b, i)[0]; i += 4 + sl2
    _, nn = struct.unpack_from("<ii", b, i); i += 8 + 20 * nn  # brotlinjer (alt med i trekantane)
    _, nt = struct.unpack_from("<ii", b, i); i += 8
    T = np.frombuffer(b, dtype="<i4", count=nt * 7, offset=i).reshape(nt, 7)
    tris = T[T[:, 0] == 1][:, 1:4] - 1  # synlege trekantar, 0-baserte indeksar
    if tris.size == 0 or tris.min() < 0 or tris.max() >= npts:
        raise ValueError("Trekantane i fila peikar utanfor punktlista.")
    epsg = None
    k = b.find(b"ProjPlaneEPSG", i)
    if k > 0:
        n = struct.unpack_from("<i", b, k + 13)[0]
        try:
            epsg = int(b[k + 17:k + 17 + n].decode("latin1"))
        except ValueError:
            epsg = None
    k = b.find(b"ProjPlaneName", i)
    pname = ""
    if k > 0:
        n = struct.unpack_from("<i", b, k + 13)[0]; pname = b[k + 17:k + 17 + n].decode("latin1", "ignore")
    # Topocad lagrar (N, E, H). Gjer om til (E, N, H).
    pts = np.column_stack([P[:, 1], P[:, 0], P[:, 2]])
    return pts, tris, epsg, pname, len(T) - len(tris), nn


def rasterize_tin(pts, tris, res):
    """Trekantmodell → rutenett (høgd i pikselmidten, NaN utanfor modellen)."""
    E, N, H = pts[:, 0], pts[:, 1], pts[:, 2]
    x0, y1 = math.floor(E.min() / res) * res, math.ceil(N.max() / res) * res
    nx, ny = int(math.ceil((E.max() - x0) / res)) + 1, int(math.ceil((y1 - N.min()) / res)) + 1
    grid = np.full((ny, nx), np.nan, np.float32)
    for a, bb, c in tris:
        xa, ya, xb, yb, xc, yc = E[a], N[a], E[bb], N[bb], E[c], N[c]
        den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
        if abs(den) < 1e-9:
            continue
        c0, c1 = int((min(xa, xb, xc) - x0) / res), int((max(xa, xb, xc) - x0) / res) + 1
        r0, r1 = int((y1 - max(ya, yb, yc)) / res), int((y1 - min(ya, yb, yc)) / res) + 1
        cs, rs = np.arange(max(c0, 0), min(c1, nx)), np.arange(max(r0, 0), min(r1, ny))
        if not len(cs) or not len(rs):
            continue
        X, Y = np.meshgrid(x0 + (cs + 0.5) * res, y1 - (rs + 0.5) * res)
        l1 = ((yb - yc) * (X - xc) + (xc - xb) * (Y - yc)) / den
        l2 = ((yc - ya) * (X - xc) + (xa - xc) * (Y - yc)) / den
        l3 = 1 - l1 - l2
        inside = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if inside.any():
            sub = grid[rs[0]:rs[-1] + 1, cs[0]:cs[-1] + 1]
            sub[inside] = (l1 * H[a] + l2 * H[bb] + l3 * H[c])[inside]
    return grid, x0, y1, nx, ny


def analyse_topocad(path, res=0.5):
    errors, warns, info = [], [], {"format": "Topocad DTM (trekantmodell)"}
    try:
        pts, tris, epsg, pname, hidden, nbreak = parse_topocad(path)
    except Exception as e:
        return None, info, [f"Kunne ikkje lese Topocad-fila: {e}"], warns
    if not epsg:  # nokre filer manglar EPSG-kode – tolk sona frå namnet (t.d. «EUREF UTM 32»)
        import re as _re
        m = _re.search(r"UTM\s*(?:zone\s*)?(3[2-5])", pname or "", _re.I)
        if m:
            zone = int(m.group(1))
            epsg = {32: 25832, 33: 25833, 35: 25835}.get(zone) if "EUREF" in pname.upper() or "ETRS" in pname.upper() else {32: 32632, 33: 32633, 35: 32635}.get(zone)
            emin, emax = pts[:, 0].min(), pts[:, 0].max()
            nmin = pts[:, 1].min()
            if not (160000 < emin and emax < 840000 and 6.4e6 < nmin < 8.0e6):
                errors.append(f"Koordinatane passar ikkje med «{pname}» – sjekk koordinatsystemet i Topocad.")
            else:
                warns.append(f"EPSG-kode manglar i fila. Koordinatsystemet er tolka frå namnet «{pname}» som {CRS_NAME.get(epsg)}.")
    if not epsg:
        errors.append("Topocad-fila manglar koordinatsystem (ProjPlaneEPSG/ProjPlaneName).")
    elif epsg not in CRS_ZONE:
        errors.append(f"Koordinatsystemet ({pname or 'EPSG:' + str(epsg)}) er ikkje støtta. Bruk UTM 32/33.")
    if errors:
        return None, info, errors, warns
    grid, x0, y0, nx, ny = rasterize_tin(pts, tris, res)
    valid = np.isfinite(grid)
    frac = float(valid.mean())
    warns.append("Topocad-fila oppgir ikkje høgdesystem. Stadfest at høgdene er NN2000 før import.")
    if epsg in (32632, 32633, 32635):
        warns.append(f"Fila seier {CRS_NAME[epsg]}. Er koordinatane verkeleg WGS84 (ikkje EUREF89), ligg dei ca. 0,9 m forskyvde "
                     "– det gir høgdefeil i bratt terreng. Sjekk med eit kontrollpunkt.")
    info.update(vdatum="ukjent", epsg=epsg, crs=CRS_NAME.get(epsg), zone=CRS_ZONE[epsg], x0=x0, y0=y0, dx=res, dy=res,
                nx=nx, ny=ny, res=res, valid=round(frac, 3), hmin=float(np.nanmin(grid)), hmax=float(np.nanmax(grid)),
                area_km2=round(float(valid.sum()) * res * res / 1e6, 3),
                points=int(len(pts)), triangles=int(len(tris)), breaklines=int(nbreak))
    info["outline"] = _outline(info)
    if len(pts) < 200:
        warns.append(f"Modellen har berre {len(pts)} punkt – grov og passar best som oversikt, ikkje til snødjupnemåling.")
    return grid, info, errors, warns


def _outline(m):
    """Omrisset av laget som breidd/lengd-polygon (rotert i forhold til kartet når sona ikkje passar)."""
    x1, y1 = m["x0"] + m["nx"] * m["dx"], m["y0"] - m["ny"] * m["dy"]
    return [list(utm_inverse(x, y, m["zone"])) for x, y in ((m["x0"], m["y0"]), (x1, m["y0"]), (x1, y1), (m["x0"], y1))]


# ---------------------------------------------------------------------------------------------
# Terrengbibliotek
# ---------------------------------------------------------------------------------------------
# v1.6.136: mjuk overgang mellom lag. Dei siste BLEND_M meter inn mot kanten (og kring hol) av eit lag blir høgdene
# gradvis blanda med laget under, så det ikkje blir trinn i 3D eller hopp i snødjupna ved overgangen.
BLEND_M = 15.0
CLOSE_M = 2.0          # hol mindre enn om lag 2 × CLOSE_M meter tel ikkje som kant (berre éi rute frå laget under)
OVL_STEP = 0.10        # median-skilnad mot eit overlappande lag som gir åtvaring (m)
OVL_SPREAD = 0.50      # 95 % av skilnadene (rundt medianen) innanfor denne – elles åtvaring om store lokale skilnader


def _smooth(w):
    w = np.clip(w, 0.0, 1.0)
    return w * w * (3 - 2 * w)


class TerrainLibrary:
    def __init__(self, root):
        self.root = Path(root)
        self.layers = {}  # id → meta
        self.grids = {}  # id → minnekartlagt rutenett
        self.lock = threading.RLock()
        self.pending = {}  # token → analyse av opplasta fil som ventar på import
        self.edges = {}  # id → avstand til kanten av laget (ruter, uint8) – v1.6.136
        self.overlaps = {}  # id → samanlikning med overlappande lag – v1.6.136
        self._ovl_gen = 0
        self.gen = 0  # v1.6.181: aukar ved kvar endring i laga – mellomlager (t.d. glatta terreng) veit når dei er ugyldige
        if AVAILABLE:
            self.root.mkdir(parents=True, exist_ok=True)
            self._load()
            for f in (self.root.parent / "upload").glob("stor-*"):  # store opplastingar frå førre køyring
                f.unlink(missing_ok=True)
            self.refresh_overlaps()

    def _load(self):
        for d in self.root.iterdir():
            mf = d / "meta.json"
            if d.is_dir() and mf.exists():
                try:
                    self.layers[d.name] = json.loads(mf.read_text("utf-8"))
                except Exception:
                    pass

    def _save_meta(self, lid):
        (self.root / lid / "meta.json").write_text(json.dumps(self.layers[lid], indent=1), "utf-8")

    def _grid(self, lid):
        g = self.grids.get(lid)
        if g is None:
            g = self.grids[lid] = np.load(self.root / lid / "grid.npy", mmap_mode="r")
        return g

    def listing(self):
        with self.lock:
            out = []
            for m in sorted(self.layers.values(), key=lambda m: -m["priority"]):
                m = dict(m)
                if m["id"] in self.overlaps:
                    m["overlap"] = self.overlaps[m["id"]]
                out.append(m)
            return out

    # --- mjuk overgang mellom lag (v1.6.136) ---
    def _edge(self, lid):
        """Avstand (i ruter, maks K) frå kvar rute til kanten av laget eller næraste hol. Lagra som edge.npy."""
        import punktsky as PS
        e = self.edges.get(lid)
        if e is not None:
            return e
        m = self.layers[lid]
        res = abs(float(m.get("dx") or m["res"]))
        K = int(min(250, max(1, math.ceil(BLEND_M / res))))
        d = self.root / lid
        f = d / f"edge-{K}.npy"
        gpath = d / "grid.npy"
        try:
            if f.exists() and f.stat().st_mtime >= gpath.stat().st_mtime:
                e = np.load(f)
        except Exception:
            e = None
        if e is None:
            v = np.isfinite(np.asarray(self._grid(lid))).astype(np.float32)
            kc = 2 * int(round(CLOSE_M / res)) + 1
            P = K + kc + 1
            v = np.pad(v, P)                                     # utanfor laget = kant
            if kc >= 3:
                v = PS._erode(PS._dilate(v, kc), kc)             # små hol tel ikkje som kant
                v[:P, :] = 0; v[-P:, :] = 0; v[:, :P] = 0; v[:, -P:] = 0
            e = np.zeros(v.shape, np.uint8)
            cur = v
            for _ in range(K):
                e += (cur > 0).astype(np.uint8)
                if not (cur > 0).any():
                    break
                cur = PS._erode(cur, 3)
                cur[0, :] = 0; cur[-1, :] = 0; cur[:, 0] = 0; cur[:, -1] = 0
            e = e[P:-P, P:-P].copy()
            for old in d.glob("edge-*.npy"):
                old.unlink(missing_ok=True)
            try:
                np.save(f, e)
            except Exception:
                pass
        e = (e, K)
        self.edges[lid] = e
        return e

    def _layer_vals(self, m, E, N):
        """Verdi (bilineær, NaN utan data) og overgangsvekt (0–1) i eitt lag. E, N = numpy-tabellar i sona til laget."""
        c = (E - m["x0"]) / m["dx"] - 0.5
        r = (m["y0"] - N) / m["dy"] - 0.5
        val = np.full(c.shape, np.nan)
        wgt = np.zeros(c.shape)
        inside = (c > -0.5) & (r > -0.5) & (c < m["nx"] - 0.5) & (r < m["ny"] - 0.5)
        if not inside.any():
            return val, wgt
        g = self._grid(m["id"])
        ci, ri = c[inside], r[inside]
        c0 = np.clip(np.floor(ci).astype(int), 0, m["nx"] - 1); r0 = np.clip(np.floor(ri).astype(int), 0, m["ny"] - 1)
        c1 = np.clip(c0 + 1, 0, m["nx"] - 1); r1 = np.clip(r0 + 1, 0, m["ny"] - 1)
        fc = np.clip(ci - c0, 0, 1); fr = np.clip(ri - r0, 0, 1)
        vals = np.zeros(ci.shape); wsum = np.zeros(ci.shape)
        for rr, cc, w in ((r0, c0, (1 - fr) * (1 - fc)), (r0, c1, (1 - fr) * fc), (r1, c0, fr * (1 - fc)), (r1, c1, fr * fc)):
            v = np.asarray(g[rr, cc], dtype=np.float64)
            ok = np.isfinite(v) & (w > 0)
            vals += np.where(ok, w * np.nan_to_num(v), 0); wsum += np.where(ok, w, 0)
        val[inside] = np.where(wsum > 0.5, vals / np.maximum(wsum, 1e-9), np.nan)
        e, K = self._edge(m["id"])
        ev = np.zeros(ci.shape)
        for rr, cc, w in ((r0, c0, (1 - fr) * (1 - fc)), (r0, c1, (1 - fr) * fc), (r1, c0, fr * (1 - fc)), (r1, c1, fr * fc)):
            ev += w * e[rr, cc]                     # bilineær, så vekta ikkje hoppar rute for rute
        # e = 1 i ytste rute → vekt 0 der, full vekt (1) BLEND_M meter inne i laget
        wgt[inside] = _smooth((ev - 1) / max(K - 1, 1))
        return val, wgt

    def _point_val(self, m, E, N):
        """Same som _layer_vals for eitt punkt, utan numpy-tabellar (v1.6.181: om lag 10 × raskare – kallast tusenvis
        av gonger i sekundet frå snøflata og profilet). Returnerer (verdi eller None, vekt)."""
        nx, ny = m["nx"], m["ny"]
        c = (E - m["x0"]) / m["dx"] - 0.5
        r = (m["y0"] - N) / m["dy"] - 0.5
        if not (c > -0.5 and r > -0.5 and c < nx - 0.5 and r < ny - 0.5):
            return None, 0.0
        g = self._grid(m["id"])
        c0 = min(max(int(math.floor(c)), 0), nx - 1); r0 = min(max(int(math.floor(r)), 0), ny - 1)
        c1 = min(c0 + 1, nx - 1); r1 = min(r0 + 1, ny - 1)
        fc = min(max(c - c0, 0.0), 1.0); fr = min(max(r - r0, 0.0), 1.0)
        e, K = self._edge(m["id"])
        vals = wsum = ev = 0.0
        for rr, cc, w in ((r0, c0, (1 - fr) * (1 - fc)), (r0, c1, (1 - fr) * fc), (r1, c0, fr * (1 - fc)), (r1, c1, fr * fc)):
            ev += w * float(e[rr, cc])
            if w > 0:
                v = float(g[rr, cc])
                if v == v:                                   # ikkje NaN
                    vals += w * v
                    wsum += w
        if wsum <= 0.5:
            return None, 0.0
        x = min(max((ev - 1) / max(K - 1, 1), 0.0), 1.0)
        return vals / wsum, x * x * (3 - 2 * x)

    @staticmethod
    def _compose(stack):
        """stack = [(verdi, vekt)] frå høgast til lågast prioritet → samansett høgd (lågaste lag først, så blanda oppover)."""
        H = None
        for v, w in reversed(stack):
            if H is None:
                H = v.copy()
                continue
            ok = np.isfinite(v)
            both = ok & np.isfinite(H)
            H = np.where(both, w * v + (1 - w) * H, np.where(ok, v, H))
        return H

    # --- samanlikning med overlappande lag (v1.6.136) ---
    def _overlap(self, grid, info, exclude=None, samples=1500):
        """Skilnad mellom eit rutenett og kvart aktive barmarkslag det overlappar (berre det laget, utan blanding)."""
        with self.lock:
            others = [m for m in self.layers.values() if m["active"] and m["type"] == "barmark" and m["id"] != exclude]
        if not others:
            return []
        rng = np.random.default_rng(2)
        rr, cc = np.nonzero(np.isfinite(grid))
        if not len(rr):
            return []
        pick = rng.choice(len(rr), size=min(samples, len(rr)), replace=False)
        rr, cc = rr[pick], cc[pick]
        z = np.asarray(grid[rr, cc], dtype=np.float64)
        Eg, Ng = info["x0"] + (cc + 0.5) * info["dx"], info["y0"] - (rr + 0.5) * info["dy"]
        ll = [utm_inverse(float(a), float(b), info["zone"]) for a, b in zip(Eg, Ng)]
        out = []
        for m in sorted(others, key=lambda m: -m["priority"]):
            if m["zone"] == info["zone"]:
                E, N = Eg, Ng
            else:
                EN = np.array([utm_forward(la, lo, m["zone"]) for la, lo in ll])
                E, N = EN[:, 0], EN[:, 1]
            v, _ = self._layer_vals(m, np.asarray(E, float), np.asarray(N, float))
            ok = np.isfinite(v)
            if ok.sum() < 30:
                continue
            d = z[ok] - v[ok]
            med = float(np.median(d))
            out.append({"layer": m["name"], "id": m["id"], "n": int(ok.sum()), "share": round(float(ok.mean()) * 100),
                        "median": round(med, 2), "spread": round(float(np.percentile(np.abs(d - med), 95)), 2),
                        "max": round(float(np.max(np.abs(d))), 1)})
        return out

    @staticmethod
    def overlap_warnings(ovl, name="Laget"):
        w = []
        for o in ovl or []:
            if abs(o["median"]) >= OVL_STEP:
                w.append(f"{name} ligg {o['median']:+.2f} m frå «{o['layer']}» der dei overlappar (median av {o['n']} punkt). "
                         "Det gir eit trinn i snødjupna ved overgangen – den mjuke overgangen fordeler det over "
                         f"{BLEND_M:.0f} m. Sjekk høgdesystemet om skilnaden er stor.")
            if o["spread"] >= OVL_SPREAD:
                w.append(f"Store lokale skilnader mot «{o['layer']}»: 95 % innanfor ±{o['spread']:.2f} m, største {o['max']:.1f} m. "
                         "Vanlege årsaker: tre eller bygg i det eine laget, eller endra terreng.")
        return w

    def refresh_overlaps(self):
        """Rekn ut samanlikninga for alle lag i bakgrunnen (etter import, sletting, PÅ/AV, prioritet, jamning)."""
        self.gen += 1
        with self.lock:
            self._ovl_gen += 1
            gen = self._ovl_gen

        def job():
            res = {}
            for m in list(self.layers.values()):
                if gen != self._ovl_gen:
                    return
                if m["type"] != "barmark":
                    continue
                try:
                    res[m["id"]] = self._overlap(self._grid(m["id"]), m, exclude=m["id"], samples=800)
                    self._edge(m["id"])        # varm opp kantavstanden før første oppslag
                except Exception:
                    pass
            if gen == self._ovl_gen:
                self.overlaps = res
        threading.Thread(target=job, daemon=True).start()

    # --- opplasting ---
    def analyse(self, tmp_path, filename, hint=None, progress=None, keep_source=False):
        """hint = (lat, lon) til maskina: brukt når ei punktsky manglar koordinatsystem.
        progress(gjort, totalt, fase=None) – framdrift (v1.6.129). keep_source = fila ligg der føraren har ho (lesen frå
        sti, ikkje lasta opp): ho blir aldri flytta eller sletta."""
        ext = Path(filename).suffix.lower()
        if ext in (".tif", ".tiff"):
            grid, info, errors, warns = analyse_geotiff(tmp_path, filename=filename)
            if info.get("big") and not errors:
                return self._keep_big(tmp_path, filename, info, warns, keep_source)
        elif ext == ".dtm":
            grid, info, errors, warns = analyse_topocad(tmp_path)
        elif ext in (".las", ".laz", ".xyz", ".csv", ".txt", ".pxy"):   # eigen LiDAR / punkt (v1.6.95), .pxy (v1.6.128)
            import punktsky as PS
            grid, info, errors, warns = PS.analyse_pointcloud(tmp_path, filename, hint, utm_inverse,
                                                              lambda e: CRS_NAME.get(e, f"EPSG:{e}"), progress=progress)
            if grid is not None:
                info["outline"] = _outline(info)
        else:
            grid, info, errors, warns = None, {"format": ext[1:].upper() or "ukjent"}, [
                "Formatet blir ikkje godteke. Bruk GeoTIFF (.tif) med barmark i EUREF89 UTM 32/33 og NN2000."], []
        token = None
        if grid is not None:
            self._compare(grid, info, warns)
            try:
                info["overlap"] = self._overlap(grid, info)
                warns += self.overlap_warnings(info["overlap"], "Den nye modellen")
            except Exception:
                pass
            token = uuid.uuid4().hex
            with self.lock:
                self.pending = {k: v for k, v in self.pending.items() if time.time() - v["t"] < 3600}
                self.pending[token] = {"grid": grid, "info": info, "warns": warns, "file": filename, "t": time.time()}
        info.pop("outline_utm", None)
        return {"ok": grid is not None, "token": token, "file": filename, "info": info, "errors": errors, "warnings": warns}

    def _compare(self, grid, info, warns, samples=400):
        """Samanlikn den nye modellen med aktive barmarkslag der dei overlappar, og med geoidehøgda der han ligg.
        Skilnad ≈ 0 → høgdene er NN2000. Skilnad ≈ geoidehøgda (ca. 45 m på Sunnmøre) → høgdene er ellipsoidiske.
        Resultatet blir vist ved import, så føraren kan velje rett høgdesystem."""
        try:
            ny, nx = grid.shape
            cy, cx = (info["y0"] - ny * info["dy"] / 2), (info["x0"] + nx * info["dx"] / 2)
            la, lo = utm_inverse(cx, cy, info["zone"])
            N = GEOID.n(la, lo)
            if N is not None:
                info["geoidN"] = round(N, 2)
            if not self.layers:
                return
            rng = np.random.default_rng(1)  # fast frø: same fil gir same samanlikning
            rr, cc = np.nonzero(np.isfinite(grid))
            if not len(rr):
                return
            pick = rng.choice(len(rr), size=min(samples, len(rr)), replace=False)
            diffs, names = [], {}
            for k in pick:
                r, c = int(rr[k]), int(cc[k])
                E, Nn = info["x0"] + (c + 0.5) * info["dx"], info["y0"] - (r + 0.5) * info["dy"]
                la, lo = utm_inverse(E, Nn, info["zone"])
                t = self.height(la, lo)
                if t:
                    diffs.append(float(grid[r, c]) - t["h"])
                    names[t["name"]] = names.get(t["name"], 0) + 1
            if len(diffs) < 20:
                return
            d = float(np.median(diffs))
            spread = float(np.percentile(np.abs(np.asarray(diffs) - d), 90))
            ref = max(names, key=names.get)
            guess = None
            if abs(d) < 2:
                guess = "nn2000"
            elif N is not None and abs(d - N) < 2:
                guess = "ell"
            info["cmp"] = {"layer": ref, "median": round(d, 2), "spread": round(spread, 2), "n": len(diffs), "guess": guess}
            if guess == "ell":
                warns.append(f"Modellen ligg {d:.1f} m over «{ref}» – nesten lik geoidehøgda ({N:.1f} m). Høgdene ser ut til å vere "
                             "ellipsoidiske (rå GPS-høgd). Vel «Ellipsoidiske» ved import, så blir dei gjorde om til NN2000.")
            elif guess == "nn2000":
                warns.append(f"Modellen ligg {d:+.2f} m frå «{ref}» (median av {len(diffs)} punkt) – høgdene ser ut til å vere NN2000.")
            else:
                warns.append(f"Modellen ligg {d:+.1f} m frå «{ref}». Det passar verken med NN2000 eller ellipsoidisk høgd – "
                             "sjekk høgdesystem, einingar og koordinatsystem før import.")
        except Exception as e:  # samanlikninga er berre ei hjelp – aldri ein grunn til at analysen feilar
            warns.append(f"Kunne ikkje samanlikne med andre lag: {e}")

    @staticmethod
    def geoid_grid(info, step_m=100.0):
        """Geoidehøgda N for kvar rute i rutenettet (Kartverket-modellen, grovt utval + bilineær interpolasjon)."""
        ny, nx, dx, dy = info["ny"], info["nx"], info["dx"], info["dy"]
        kx, ky = max(2, int(nx * dx / step_m) + 2), max(2, int(ny * dy / step_m) + 2)
        xs = np.linspace(info["x0"] + dx / 2, info["x0"] + (nx - 0.5) * dx, kx)
        ys = np.linspace(info["y0"] - dy / 2, info["y0"] - (ny - 0.5) * dy, ky)
        coarse = np.empty((ky, kx))
        for j, y in enumerate(ys):
            for i, x in enumerate(xs):
                la, lo = utm_inverse(x, y, info["zone"])
                v = GEOID.n(la, lo)
                if v is None:
                    raise ValueError("Delar av modellen ligg utanfor geoidemodellen til Kartverket – kan ikkje gjere om til NN2000.")
                coarse[j, i] = v
        cx = np.linspace(0, kx - 1, nx)
        cyy = np.linspace(0, ky - 1, ny)
        rows = np.array([np.interp(cx, np.arange(kx), coarse[j]) for j in range(ky)])          # ky × nx
        return np.array([np.interp(cyy, np.arange(ky), rows[:, i]) for i in range(nx)]).T.astype(np.float32)  # ny × nx

    # --- store filer (t.d. Kartverket DTM1 «som kildedata», fleire GB): behald fila og klipp ut eit utsnitt ---
    BIG_TTL = 3 * 3600

    def _big_dir(self):
        d = self.root.parent / "upload"
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("stor-*"):  # rydd gamle
            if time.time() - f.stat().st_mtime > self.BIG_TTL:
                f.unlink(missing_ok=True)
        return d

    def _keep_big(self, tmp_path, filename, info, warns, keep_source=False):
        token = uuid.uuid4().hex
        if keep_source:   # lesen der ho ligg: utsnittet blir klipt rett frå originalfila, som aldri blir flytta
            dst = Path(tmp_path)
        else:
            dst = self._big_dir() / f"stor-{token}{Path(filename).suffix.lower()}"
            shutil.move(str(tmp_path), str(dst))
        with self.lock:
            self.big = {k: v for k, v in getattr(self, "big", {}).items() if time.time() - v["t"] < self.BIG_TTL and Path(v["path"]).exists()}
            self.big[token] = {"path": str(dst), "file": filename, "info": dict(info), "t": time.time()}
        warns = warns + [f"Fila er stor ({info['nx']} × {info['ny']} ruter, {info['area_km2']} km²). SNOWMAN les berre eit utsnitt rundt anlegget."]
        return {"ok": False, "big": True, "bigToken": token, "file": filename, "info": info, "errors": [], "warnings": warns}

    def crop(self, big_token, lat, lon, half_m):
        """Klipp eit kvadrat (± half_m meter rundt lat/lon) ut av ei stor fil og analyser det som ei vanleg fil."""
        with self.lock:
            b = getattr(self, "big", {}).get(big_token)
        if not b or not Path(b["path"]).exists():
            raise ValueError("Den store fila er ikkje lenger tilgjengeleg – last ho opp på nytt.")
        half_m = max(250.0, min(3000.0, float(half_m)))
        zone = b["info"]["zone"]
        E, N = utm_forward(float(lat), float(lon), zone)
        grid, info, errors, warns = analyse_geotiff(b["path"], window=(E - half_m, N - half_m, E + half_m, N + half_m), filename=b["file"])
        token = None
        if grid is not None:
            token = uuid.uuid4().hex
            with self.lock:
                self.pending = {k: v for k, v in self.pending.items() if time.time() - v["t"] < 3600}
                self.pending[token] = {"grid": grid, "info": info, "warns": warns, "file": b["file"], "t": time.time()}
        return {"ok": grid is not None, "token": token, "file": b["file"], "info": info, "errors": errors, "warnings": warns, "cropped": True}

    def import_pending(self, token, name, ltype="barmark", priority=None, replace_id=None, source="", vdatum_confirmed=False,
                       heights=None):
        """heights: "nn2000" (høgdene er NN2000) eller "ell" (ellipsoidiske, EUREF89 – blir gjorde om med geoiden)."""
        with self.lock:
            p = self.pending.get(token)
            if not p:
                raise ValueError("Analysen er utgått – last opp fila på nytt.")
            if heights == "ell":  # eigen skanning med rå GPS-høgd: NN2000 = ellipsoidisk − N
                p["grid"] = p["grid"] - self.geoid_grid(p["info"])
                i = p["info"]
                i.update(vdatum="NN2000 (gjort om frå ellipsoidisk med geoiden)",
                         hmin=float(np.nanmin(p["grid"])), hmax=float(np.nanmax(p["grid"])))
            self.pending.pop(token, None)
            if ltype not in TYPES:
                raise ValueError("Ukjend type terreng.")
            if replace_id:
                if replace_id not in self.layers:
                    raise ValueError("Laget som skulle erstattast finst ikkje.")
                lid, old = replace_id, self.layers[replace_id]
                vdir = self.root / lid / "versjonar" / time.strftime("%Y%m%d-%H%M%S")
                vdir.mkdir(parents=True, exist_ok=True)
                self.grids.pop(lid, None)
                self.edges.pop(lid, None)
                for f in ("grid.npy", "meta.json", "grid_orig.npy"):
                    if (self.root / lid / f).exists():
                        shutil.move(str(self.root / lid / f), str(vdir / f))
                priority, versions = old["priority"], old.get("versions", []) + [vdir.name]
                name = name or old["name"]
            else:
                lid, versions = time.strftime("%Y%m%d") + "-" + uuid.uuid4().hex[:6], []
                if priority is None:
                    priority = max([m["priority"] for m in self.layers.values()] + [0]) + 10
            d = self.root / lid
            d.mkdir(parents=True, exist_ok=True)
            np.save(d / "grid.npy", p["grid"])
            i = p["info"]
            vd = i["vdatum"]
            if vd != "NN2000" and not vd.startswith("NN2000") and vdatum_confirmed:
                vd = "NN2000 (stadfesta)"  # føraren har stadfest høgdesystemet ved import
            self.layers[lid] = {
                "id": lid, "name": name or Path(p["file"]).stem, "type": ltype, "file": p["file"], "source": source,
                "imported": time.strftime("%Y-%m-%d %H:%M"), "priority": int(priority), "active": True,
                "epsg": i["epsg"], "crs": i["crs"], "zone": i["zone"], "vdatum": vd, "res": i["res"],
                "x0": i["x0"], "y0": i["y0"], "dx": i["dx"], "dy": i["dy"], "nx": i["nx"], "ny": i["ny"],
                "hmin": i["hmin"], "hmax": i["hmax"], "valid": i["valid"], "area_km2": i["area_km2"],
                "outline": i["outline"], "warnings": p["warns"], "versions": versions,
            }
            self._save_meta(lid)
            self.refresh_overlaps()
            return self.layers[lid]

    def update(self, lid, **kw):
        with self.lock:
            m = self.layers[lid]
            for k in ("name", "active", "priority", "source"):
                if k in kw and kw[k] is not None:
                    m[k] = kw[k]
            self._save_meta(lid)
            if kw.get("active") is not None or kw.get("priority") is not None or kw.get("name") is not None:
                self.refresh_overlaps()
            return m

    # --- fjern tre og bygg (v1.6.134) ---
    def _swap_grid(self, lid, src):
        """Byt grid.npy med fila src. Det minnekartlagde rutenettet må lukkast først (Windows låser opne filer)."""
        import gc
        self.grids.pop(lid, None)
        self.edges.pop(lid, None)
        gc.collect()
        dst = self.root / lid / "grid.npy"
        for i in range(20):
            try:
                os.replace(src, dst)
                return
            except PermissionError:
                gc.collect()
                time.sleep(0.25)
        raise RuntimeError("Fila til terrenglaget er i bruk – prøv igjen om litt.")

    def area_mask(self, m, shape, poly):
        """Polygon i lat/lon → maske i rutenettet til laget."""
        import punktsky as PS
        cols, rows = [], []
        for lat, lon in poly:
            E, N = utm_forward(float(lat), float(lon), m["zone"])
            cols.append((E - m["x0"]) / m["dx"] - 0.5)
            rows.append((m["y0"] - N) / m["dy"] - 0.5)
        return PS.poly_mask(shape, cols, rows)

    def degrove(self, lid, whole=None, areas=None):
        """Fjern tre og bygg (v1.6.134) og eigne område (v1.6.135). Alltid rekna frå originalen (grid_orig.npy).

        whole = filteret på heile laget. areas = [{"id","kind","poly"}], kind: fjern (filteret berre inni),
        jamn (alt inni blir glatt bakke frå kanten), vern (aldri endra). Rekkjefølgje: fjern → jamn → vern.
        Utan filter og utan område går laget tilbake til originalen."""
        import punktsky as PS
        with self.lock:
            m = self.layers[lid]
            dg = m.get("degrove") or {}
            if whole is None:   # uendra; v1.6.134-lag utan «whole» = heile laget; nytt lag utan argument = heile laget
                whole = bool(dg.get("whole", "areas" not in dg)) if "degrove" in m else areas is None
            whole = bool(whole)
            areas = list(dg.get("areas", [])) if areas is None else list(areas)
            if not whole and not areas:
                if "degrove" in m:
                    return self.degrove_undo(lid)
                return m
            d = self.root / lid
            orig = d / "grid_orig.npy"
            src = orig if orig.exists() else d / "grid.npy"
            g = np.array(np.load(src, mmap_mode="r"), dtype=np.float32)
        masks = {}
        for a in areas:
            M = self.area_mask(m, g.shape, a["poly"])
            if not (M & np.isfinite(g)).any():
                raise ValueError("Området «" + {"fjern": "fjern tre", "jamn": "jamn ut", "vern": "vern"}.get(a["kind"], a["kind"])
                                 + "» ligg utanfor terrenglaget.")
            masks[a["id"]] = M
        out = g.copy()
        fj = [masks[a["id"]] for a in areas if a["kind"] == "fjern"]
        if whole or fj:
            F, _ = PS.ground_filter(g, abs(float(m.get("dx") or m["res"])))
            if whole:
                out = F
            else:
                U = np.logical_or.reduce(fj)
                out[U] = F[U]
        for a in areas:
            if a["kind"] == "jamn":
                out = PS.flatten_area(out, masks[a["id"]])
        for a in areas:
            if a["kind"] == "vern":
                V = masks[a["id"]]
                out[V] = g[V]
        diff = np.abs(out - g)
        changed = np.isfinite(diff) & (diff > 0.05)
        frac = float(changed.sum() / max(np.isfinite(g).sum(), 1))
        with self.lock:
            if not orig.exists():
                shutil.copy2(d / "grid.npy", orig)
            tmp = d / "grid_ny.npy"
            np.save(tmp, out)
            self._swap_grid(lid, tmp)
            m["degrove"] = {"t": time.strftime("%Y-%m-%d %H:%M"), "frac": round(frac * 100, 1),
                            "maxdiff": round(float(np.nanmax(diff)) if np.isfinite(diff).any() else 0.0, 1),
                            "whole": whole, "areas": areas}
            m["hmin"], m["hmax"] = float(np.nanmin(out)), float(np.nanmax(out))
            self._save_meta(lid)
        self.refresh_overlaps()
        return m

    def degrove_undo(self, lid):
        with self.lock:
            m = self.layers[lid]
            d = self.root / lid
            orig = d / "grid_orig.npy"
            if not orig.exists():
                raise ValueError("Laget har ingen original å gå tilbake til.")
            self._swap_grid(lid, orig)
            g = self._grid(lid)
            m.pop("degrove", None)
            m["hmin"], m["hmax"] = float(np.nanmin(g)), float(np.nanmax(g))
            self._save_meta(lid)
        self.refresh_overlaps()
        return m

    # --- terreng frå kontoret (anleggspakke, v1.6.138) ---
    def export_layers(self, only_active=True):
        """Laga som skal med i ei anleggspakke: [(meta, sti til grid.npy)]."""
        with self.lock:
            return [(dict(m), self.root / m["id"] / "grid.npy") for m in self.layers.values()
                    if (m.get("active") or not only_active) and (self.root / m["id"] / "grid.npy").exists()]

    def install_from_package(self, src, backup_dir):
        """Tek i bruk terrenglaga frå kontoret (mappa src: <id>/meta.json + grid.npy).
        - Lag med same id blir bytte ut. Det gamle blir flytta til backup_dir.
        - Lag som kom frå kontoret før, men ikkje er med no, blir flytta til backup_dir.
        - Lokale lag (lagde i maskina) blir slått AV (ikkje sletta) – éi sanning for snødjupna, men dei kan slåast på att.
        Returnerer {"nye", "bytte", "fjerna", "lokale_av"}."""
        import gc
        src, backup_dir = Path(src), Path(backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)
        inn = {}
        for d in sorted(p for p in src.iterdir() if p.is_dir()):
            m = json.loads((d / "meta.json").read_text("utf-8"))
            if m.get("type") not in TYPES or not (d / "grid.npy").exists():
                raise ValueError(f"Terrenglaget {d.name} frå kontoret er ufullstendig.")
            g = np.load(d / "grid.npy", mmap_mode="r")
            if g.shape != (int(m["ny"]), int(m["nx"])):
                raise ValueError(f"Terrenglaget «{m.get('name', d.name)}» har feil storleik.")
            del g
            inn[d.name] = m
        res = {"nye": 0, "bytte": 0, "fjerna": 0, "lokale_av": 0}
        with self.lock:
            for lid, m in list(self.layers.items()):
                if m.get("fraKontor") and lid not in inn:
                    self.grids.pop(lid, None); self.edges.pop(lid, None); self.overlaps.pop(lid, None)
                    gc.collect()
                    shutil.move(str(self.root / lid), str(backup_dir / lid))
                    self.layers.pop(lid)
                    res["fjerna"] += 1
                elif not m.get("fraKontor") and lid not in inn and m.get("active"):
                    m["active"] = False
                    m["avAvKontoret"] = time.strftime("%Y-%m-%d %H:%M")
                    self._save_meta(lid)
                    res["lokale_av"] += 1
            for lid, m in inn.items():
                if lid in self.layers:
                    self.grids.pop(lid, None); self.edges.pop(lid, None)
                    gc.collect()
                    dst = backup_dir / lid
                    if dst.exists():
                        shutil.rmtree(dst, ignore_errors=True)
                    shutil.move(str(self.root / lid), str(dst))
                    res["bytte"] += 1
                else:
                    res["nye"] += 1
                shutil.copytree(src / lid, self.root / lid)
                m = dict(m, fraKontor=True, source="kontoret", active=True)
                m.pop("avAvKontoret", None)
                self.layers[lid] = m
                self._save_meta(lid)
        self.refresh_overlaps()
        return res

    def _ut(self, lid, dst):
        """Flytt eit lag ut av biblioteket (til dst/lid)."""
        import gc
        self.grids.pop(lid, None); self.edges.pop(lid, None); self.overlaps.pop(lid, None)
        gc.collect()
        dst = Path(dst)
        dst.mkdir(parents=True, exist_ok=True)
        if (dst / lid).exists():
            shutil.rmtree(dst / lid, ignore_errors=True)
        shutil.move(str(self.root / lid), str(dst / lid))
        self.layers.pop(lid)

    def _lokale_paa(self):
        n = 0
        for lid, m in self.layers.items():
            if not m.get("fraKontor") and m.get("avAvKontoret"):
                m["active"] = True
                m.pop("avAvKontoret", None)
                self._save_meta(lid)
                n += 1
        return n

    def remove_office(self, backup_dir):
        """v1.6.154: anleggspakka er sletta i maskina – lag frå kontoret blir flytta til backup_dir, og lokale lag som
        kontoret slo av, blir slått på att. Returnerer {"fjerna", "lokale_paa"}."""
        with self.lock:
            ids = [lid for lid, m in self.layers.items() if m.get("fraKontor")]
            for lid in ids:
                self._ut(lid, backup_dir)
            n = self._lokale_paa()
        self.refresh_overlaps()
        return {"fjerna": len(ids), "lokale_paa": n}

    def restore_office(self, fra_backup, til_backup):
        """v1.6.154: angre siste pakke – laga frå kontoret no blir flytta til til_backup, og laga som pakka bytte ut eller
        fjerna (fra_backup, frå install_from_package), blir lagde tilbake. Er det ingen lag frå kontoret att, blir lokale
        lag som kontoret slo av, slått på att. Returnerer {"tilbake", "fjerna", "lokale_paa"}."""
        fra_backup = Path(fra_backup) if fra_backup else None
        with self.lock:
            ids = [lid for lid, m in self.layers.items() if m.get("fraKontor")]
            for lid in ids:
                self._ut(lid, til_backup)
            tilbake = 0
            if fra_backup and fra_backup.is_dir():
                for d in sorted(p for p in fra_backup.iterdir() if (p / "meta.json").exists() and (p / "grid.npy").exists()):
                    if d.name in self.layers:
                        continue
                    shutil.copytree(d, self.root / d.name)
                    self.layers[d.name] = json.loads((self.root / d.name / "meta.json").read_text("utf-8"))
                    tilbake += 1
            n = 0 if any(m.get("fraKontor") for m in self.layers.values()) else self._lokale_paa()
        self.refresh_overlaps()
        return {"tilbake": tilbake, "fjerna": len(ids), "lokale_paa": n}

    def delete(self, lid):
        with self.lock:
            self.layers.pop(lid)
            self.grids.pop(lid, None)
            self.edges.pop(lid, None)
            self.overlaps.pop(lid, None)
            shutil.rmtree(self.root / lid, ignore_errors=True)
        self.refresh_overlaps()

    # --- oppslag ---
    def height(self, lat, lon, ltype="barmark"):
        """Terrenghøgd ved posisjonen. Høgast prioriterte aktive lag med gyldig verdi vinn; nær kanten av laget blir det
        blanda mjukt med laget under (v1.6.136)."""
        if not AVAILABLE:
            return None
        with self.lock:
            layers = sorted((m for m in self.layers.values() if m["active"] and m["type"] == ltype), key=lambda m: -m["priority"])
        stack, top = [], None
        EN = {}
        for m in layers:
            z = m["zone"]
            if z not in EN:
                EN[z] = utm_forward(lat, lon, z)
            v, w = self._point_val(m, *EN[z])
            if v is None:
                continue
            if top is None:
                top = (m, w)
            stack.append((v, w))
            if w >= 1.0:
                break                                 # godt inne i laget: lag under har ingen innverknad
        if not stack:
            return None
        h = None
        for v, w in reversed(stack):                  # lågaste lag først, så blanda oppover (som _compose)
            h = v if h is None else w * v + (1 - w) * h
        m, w = top
        r = {"h": h, "layer": m["id"], "name": m["name"], "res": m["res"], "vdatum": m["vdatum"]}
        if len(stack) > 1 and w < 1.0:
            r["blend"] = round(w, 2)                  # i overgangssona: del av det øvste laget
        return r

    # --- terrengutsnitt til 3D-visinga ---
    def patch(self, lat0, lon0, half=150.0, step=1.0, ltype="barmark"):
        """Høgder i eit kvadratisk rutenett rundt (lat0, lon0) for 3D-visinga.
        Rutenettet er i lokale meter: x mot aust, y mot nord, same flate tilnærming som førarskjermen brukar
        (111 320 m per breiddegrad, 111 320·cos(lat0) per lengdegrad). Rad 0 er nordkanten.
        Høgast prioriterte aktive lag vinn; NaN der ingen lag har data."""
        if not AVAILABLE:
            return None
        n = int(round(2 * half / step)) + 1
        xs = -half + np.arange(n) * step
        X, Y = np.meshgrid(xs, -xs)                     # rad 0 = nord (y = +half)
        r = self.heights_local(lat0, lon0, X, Y, ltype)
        if r is None:
            return None
        return {"lat0": lat0, "lon0": lon0, "half": half, "step": step, "n": n, "h": r[0], "layers": r[1]}

    def heights_local(self, lat0, lon0, X, Y, ltype="barmark"):
        """Høgder i lokale meter (X mot aust, Y mot nord frå (lat0, lon0)) – same flate tilnærming som førarskjermen.
        Høgast prioriterte aktive lag vinn; NaN der ingen lag har data. Returnerer (høgder, lagnamn) eller None.
        Brukt av 3D-visinga og bakgrunnen i rapporten (v1.6.155)."""
        if not AVAILABLE:
            return None
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        mlat, mlon = 111320.0, 111320.0 * math.cos(math.radians(lat0))
        H = np.full(X.shape, np.nan, dtype=np.float32)
        names, stack = [], []
        with self.lock:
            layers = sorted((m for m in self.layers.values() if m["active"] and m["type"] == ltype), key=lambda m: -m["priority"])
        full = np.zeros(X.shape, bool)
        for m in layers:
            # lokal (x, y) → UTM med lineær tilnærming rundt midtpunktet (feil under 1 mm innanfor nokre hundre meter)
            z = m["zone"]
            E0, N0 = utm_forward(lat0, lon0, z)
            Ex, Nx = utm_forward(lat0, lon0 + 10.0 / mlon, z)
            Ey, Ny = utm_forward(lat0 + 10.0 / mlat, lon0, z)
            E = E0 + (Ex - E0) / 10.0 * X + (Ey - E0) / 10.0 * Y
            N = N0 + (Nx - N0) / 10.0 * X + (Ny - N0) / 10.0 * Y
            v, w = self._layer_vals(m, E, N)
            ok = np.isfinite(v)
            if not (ok & ~full).any():
                continue                              # laget er heilt dekt av lag over (eller utanfor)
            stack.append((v, w))
            names.append(m["name"])
            full |= ok & (w >= 1.0)
            if full.all():
                break
        if stack:
            H[:] = self._compose(stack).astype(np.float32)
        if not names:
            return None
        return H, names


class Geoid:
    """Kartverket sin geoidemodell HREF2018B (NN2000 over EUREF89), geoide/no_kv_HREF2018B_NN2000_EUREF89.tif.
    N(lat, lon) i meter; NN2000-høgd = ellipsoidisk høgd − N. © Kartverket, CC BY 4.0 (sjå geoide/LES-MEG.txt)."""

    def __init__(self, path):
        self.path = Path(path)
        self.g = None
        self.err = ""

    def _load(self):
        if self.g is None and not self.err:
            try:
                with tifffile.TiffFile(self.path) as tf:
                    p = tf.pages[0]
                    tags = {t.code: t.value for t in p.tags.values()}
                    a = p.asarray().astype(np.float64)
                sc, tp = tags[33550], tags[33922]
                pt = _geokeys(tags.get(34735)).get(1025) == 2  # PixelIsPoint: tiepunktet er midt i ruta
                self.g = {"a": a, "lon0": tp[3] + (0 if pt else sc[0] / 2), "lat0": tp[4] - (0 if pt else sc[1] / 2), "dlon": sc[0], "dlat": sc[1]}
            except Exception as e:
                self.err = f"Geoidemodellen manglar eller kan ikkje lesast ({e})"
        return self.g

    def n(self, lat, lon):
        g = self._load() if AVAILABLE else None
        if not g or lat is None or lon is None:
            return None
        c, r = (lon - g["lon0"]) / g["dlon"], (g["lat0"] - lat) / g["dlat"]
        c0, r0 = int(math.floor(c)), int(math.floor(r))
        a = g["a"]
        if r0 < 0 or c0 < 0 or r0 + 1 >= a.shape[0] or c0 + 1 >= a.shape[1]:
            return None  # utanfor Noreg
        fc, fr = c - c0, r - r0
        v = (a[r0, c0] * (1 - fc) * (1 - fr) + a[r0, c0 + 1] * fc * (1 - fr) + a[r0 + 1, c0] * (1 - fc) * fr + a[r0 + 1, c0 + 1] * fc * fr)
        return None if not math.isfinite(v) else float(v)


GEOID = Geoid(Path(__file__).resolve().parent / "geoide" / "no_kv_HREF2018B_NN2000_EUREF89.tif")


def nn2000_height(alt, sep, lat, lon, cal=None):
    """NN2000-høgd for antenna, eller None. Alltid via geoiden (v1.6.95, eigaren: «Det skal berre vere geoide»):
    ellipsoidisk høgd = høgd + geoideseparasjon i GGA (rett anten mottakaren sender ellipsoidisk høgd med separasjon 0,
    som RTK-motoren i SNOWMAN, eller høgd over sin eigen geoide med separasjonen ved sida), og NN2000 = ellipsoidisk − N
    frå Kartverket-modellen der maskina er. cal blir ikkje lenger brukt (eldre kall)."""
    if alt is None:
        return None
    N = GEOID.n(lat, lon)
    return None if N is None else alt + (sep or 0.0) - N


def snow_depth(gga_alt, gga_sep, fix, terrain, cal):
    """Rekn ut snødjupne. cal: antZ, zOff, _N (geoidehøgd frå Kartverket-modellen der maskina er), calibrated.
    Høgda er alltid NN2000 = (høgd + separasjon i GGA) − N. Returnerer (djupne eller None, status, detaljar)."""
    if terrain is None:
        return None, "OUTSIDE", {}
    if gga_alt is None:
        return None, "NO_HEIGHT", {}
    N = cal.get("_N")
    if N is None:
        return None, "NO_GEOID", {}
    H = gga_alt + (gga_sep or 0.0) - N
    surface = H - float(cal.get("antZ", 0)) - float(cal.get("zOff", 0))  # høgd der maskina står (snøoverflata)
    raw = surface - terrain["h"]
    det = {"H": round(H, 3), "surface": round(surface, 3), "terrain": round(terrain["h"], 3), "raw": round(raw, 3)}
    if not cal.get("calibrated"):
        return None, "NO_CAL", det
    if fix != "RTK FIX":
        return None, "NO_FIX", det
    if raw < -0.5:
        return None, "NEGATIVE", det  # maskina under terrenget: feil høgdesystem eller kalibrering
    return max(0.0, raw), "OK", det
