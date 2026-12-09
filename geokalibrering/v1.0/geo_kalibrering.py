#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""SNOWMAN Base – GEO-kalibrering: finn den nøyaktige posisjonen til baseantenna.

Start:   START-GEO-KALIBRERING.bat (Windows) eller  python geo_kalibrering.py
         Opnar http://127.0.0.1:8785/ i nettlesaren. Berre denne PC-en kan opne sida.
Utan nettside:  python geo_kalibrering.py rekn <rådata.zip> [--eigen KJELDE] [--ref KJELDE] [--refpos LAT LON H]

Programmet les rådata-ZIP-fila frå SNOWMAN Base (oppsettsida › System › Rådata) og reknar ein statisk baseline
mot ein kjend base (TH, CPOS). Det sender ingenting til mottakarar eller til Base – du legg sjølv inn svaret.
"""
import argparse
import json
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HER = Path(__file__).resolve().parent
sys.path.insert(0, str(HER))
import geokjerne as G  # noqa: E402

PORT = 8785
ARBEID = HER / "data" / "opplasta"
RESULTAT = HER / "resultat"
JOBBAR = {}             # id -> {zip, kjelder, status, prosent, tekst, resultat, feil}
MAKS_MB = 4000


def ny_jobb(sti):
    data = G.les_zip(sti)
    rover, ref = G.foreslaa(data["kjelder"])
    jid = secrets.token_hex(6)
    JOBBAR[jid] = {"zip": str(sti), "info": {k: data["info"].get(k) for k in ("mountpoint", "versjon", "innmalt")},
                   "kjelder": [{k: v for k, v in x.items() if k != "filer"} for x in data["kjelder"]],
                   "forslag": {"eigen": rover, "ref": ref}, "status": "klar", "prosent": 0, "tekst": ""}
    return jid


def koyr(jid, eigen, ref, refpos):
    j = JOBBAR[jid]

    def steg(tekst, prosent):
        j["tekst"], j["prosent"] = tekst, prosent

    j.update(status="reknar", feil=None, resultat=None)
    try:
        r = G.rekn(j["zip"], eigen, ref, refpos, RESULTAT, steg)
        r["rapport"] = "/resultat/" + Path(r["mappe"]).name + "/rapport.html"
        j.update(status="ferdig", resultat=r)
    except Exception as e:          # vist til brukaren – programmet skal ikkje stoppe
        j.update(status="feil", feil=str(e))


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def svar(self, kode=200, data=None, typ="application/json; charset=utf-8", body=None):
        b = body if body is not None else json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(kode)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self.svar(body=(HER / "web" / "geo.html").read_bytes(), typ="text/html; charset=utf-8")
        if u.path == "/api/info":
            return self.svar(data={"program": "SNOWMAN Base – GEO-kalibrering", "versjon": G.VERSION})
        if u.path == "/api/status":
            j = JOBBAR.get(parse_qs(u.query).get("id", [""])[0])
            if not j:
                return self.svar(404, {"feil": "Ukjend jobb – last opp ZIP-fila på nytt."})
            return self.svar(data={k: v for k, v in j.items() if k != "zip"})
        if u.path.startswith("/resultat/"):
            sti = (RESULTAT / u.path[len("/resultat/"):]).resolve()
            if RESULTAT.resolve() in sti.parents and sti.is_file():
                typ = "text/html; charset=utf-8" if sti.suffix == ".html" else "text/plain; charset=utf-8"
                return self.svar(body=sti.read_bytes(), typ=typ)
        self.svar(404, {"feil": "Finst ikkje"})

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        if u.path == "/api/last-opp":
            if n <= 0 or n > MAKS_MB * 1e6:
                return self.svar(400, {"feil": "Ingen fil, eller fila er for stor."})
            ARBEID.mkdir(parents=True, exist_ok=True)
            for gammal in ARBEID.glob("*.zip"):              # opplastingar eldre enn ei veke
                if time.time() - gammal.stat().st_mtime > 7 * 86400:
                    gammal.unlink(missing_ok=True)
            sti = ARBEID / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(3)}.zip"
            att = n
            with open(sti, "wb") as f:
                while att > 0:
                    b = self.rfile.read(min(att, 1 << 20))
                    if not b:
                        break
                    f.write(b)
                    att -= len(b)
            try:
                jid = ny_jobb(sti)
            except Exception as e:
                sti.unlink(missing_ok=True)
                return self.svar(400, {"feil": f"Kunne ikkje lese ZIP-fila: {e}"})
            return self.svar(data={"id": jid, **{k: v for k, v in JOBBAR[jid].items() if k != "zip"}})
        if u.path == "/api/rekn":
            try:
                d = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self.svar(400, {"feil": "Ugyldig førespurnad"})
            j = JOBBAR.get(d.get("id"))
            if not j:
                return self.svar(404, {"feil": "Ukjend jobb – last opp ZIP-fila på nytt."})
            if j["status"] == "reknar":
                return self.svar(409, {"feil": "Reknar allereie."})
            refpos = None
            if d.get("refpos"):
                try:
                    refpos = tuple(float(str(x).replace(",", ".")) for x in d["refpos"])
                    assert len(refpos) == 3 and -90 <= refpos[0] <= 90 and -180 <= refpos[1] <= 180
                except (ValueError, AssertionError, TypeError):
                    return self.svar(400, {"feil": "Referansekoordinaten må vere breidd, lengd og ellipsoidisk høgd."})
            threading.Thread(target=koyr, args=(d["id"], d.get("eigen"), d.get("ref"), refpos), daemon=True).start()
            return self.svar(data={"ok": True})
        self.svar(404, {"feil": "Finst ikkje"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="kmd")
    r = sub.add_parser("rekn", help="rekn utan nettside")
    r.add_argument("zip")
    r.add_argument("--eigen")
    r.add_argument("--ref")
    r.add_argument("--refpos", nargs=3, type=float, metavar=("LAT", "LON", "H"))
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--ikkje-opne", action="store_true", help="ikkje opne nettlesaren")
    a = ap.parse_args()
    if a.kmd == "rekn":
        res = G.rekn(a.zip, a.eigen, a.ref, a.refpos, RESULTAT, lambda t, p: print(f"{p:3d} % {t}"))
        print(G.tekstrapport(res))
        print("Rapport:", Path(res["mappe"]) / "rapport.html")
        return
    G.rtklib()          # installer RTKLIB-pakka før sida opnar (første gong)
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H)
    url = f"http://127.0.0.1:{a.port}/"
    print(f"SNOWMAN Base – GEO-kalibrering {G.VERSION} køyrer: {url}")
    print("Lukk dette vindauget for å avslutte.")
    if not a.ikkje_opne:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
