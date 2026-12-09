# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""GEO-kalibrering av SNOWMAN Base – kjerna (utan nettside).

Reknar den nøyaktige posisjonen til baseantenna (ARP) med ein statisk baseline mot ein kjend base, same metode som
innmålinga 29.11.2026 (UM980 mot TH, 1 cm):

  1. Rådata-ZIP frå SNOWMAN Base (oppsettsida › System › Rådata): timefiler per kjelde (RTCM 3) og info.json.
  2. Kvar kjelde blir gjord om til RINEX med RTKLIB (convrnx – same som convbin -r rtcm3).
  3. Statisk baseline med RTKLIB (postpos – same som rnx2rtkp): L1+L2, GPS, elevasjonsmaske 15°, fix-and-hold.
     Referansebasen sin posisjon kjem frå 1005/1006 i straumen hans (RINEX-hovudet), eller blir skriven inn.
  4. Svaret er snittet av alle FIX-epokane. Kontroll: kvar time rekna for seg, og GPS + GLONASS i tillegg.

Motor: RTKLIB-EX 2.5 (rtklibexplorer, T. Takasu – BSD-2) via pyrtklib5 (IPNL-POLYU – MIT), installert med pip.
Programmet les berre filer. Det sender aldri noko til mottakarar eller til SNOWMAN Base.
"""
import json
import math
import re
import shutil
import statistics as st
import threading
import time
import zipfile
from pathlib import Path

import geoide

VERSION = "1.0.0"
LOCK = threading.Lock()                 # RTKLIB har globale innstillingar – éi utrekning om gongen
NAMN = re.compile(r"(?:^|/)(?P<kjelde>[^/]+)_(?P<dato>\d{8})_(?P<time>\d{2})\.raw$")
EIGEN_TYPAR = ("seriell", "tcp", "tcp-tenar", "opplasting", "fil")   # eigen mottakar (den som skal målast inn)
GPS, GLO = 1, 4

# Grenser for vurderinga (cm, %, timar)
FIX_OK, FIX_MIN = 95.0, 80.0
TIME_SPREIING_H, TIME_SPREIING_V = 1.5, 3.0
KONTROLL_H, KONTROLL_V = 1.0, 2.0

R = None


def rtklib():
    """Last pyrtklib5. Manglar pakka, blir ho installert med pip (krev nett éin gong)."""
    global R
    if R is None:
        try:
            import pyrtklib5 as m
        except ImportError:
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", "pyrtklib5"])
            import pyrtklib5 as m
        R = m
    return R


# ------------------------------------------------------------------ koordinatar
A_GRS80, F_GRS80 = 6378137.0, 1 / 298.257222101
E2 = F_GRS80 * (2 - F_GRS80)


def ecef_til_geo(x, y, z):
    lon = math.atan2(y, x)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - E2))
    for _ in range(8):
        n = A_GRS80 / math.sqrt(1 - E2 * math.sin(lat) ** 2)
        h = p / math.cos(lat) - n
        lat = math.atan2(z, p * (1 - E2 * n / (n + h)))
    n = A_GRS80 / math.sqrt(1 - E2 * math.sin(lat) ** 2)
    return math.degrees(lat), math.degrees(lon), p / math.cos(lat) - n


def geo_til_ecef(lat, lon, h):
    la, lo = math.radians(lat), math.radians(lon)
    n = A_GRS80 / math.sqrt(1 - E2 * math.sin(la) ** 2)
    return ((n + h) * math.cos(la) * math.cos(lo), (n + h) * math.cos(la) * math.sin(lo), (n * (1 - E2) + h) * math.sin(la))


def utm(lat, lon, sone=32):
    """EUREF89 (GRS80) → UTM-sone (Krüger-rekkje, under 1 mm feil i Noreg). Returnerer (nord, aust)."""
    a, f = A_GRS80, F_GRS80
    k0, lon0 = 0.9996, math.radians(sone * 6 - 183)
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    al = [n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16, 13 * n ** 2 / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240]
    la, lo = math.radians(lat), math.radians(lon)
    t = math.sinh(math.atanh(math.sin(la)) - 2 * math.sqrt(n) / (1 + n) * math.atanh(2 * math.sqrt(n) / (1 + n) * math.sin(la)))
    xi, eta = math.atan2(t, math.cos(lo - lon0)), math.atanh(math.sin(lo - lon0) / math.sqrt(1 + t * t))
    x = eta + sum(al[j] * math.cos(2 * (j + 1) * xi) * math.sinh(2 * (j + 1) * eta) for j in range(3))
    y = xi + sum(al[j] * math.sin(2 * (j + 1) * xi) * math.cosh(2 * (j + 1) * eta) for j in range(3))
    return k0 * A * y, 500000 + k0 * A * x


def enu(ref, p):
    """Skilnad p − ref i meter (nord, aust, opp). ref/p = (lat, lon, h)."""
    rn = A_GRS80 / math.sqrt(1 - E2 * math.sin(math.radians(ref[0])) ** 2)
    rm = rn * (1 - E2) / (1 - E2 * math.sin(math.radians(ref[0])) ** 2)
    return (math.radians(p[0] - ref[0]) * rm, math.radians(p[1] - ref[1]) * rn * math.cos(math.radians(ref[0])),
            p[2] - ref[2])


def avstand(a, b):
    xa, xb = geo_til_ecef(*a), geo_til_ecef(*b)
    return math.dist(xa, xb)


# ------------------------------------------------------------------ ZIP frå SNOWMAN Base
def les_zip(sti):
    """Innhaldet i rådata-ZIP-fila: info.json og timefilene per kjelde."""
    with zipfile.ZipFile(sti) as z:
        info = {}
        if "info.json" in z.namelist():
            try:
                info = json.loads(z.read("info.json").decode("utf-8"))
            except ValueError:
                info = {}
        kjelder = {}
        for m in z.infolist():
            g = NAMN.search(m.filename)
            if not g or m.file_size == 0:
                continue
            start = time.mktime(time.strptime(g["dato"] + g["time"], "%Y%m%d%H")) - time.timezone
            kjelder.setdefault(g["kjelde"], []).append({"fil": m.filename, "start": start, "bytes": m.file_size})
    meta = {k.get("namn"): k for k in info.get("kjelder", []) if isinstance(k, dict)}
    ut = []
    for namn, filer in sorted(kjelder.items()):
        filer.sort(key=lambda f: f["start"])
        m = meta.get(namn, {})
        ut.append({"namn": namn, "type": m.get("type", ""), "kjelde": m.get("kjelde", ""), "aktiv": m.get("aktiv"),
                   "base": m.get("base"), "system": m.get("system"), "timar": len(filer),
                   "fra": filer[0]["start"], "til": filer[-1]["start"] + 3600,
                   "mb": round(sum(f["bytes"] for f in filer) / 1e6, 1), "filer": filer})
    return {"info": info, "kjelder": ut}


def foreslaa(kjelder):
    """Vel kjelder: eigen mottakar (skal målast inn) og referanse (relé frå ein kjend base, t.d. TH eller CPOS)."""
    eigen = [k for k in kjelder if k["type"] in EIGEN_TYPAR] or [k for k in kjelder if k["type"] != "ntrip"]
    ref = [k for k in kjelder if k["type"] == "ntrip"]
    if not eigen and len(kjelder) >= 2:
        eigen = kjelder[:1]
    rover = eigen[0]["namn"] if eigen else None
    ref = [k for k in (ref or kjelder) if k["namn"] != rover]
    return rover, (ref[0]["namn"] if ref else None)


# ------------------------------------------------------------------ RTKLIB
def trygt(namn):
    """Filnamn utan æøå og mellomrom – RTKLIB opnar filer med C-biblioteket, som ikkje toler alt på Windows."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(namn)) or "x"


