# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Nedlasting av rådatalogg som ZIP (Base 1.5).

Kvifor: innmåling av basepunktet (statisk baseline mot ein annan base, eller PPP) og feilsøking krev rådata frå
kjeldene. Dei ligg i data/radata/<mountpoint>/<dato>/<kjelde>_<dato>_<time>.raw (éi fil per kjelde per time, UTC).

Slik:
  GET  /api/v1/radata                 oversikt: mountpoints, kjelder og timar som finst, med storleik
  POST /api/v1/radata/billett         {mountpoint, timar | fra/til (unix), kjelder?} → {billett, filer, mb}
  GET  /api/v1/radata.zip?billett=…   ZIP-fila (billetten gjeld éin gong i 2 min)

Billetten finst fordi nettlesaren ikkje kan sende innlogginga (Bearer) med ei vanleg nedlasting. Han blir laga av
ein innlogga administrator, gjeld éi nedlasting av akkurat det utvalet, og går ut etter 2 minutt.
I ZIP-fila ligg også LES-MEG.txt og info.json: versjon, tidsrom, kjeldene, sist kjende baseposisjon og stasjons-ID
per kjelde – det som trengst for å rekne baseline utan å spørje.
"""
import calendar
import json
import re
import secrets
import tempfile
import threading
import time
import zipfile
from pathlib import Path

from konfig import VERSION

NAMN = re.compile(r"^(?P<kjelde>.+)_(?P<dato>\d{8})_(?P<time>\d{2})\.raw$")
BILLETT_S = 120
MAKS_MB = 2000          # vern mot at nokon lastar ned månader med data frå ein Pi på mobilnett


def hour_start(dato, t):
    return calendar.timegm(time.strptime(dato + t, "%Y%m%d%H"))     # filnamna er i UTC


def scan(folder):
    """Alle rådatafiler: [{mountpoint, kjelde, start (UTC epoke), bytes, sti}] sortert etter tid."""
    out = []
    root = Path(folder)
    if not root.is_dir():
        return out
    for p in root.glob("*/*/*.raw"):
        m = NAMN.match(p.name)
        if not m:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            continue
        out.append({"mountpoint": p.parent.parent.name, "kjelde": m["kjelde"],
                    "start": hour_start(m["dato"], m["time"]), "bytes": size, "sti": p})
    out.sort(key=lambda x: (x["start"], x["mountpoint"], x["kjelde"]))
    return out


def overview(folder):
    """Per mountpoint: kjelder, første og siste time, tal filer og MB – til oppsettsida."""
    mp = {}
    for f in scan(folder):
        d = mp.setdefault(f["mountpoint"], {"mountpoint": f["mountpoint"], "kjelder": {}, "fra": f["start"],
                                            "til": f["start"] + 3600, "filer": 0, "bytes": 0})
        k = d["kjelder"].setdefault(f["kjelde"], {"filer": 0, "bytes": 0, "fra": f["start"], "til": f["start"] + 3600})
        for x in (d, k):
            x["filer"] += 1
            x["bytes"] += f["bytes"]
            x["fra"] = min(x["fra"], f["start"])
            x["til"] = max(x["til"], f["start"] + 3600)
    for d in mp.values():
        d["mb"] = round(d.pop("bytes") / 1e6, 1)
        d["kjelder"] = [{"kjelde": k, "filer": v["filer"], "mb": round(v["bytes"] / 1e6, 1), "fra": v["fra"],
                         "til": v["til"]} for k, v in sorted(d["kjelder"].items())]
    return sorted(mp.values(), key=lambda x: x["mountpoint"])


def select(folder, mountpoint, fra=None, til=None, kjelder=None):
    """Filene i utvalet. Ei timefil er med når timen overlappar [fra, til)."""
    fra = float(fra) if fra is not None else 0
    til = float(til) if til is not None else time.time() + 3600
    ks = set(kjelder or [])
    return [f for f in scan(folder) if f["mountpoint"] == mountpoint and f["start"] + 3600 > fra
            and f["start"] < til and (not ks or f["kjelde"] in ks)]


class Billettar:
    """Eingongsbillettar for nedlasting (2 min)."""

    def __init__(self):
        self.lock = threading.Lock()
        self.items = {}

    def new(self, sel):
        tok = secrets.token_urlsafe(24)
        with self.lock:
            now = time.time()
            self.items = {k: v for k, v in self.items.items() if v[0] > now}
            self.items[tok] = (now + BILLETT_S, sel)
        return tok

    def take(self, tok):
        with self.lock:
            v = self.items.pop(str(tok or ""), None)
        return v[1] if v and v[0] > time.time() else None


def les_meg(info):
    t = lambda x: time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(x))
    linjer = [f"SNOWMAN Base {info['versjon']} – rådata frå mountpoint {info['mountpoint']}",
              f"Tidsrom: {t(info['fra'])} – {t(info['til'])}   Laga: {t(info['laga'])}", "",
              "Filene: radata/<dato>/<kjelde>_<dato>_<time>.raw – éi fil per kjelde per time (UTC), slik kjelda sende",
              "dei (RTCM 3, eventuelt med Unicore- eller u-blox-data). Konverter med RTKLIB, t.d.:",
              "  convbin -r rtcm3 -tr <yyyy/mm/dd hh:mm:ss> -o ut.obs -n ut.nav <fil>.raw", "",
              "Kjelder (sist kjende baseposisjon frå 1005/1006):"]
    for k in info["kjelder"]:
        b = k.get("base") or {}
        pos = (f"stasjon {b.get('station')}, {b.get('lat')}, {b.get('lon')}, h {b.get('h')} m (ellipsoidisk)"
               if b else "ingen baseposisjon")
        linjer.append(f"  {k['namn']} ({k.get('type', '?')}, {k.get('kjelde', '')}): {pos}")
    linjer += ["", "Same opplysningar som maskinlesbar JSON: info.json.",
               "Innloggingar og passord er ikkje med i denne fila."]
    return "\n".join(linjer) + "\n"


def build(base, sel, dest_dir):
    """Lag ZIP-fila for utvalet i dest_dir. Returnerer (sti, filnamn)."""
    files = select(base.rawlog.folder, sel["mountpoint"], sel.get("fra"), sel.get("til"), sel.get("kjelder"))
    m = base.mounts.get(sel["mountpoint"])
    kjelder = []
    if m:
        for s in m.sources:
            st = s.status()
            kjelder.append({"namn": s.name, "type": s.kind, "kjelde": st.get("kjelde", ""),
                            "base": st.get("base"), "system": st.get("systems"),
                            "aktiv": m.active is s})
    fra = min((f["start"] for f in files), default=time.time())
    til = max((f["start"] + 3600 for f in files), default=time.time())
    info = {"program": "SNOWMAN Base", "versjon": VERSION, "mountpoint": sel["mountpoint"],
            "laga": time.time(), "fra": fra, "til": min(til, time.time()), "kjelder": kjelder,
            "innmalt": (m.cfg.get("innmalt") if m else None),
            "filer": [{"fil": f"radata/{f['sti'].parent.name}/{f['sti'].name}", "kjelde": f["kjelde"],
                       "start": f["start"], "bytes": f["bytes"]} for f in files]}
    stamp = time.strftime("%Y%m%d-%H%M", time.gmtime())
    name = f"SNOWMAN-Base-radata-{sel['mountpoint']}-{stamp}.zip"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for old in dest_dir.glob("*.zip"):          # restar etter ei nedlasting som vart broten
        try:
            if time.time() - old.stat().st_mtime > 3600:
                old.unlink()
        except OSError:
            pass
    fd = tempfile.NamedTemporaryFile(dir=dest_dir, suffix=".zip", delete=False)
    fd.close()
    path = Path(fd.name)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("LES-MEG.txt", les_meg(info))
        z.writestr("info.json", json.dumps(info, ensure_ascii=False, indent=1))
        for f in files:
            # Timefila som blir skriven no, blir lesen slik ho er – resten kjem med i neste nedlasting.
            z.write(f["sti"], f"radata/{f['sti'].parent.name}/{f['sti'].name}")
    return path, name
