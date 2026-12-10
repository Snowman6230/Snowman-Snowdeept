# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Varsel om ny versjon av SNOWMAN Snowdeep (v1.6.216).

Maskina spør sjølv – ingenting blir sendt TIL maskina, og ingenting blir installert utan at føraren trykkjer HENT NO:

  * GitHub: pc/stabil.json i greina «stabil» (under 1 kB) – versjon, dato, kva er nytt og om det er ei viktig retting.
    Fila blir oppdatert kvar gong eigaren godkjenner ein versjon (greina «stabil» blir flytt).
  * SNOWMAN Office (valfritt): svaret på hjarteslaget har same felt («snowdeep»), så maskina får varsel over wifi på
    anlegget sjølv om ho ikkje når GitHub.

Sjekk ved oppstart (etter 1 min), kvar 6. time og når føraren stoppar prepareringa (høgst kvart 10. min).
Utviklar-PC-ar på greina «main» (data/oppdatering.json {"kanal": "main"}) får ikkje varsel.
"""
import json
import re
import threading
import time
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/Snowman6230/Snowman-Snowdeept/stabil/pc/stabil.json"
INTERVALL = 6 * 3600
MIN_MELLOM = 600


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v or ""))[:4]) or (0,)


def les_manifest(tekst):
    """Tolkar stabil.json. Returnerer dict med versjon, dato, nytt (liste) og viktig – eller kastar ValueError."""
    d = json.loads(tekst)
    if not isinstance(d, dict) or not re.fullmatch(r"\d+(\.\d+){1,3}", str(d.get("versjon", ""))):
        raise ValueError("ugyldig stabil.json")
    nytt = d.get("nytt") or []
    if isinstance(nytt, str):
        nytt = [nytt]
    return {"versjon": str(d["versjon"]), "dato": str(d.get("dato") or "")[:10],
            "nytt": [str(x)[:300] for x in nytt][:8], "viktig": bool(d.get("viktig"))}


class Varsel:
    def __init__(self, versjon, data_dir, hent=None):
        self.versjon = versjon
        self.data = Path(data_dir)
        self._hent = hent or self._hent_url
        self.siste = None          # manifest frå GitHub
        self.office = None         # manifest frå SNOWMAN Office (hjarteslaget)
        self.sjekka = 0.0
        self.feil = ""
        self.lock = threading.Lock()

    # ---------- innstillingar ----------
    def _opt(self):
        try:
            return json.loads((self.data / "oppdatering.json").read_text("utf-8"))
        except Exception:
            return {}

    def kanal(self):
        if (self.data.parent.parent.parent / ".git").exists():
            return "git"                      # utviklar-PC med git: «git pull» – ingen varsel
        k = self._opt().get("kanal")
        return k if k in ("stabil", "main") else "stabil"

    def _hent_url(self):
        url = self._opt().get("varsel_url") or URL     # varsel_url: berre til testing
        req = urllib.request.Request(url, headers={"User-Agent": f"SNOWMAN Snowdeep/{self.versjon}",
                                                   "Cache-Control": "no-cache"})
        try:
            import nett                      # sertifikat frå Windows (truststore), same som Vêr og oppdateringa
            with nett.urlopen(req, timeout=10) as r:
                return r.read(65536).decode("utf-8", "replace")
        except ImportError:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.read(65536).decode("utf-8", "replace")

    # ---------- sjekk ----------
    def sjekk(self, tving=False):
        """Hentar stabil.json (høgst kvart 10. min om ikkje tving). Feil (t.d. utan nett) blir berre noterte."""
        if self.kanal() != "stabil":
            return self.status()
        with self.lock:
            if not tving and time.time() - self.sjekka < MIN_MELLOM:
                return self.status()
            self.sjekka = time.time()
            try:
                self.siste = les_manifest(self._hent())
                self.feil = ""
            except Exception as e:
                self.feil = str(e)[:200]
        return self.status()

    def fra_office(self, d):
        try:
            self.office = les_manifest(json.dumps(d)) if d else None
        except Exception:
            self.office = None

    def status(self):
        kand = [m for m in (self.siste, self.office) if m]
        beste = max(kand, key=lambda m: vtuple(m["versjon"])) if kand else None
        ny = bool(beste and self.kanal() == "stabil" and vtuple(beste["versjon"]) > vtuple(self.versjon))
        return {"ok": True, "versjon": self.versjon, "kanal": self.kanal(), "ny": ny,
                "ny_versjon": beste["versjon"] if ny else None, "dato": beste["dato"] if ny else None,
                "nytt": beste["nytt"] if ny else [], "viktig": bool(ny and beste["viktig"]),
                "kjelde": ("github" if beste is self.siste else "office") if ny else None,
                "sjekka": self.sjekka or None, "feil": self.feil}

    def start(self, stopp=None):
        def loop():
            time.sleep(60)
            while not (stopp and stopp.is_set()):
                self.sjekk(tving=True)
                time.sleep(INTERVALL)
        threading.Thread(target=loop, daemon=True, name="oppdvarsel").start()