def _tid(sek):
    p = rtklib()
    t = time.gmtime(sek)
    a = p.Arr1Ddouble(6)
    for i, v in enumerate((t.tm_year, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec)):
        a[i] = v
    return p.epoch2time(a)


def til_rinex(zipsti, kjelde, mappe):
    """Set saman timefilene til éi RTCM-fil og gjer ho om til RINEX 3.04 (obs + nav). Returnerer (obs, nav)."""
    p = rtklib()
    fn = trygt(kjelde["namn"])
    raw = mappe / f"{fn}.rtcm3"
    with zipfile.ZipFile(zipsti) as z, open(raw, "wb") as ut:
        for f in kjelde["filer"]:
            with z.open(f["fil"]) as inn:
                shutil.copyfileobj(inn, ut, 1 << 20)
    o = p.rnxopt_t()
    for i in range(p.RNX_NUMSYS):
        for j in range(p.MAXCODE):
            o.mask[i, j] = "1"
    o.rnxver = 304
    o.obstype = p.OBSTYPE_PR | p.OBSTYPE_CP
    o.navsys = p.SYS_GPS | p.SYS_GLO | p.SYS_GAL | p.SYS_QZS | p.SYS_SBS | p.SYS_CMP | p.SYS_IRN
    o.ttol = 0.005
    o.freqtype = p.FREQTYPE_L1 | p.FREQTYPE_L2 | p.FREQTYPE_L3 | p.FREQTYPE_L4 | p.FREQTYPE_L5 | p.FREQTYPE_L6
    o.trtcm = _tid(kjelde["filer"][0]["start"])
    obs, nav = mappe / f"{fn}.obs", mappe / f"{fn}.nav"
    with LOCK:
        ok = p.convrnx(p.STRFMT_RTCM3, o, str(raw), [str(obs), str(nav), "", "", "", "", "", "", ""])
    if not ok or not obs.exists() or obs.stat().st_size < 2000:
        raise RuntimeError(f"Fann ingen observasjonar (RTCM MSM) i rådata frå «{kjelde['namn']}».")
    return obs, nav


