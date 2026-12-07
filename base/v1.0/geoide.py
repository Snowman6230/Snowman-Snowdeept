"""Geoidehøgd N for NN2000 (Kartverket HREF2018B_NN2000_EUREF89) – berre standardbiblioteket.

geoide/href2018b.bin er same rutenett som pc/v1.6/geoide/no_kv_HREF2018B_NN2000_EUREF89.tif, lagra som
N i millimeter (uint16, 65535 = utanfor modellen) og zlib-pakka, så Base slepp tifffile/imagecodecs/numpy
på Pi-en. NN2000-høgd = ellipsoidisk høgd (EUREF89) − N. © Kartverket, CC BY 4.0 (sjå geoide/LES-MEG.txt).
"""
import math
import struct
import zlib
from array import array
from pathlib import Path

PATH = Path(__file__).resolve().parent / "geoide" / "href2018b.bin"
_g = None


def _load():
    global _g
    if _g is None:
        try:
            raw = PATH.read_bytes()
            magic, rows, cols, lon0, lat0, dlon, dlat = struct.unpack_from("<4sHHdddd", raw)
            if magic != b"GEO1":
                raise ValueError("ukjent format")
            a = array("H")
            a.frombytes(zlib.decompress(raw[struct.calcsize("<4sHHdddd"):]))
            if len(a) != rows * cols:
                raise ValueError("feil storleik")
            _g = {"a": a, "rows": rows, "cols": cols, "lon0": lon0, "lat0": lat0, "dlon": dlon, "dlat": dlat}
        except Exception:
            _g = False
    return _g


def n(lat, lon):
    """Geoidehøgd N i meter (bilineær interpolasjon), eller None utanfor Noreg / utan modell."""
    g = _load()
    if not g or lat is None or lon is None:
        return None
    c, r = (lon - g["lon0"]) / g["dlon"], (g["lat0"] - lat) / g["dlat"]
    c0, r0 = int(math.floor(c)), int(math.floor(r))
    if r0 < 0 or c0 < 0 or r0 + 1 >= g["rows"] or c0 + 1 >= g["cols"]:
        return None
    a, w = g["a"], g["cols"]
    v = [a[(r0 + i) * w + c0 + j] for i in (0, 1) for j in (0, 1)]
    if 65535 in v:
        return None
    fc, fr = c - c0, r - r0
    mm = v[0] * (1 - fc) * (1 - fr) + v[1] * fc * (1 - fr) + v[2] * (1 - fc) * fr + v[3] * fc * fr
    return mm / 1000.0