def rinex_pos(obs):
    """APPROX POSITION XYZ i RINEX-hovudet (= 1005/1006 frå straumen) som (lat, lon, h), eller None."""
    with open(obs, encoding="latin-1") as f:
        for linje in f:
            if "APPROX POSITION XYZ" in linje:
                xyz = [float(v) for v in linje[:60].split()[:3]]
                return ecef_til_geo(*xyz) if any(xyz) else None
            if "END OF HEADER" in linje:
                return None
    return None


def rinex_tid(obs):
    """(første, siste) epoke i RINEX-fila som sekund (UTC/GPST, berre til visning og timedeling)."""
    fyrst = sist = None
    with open(obs, encoding="latin-1") as f:
        for linje in f:
            if linje.startswith(">"):
                v = linje[1:].split()
                s = int(float(v[5]))
                t = time.mktime((int(v[0]), int(v[1]), int(v[2]), int(v[3]), int(v[4]), s, 0, 0, 0)) - time.timezone
                fyrst = fyrst if fyrst is not None else t
                sist = t
    return fyrst, sist


def konfig(navsys, refpos=None):
    """RTKLIB-innstillingane – dei same som innmålinga 29.11 (rnx2rtkp, statisk)."""
    linjer = ["pos1-posmode       =static", "pos1-frequency     =l1+l2", "pos1-soltype       =combined",
              "pos1-elmask        =15", "pos1-dynamics      =off", "pos1-tidecorr      =off",
              "pos1-ionoopt       =brdc", "pos1-tropopt       =saas", "pos1-sateph        =brdc",
              f"pos1-navsys        ={navsys}", "pos2-armode        =fix-and-hold",
              f"pos2-gloarmode     ={'on' if navsys & GLO else 'off'}", "pos2-arthres       =3",
              "pos2-arminfix      =10", "pos2-elmaskhold    =15", "out-solformat      =llh", "out-outhead        =on",
              "out-timesys        =gpst", "out-timeform       =hms", "out-timendec       =3",
              "out-height         =ellipsoidal", "out-solstatic      =all"]
    if refpos:
        linjer += ["ant2-postype       =llh", f"ant2-pos1          ={refpos[0]:.10f}",
                   f"ant2-pos2          ={refpos[1]:.10f}", f"ant2-pos3          ={refpos[2]:.4f}"]
    else:
        linjer.append("ant2-postype       =rinexhead")
    return "\n".join(linjer) + "\n"


def baseline(rov_obs, ref_obs, navar, mappe, namn, navsys=GPS, refpos=None, fra=None, til=None):
    """Statisk baseline (postpos). Returnerer liste med epokar {t, lat, lon, h, q, ns}."""
    p = rtklib()
    conf = mappe / f"{namn}.conf"
    conf.write_text(konfig(navsys, refpos), encoding="ascii")
    pos = mappe / f"{namn}.pos"
    with LOCK:
        po, so, fo = p.prcopt_t(), p.solopt_t(), p.filopt_t()
        p.resetsysopts()
        if not p.loadopts(str(conf), p.sysopts[0]):
            raise RuntimeError("Kunne ikkje lese RTKLIB-innstillingane.")
        p.getsysopts(po, so, fo)
        ts = _tid(fra) if fra else p.gtime_t()
        te = _tid(til) if til else p.gtime_t()
        filer = [str(rov_obs), str(ref_obs)] + [str(n) for n in navar if Path(n).exists()]
        p.postpos(ts, te, 0.0, 0.0, po, so, fo, filer, len(filer), str(pos), "", "")
    ep = []
    if pos.exists():
        for linje in pos.read_text(encoding="latin-1").splitlines():
            if linje.startswith("%") or not linje.strip():
                continue
            v = linje.split()
            try:
                ep.append({"t": v[0] + " " + v[1], "lat": float(v[2]), "lon": float(v[3]), "h": float(v[4]),
                           "q": int(v[5]), "ns": int(v[6])})
            except (ValueError, IndexError):
                pass
    return ep


def snitt(ep):
    fix = [e for e in ep if e["q"] == 1]
    if not fix:
        return None
    m = (st.fmean(e["lat"] for e in fix), st.fmean(e["lon"] for e in fix), st.fmean(e["h"] for e in fix))
    d = [enu(m, (e["lat"], e["lon"], e["h"])) for e in fix]
    sd = tuple(st.pstdev(x[i] for x in d) if len(d) > 1 else 0.0 for i in range(3))
    return {"lat": m[0], "lon": m[1], "h": m[2], "n": len(fix), "av": len(ep),
            "fix": 100.0 * len(fix) / len(ep) if ep else 0.0, "sd": sd}


# ------------------------------------------------------------------ heile utrekninga
def rekn(zipsti, rover=None, ref=None, refpos=None, utmappe=None, steg=lambda tekst, prosent: None):
    """Heile GEO-kalibreringa. refpos = (lat, lon, h) for referansebasen, eller None = frå straumen (1005/1006).
    Returnerer resultatet som dict og skriv rapport.html, rapport.txt og resultat.json i utmappa."""
    zipsti = Path(zipsti)
    data = les_zip(zipsti)
    kj = {k["namn"]: k for k in data["kjelder"]}
    if len(kj) < 2:
        raise RuntimeError("ZIP-fila må ha rådata frå to kjelder samtidig: eigen base og ein referanse (t.d. TH).")
    fr, fref = foreslaa(data["kjelder"])
    rover, ref = rover or fr, ref or fref
    if rover not in kj or ref not in kj or rover == ref:
        raise RuntimeError("Vel to ulike kjelder: eigen base og referansen.")
    stamp = time.strftime("%Y%m%d-%H%M%S")
    mappe = Path(utmappe or Path(__file__).resolve().parent / "resultat") / f"{stamp}_{trygt(data['info'].get('mountpoint') or 'base')}"
    mappe.mkdir(parents=True, exist_ok=True)

    steg(f"Gjer om «{rover}» til RINEX …", 5)
    r_obs, r_nav = til_rinex(zipsti, kj[rover], mappe)
    steg(f"Gjer om «{ref}» til RINEX …", 15)
    b_obs, b_nav = til_rinex(zipsti, kj[ref], mappe)
    navar = [b_nav, r_nav]
    ref_straum = rinex_pos(b_obs)
    eigen_straum = rinex_pos(r_obs)
    refbrukt = tuple(refpos) if refpos else ref_straum
    if not refbrukt:
        raise RuntimeError(f"«{ref}» sender ingen baseposisjon (1005/1006). Skriv inn koordinaten til referansebasen.")
    r0, r1 = rinex_tid(r_obs)
    b0, b1 = rinex_tid(b_obs)
    fra, til = max(r0, b0), min(r1, b1)
    if til - fra < 600:
        raise RuntimeError("Kjeldene har under 10 minutt med data samtidig.")

    steg("Statisk baseline, GPS (hovudløysinga) …", 25)
    ep = baseline(r_obs, b_obs, navar, mappe, "gps", GPS, refpos)
    hoved = snitt(ep)
    if not hoved:
        raise RuntimeError("RTKLIB fann ingen FIX. Sjekk at begge kjeldene sender MSM4/MSM7 og at det er nok data.")
    m = (hoved["lat"], hoved["lon"], hoved["h"])

    steg("Kontroll: GPS + GLONASS …", 45)
    kontroll = snitt(baseline(r_obs, b_obs, navar, mappe, "gps-glonass", GPS | GLO, refpos))

    timar = []
    t = fra - (fra % 3600)
    timeliste = []
    while t < til:
        a, b = max(t, fra), min(t + 3600, til)
        if b - a >= 1200:
            timeliste.append((a, b))
        t += 3600
    for i, (a, b) in enumerate(timeliste):
        steg(f"Kontroll: time {i + 1} av {len(timeliste)} rekna for seg …", 55 + int(40 * i / max(1, len(timeliste))))
        s = snitt(baseline(r_obs, b_obs, navar, mappe, f"time{i + 1}", GPS, refpos, a, b))
        timar.append({"fra": a, "til": b, "s": s, "d": enu(m, (s["lat"], s["lon"], s["h"])) if s else None})

    steg("Skriv rapporten …", 97)
    res = vurder(data, rover, ref, refpos, refbrukt, ref_straum, eigen_straum, hoved, kontroll, timar, fra, til)
    res["mappe"] = str(mappe)
    (mappe / "resultat.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    (mappe / "rapport.txt").write_text(tekstrapport(res), encoding="utf-8")
    (mappe / "rapport.html").write_text(htmlrapport(res), encoding="utf-8")
    for f in mappe.glob("*.rtcm3"):          # kjeldefilene ligg i ZIP-fila – spar plass
        f.unlink()
    steg("Ferdig", 100)
    return res


def vurder(data, rover, ref, refpos, refbrukt, ref_straum, eigen_straum, hoved, kontroll, timar, fra, til):
    m = (hoved["lat"], hoved["lon"], hoved["h"])
    N = geoide.n(m[0], m[1])
    nord, aust = utm(m[0], m[1], 32)
    base_km = avstand(refbrukt, m) / 1000
    timar_ok = [x for x in timar if x["d"]]
    spr_h = max((math.hypot(x["d"][0], x["d"][1]) * 100 for x in timar_ok), default=None)
    spr_v = max((abs(x["d"][2]) * 100 for x in timar_ok), default=None)
    kd = enu(m, (kontroll["lat"], kontroll["lon"], kontroll["h"])) if kontroll else None
    lengd_t = (til - fra) / 3600
    stasjon = None
    for k in data["info"].get("kjelder", []):
        if isinstance(k, dict) and k.get("namn") == rover and isinstance(k.get("base"), dict):
            stasjon = k["base"].get("station")
    punkt = []          # (nivå, tekst): ok / atvaring / feil

    def p(niva, tekst):
        punkt.append({"niva": niva, "tekst": tekst})

    p("ok" if hoved["fix"] >= FIX_OK else "atvaring" if hoved["fix"] >= FIX_MIN else "feil",
      f"FIX i {hoved['fix']:.1f} % av {hoved['av']} epokar (krav {FIX_OK:.0f} %).")
    treng = 2.0 if base_km <= 5 else 3.0 if base_km <= 15 else 4.0
    p("ok" if lengd_t >= treng else "atvaring",
      f"{lengd_t:.1f} timar data samtidig (tilrådd minst {treng:.0f} t ved {base_km:.1f} km baseline).")
    if spr_h is not None and len(timar_ok) >= 2:
        p("ok" if spr_h <= TIME_SPREIING_H and spr_v <= TIME_SPREIING_V else "atvaring",
          f"Timane rekna kvar for seg: største avvik {spr_h:.1f} cm i plan og {spr_v:.1f} cm i høgd "
          f"(grense {TIME_SPREIING_H} / {TIME_SPREIING_V} cm).")
    else:
        p("atvaring", "For få heile timar til å kontrollere timane mot kvarandre.")
    if kd:
        kh, kv = math.hypot(kd[0], kd[1]) * 100, abs(kd[2]) * 100
        p("ok" if kh <= KONTROLL_H and kv <= KONTROLL_V else "atvaring",
          f"GPS + GLONASS gir same punkt innanfor {kh:.1f} cm i plan og {kv:.1f} cm i høgd "
          f"(grense {KONTROLL_H} / {KONTROLL_V} cm).")
    else:
        p("atvaring", "Kontrollen med GPS + GLONASS gav ingen FIX.")
    if base_km > 20:
        p("atvaring", f"Lang baseline ({base_km:.1f} km). Bruk ein nærare referanse eller CPOS.")
    if refpos:
        p("ok", "Referansekoordinaten er skriven inn for hand.")
    else:
        p("ok", f"Referansekoordinaten er henta frå straumen til «{ref}» (1005/1006).")
    niva = "feil" if any(x["niva"] == "feil" for x in punkt) else "atvaring" if any(
        x["niva"] == "atvaring" for x in punkt) else "ok"
    sjolv = None
    if eigen_straum:
        d = enu(m, eigen_straum)
        sjolv = {"lat": eigen_straum[0], "lon": eigen_straum[1], "h": eigen_straum[2], "dn": d[0], "de": d[1], "du": d[2]}
    sid = stasjon if stasjon not in (None, 0, "0") else "<stasjons-ID, t.d. 980>"
    return {
        "program": "SNOWMAN Base – GEO-kalibrering", "versjon": VERSION, "laga": time.time(),
        "mountpoint": data["info"].get("mountpoint"), "base_versjon": data["info"].get("versjon"),
        "rover": rover, "ref": ref, "fra": fra, "til": til, "timar_data": lengd_t,
        "punkt": {"lat": m[0], "lon": m[1], "h": m[2], "nn2000": (m[2] - N) if N is not None else None, "N": N,
                  "utm32_nord": nord, "utm32_aust": aust, "sd": hoved["sd"]},
        "fix": hoved["fix"], "epokar": hoved["av"], "baseline_km": base_km,
        "ref_pos": {"lat": refbrukt[0], "lon": refbrukt[1], "h": refbrukt[2], "kjelde": "hand" if refpos else "straum"},
        "sjolvinnmaling": sjolv, "kontroll_gps_glonass": kd, "timar": [
            {"fra": x["fra"], "til": x["til"], "fix": x["s"]["fix"] if x["s"] else 0,
             "dn": x["d"][0] if x["d"] else None, "de": x["d"][1] if x["d"] else None,
             "du": x["d"][2] if x["d"] else None} for x in timar],
        "vurdering": niva, "kontrollpunkt": punkt, "stasjon": stasjon,
        "kommandoar": ["CONFIG UNDULATION 0.0", f"MODE BASE {sid} {m[0]:.9f} {m[1]:.9f} {m[2]:.3f}", "SAVECONFIG"],
    }


VURD = {"ok": "GODKJEND – koordinaten kan leggjast inn",
        "atvaring": "BRUK MED VARSEMD – sjå åtvaringane",
        "feil": "IKKJE BRUK – mål på nytt"}


def _t(s):
    return time.strftime("%d.%m.%Y %H:%M", time.gmtime(s)) + " UTC"


def tekstrapport(r):
    pk = r["punkt"]
    L = [f"{r['program']} {r['versjon']} – rapport {time.strftime('%d.%m.%Y %H:%M', time.localtime(r['laga']))}",
         "=" * 78, f"Mountpoint: {r['mountpoint']}   Eigen base: {r['rover']}   Referanse: {r['ref']}",
         f"Data samtidig: {_t(r['fra'])} – {_t(r['til'])} ({r['timar_data']:.1f} t)", "",
         f"VURDERING: {VURD[r['vurdering']]}", ""]
    L += [f"  [{ {'ok': 'OK', 'atvaring': '!!', 'feil': 'FEIL'}[x['niva']] }] {x['tekst']}" for x in r["kontrollpunkt"]]
    L += ["", "KOORDINAT FOR BASEANTENNA (ARP), i same referanse som referansebasen:",
          f"  Breidd     {pk['lat']:.9f}", f"  Lengd      {pk['lon']:.9f}",
          f"  Høgd       {pk['h']:.3f} m (ellipsoidisk, EUREF89)"]
    if pk["nn2000"] is not None:
        L.append(f"  NN2000     {pk['nn2000']:.3f} m (geoidehøgd N {pk['N']:.3f} m, Kartverket HREF2018B)")
    L += [f"  UTM 32     N {pk['utm32_nord']:.3f}   Aust {pk['utm32_aust']:.3f}",
          f"  Spreiing   {pk['sd'][0] * 100:.1f} cm N, {pk['sd'][1] * 100:.1f} cm Ø, {pk['sd'][2] * 100:.1f} cm H (standardavvik)",
          f"  Baseline   {r['baseline_km'] * 1000:.1f} m til referansen", "",
          "KOMMANDOAR TIL UM980 (UPrecise, éin om gongen, vent på OK):"] + [f"  {k}" for k in r["kommandoar"]]
    L += ["", "SNOWMAN Base › Mountpoints › Endre › Innmålt basepunkt:",
          f"  Breiddegrad {pk['lat']:.9f}   Lengdegrad {pk['lon']:.9f}   Ellipsoidisk høgd {pk['h']:.3f}"]
    if r["sjolvinnmaling"]:
        s = r["sjolvinnmaling"]
        L += ["", f"Posisjonen basen sende før (1005/1006) avvik frå den nye med {s['dn'] * 100:+.1f} cm N, "
                  f"{s['de'] * 100:+.1f} cm Ø, {s['du'] * 100:+.1f} cm H."]
    L += ["", "Timane rekna kvar for seg (avvik frå svaret):"]
    for x in r["timar"]:
        if x["dn"] is None:
            L.append(f"  {_t(x['fra'])}: ingen FIX")
        else:
            L.append(f"  {_t(x['fra'])}: {x['dn'] * 100:+5.1f} cm N {x['de'] * 100:+5.1f} cm Ø {x['du'] * 100:+5.1f} cm H"
                     f"   (FIX {x['fix']:.0f} %)")
    rp = r["ref_pos"]
    L += ["", f"Referansebasen: {rp['lat']:.9f} {rp['lon']:.9f} h {rp['h']:.3f} "
              f"({'skriven inn' if rp['kjelde'] == 'hand' else 'frå 1005/1006 i straumen'})",
          "Metode: RTKLIB statisk, L1+L2, GPS, 15°, fix-and-hold, snitt av FIX-epokane. Kontroll: kvar time for seg, "
          "og GPS+GLONASS.", "Koordinaten gjeld berre der antenna står no. Blir antenna flytt, må ho målast inn på nytt."]
    return "\n".join(L) + "\n"


def htmlrapport(r):
    import html
    tekst = html.escape(tekstrapport(r))
    farge = {"ok": "#16a34a", "atvaring": "#d97706", "feil": "#dc2626"}[r["vurdering"]]
    return f"""<!DOCTYPE html><html lang="nn"><head><meta charset="utf-8"><title>GEO-kalibrering – rapport</title>
<style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#0b1a2a}}
h1{{margin:0}}.v{{background:{farge};color:#fff;padding:12px 16px;border-radius:8px;font-weight:700;margin:16px 0}}
pre{{background:#f4f7fb;padding:16px;border-radius:8px;white-space:pre-wrap;font-size:13px}}</style></head><body>
<h1>SNOWMAN</h1><div>by Alpindata · Base · GEO-kalibrering</div>
<div class="v">{html.escape(VURD[r['vurdering']])}</div><pre>{tekst}</pre></body></html>"""
