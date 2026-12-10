#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Oppstart av SNOWMAN på alle system (Windows, Linux, macOS).

Gjer det same som start-snowman.sh: startar eventuelt simulatoren, så den lokale tenesta, og opnar
førarskjermen i nettlesaren. Ctrl + C (eller å lukke vindauget) stoppar alt.

  python start_snowman.py                 seriellporten som er lagra i innstillingane (GNSS-mottakaren)
  python start_snowman.py COM3            denne porten (Windows), eller /dev/ttyUSB0 (Linux)
  python start_snowman.py sim             simulert mottakar
  python start_snowman.py simterreng      simulert mottakar over testterreng med fasit
  python start_snowman.py simanlegg       simulert mottakar over terrengmodellane du har lagt inn
  python start_snowman.py stopp           stopp SNOWMAN som køyrer
  python start_snowman.py meny            meny (brukt av SNOWMAN.bat på Windows)
  python start_snowman.py oppdater        hent siste versjon frå GitHub
  python start_snowman.py tilbake         gå tilbake til førre versjon som er kjend god (TILBAKE_REF)
  python start_snowman.py versjon         skriv versjonsnummeret
  --kiosk   kioskmodus (berre SNOWMAN på skjermen)      --hud   HUD i eige vindauge   --lan   HUD på mobil
  --auto    bruk innstillinga i SNOWMAN (Innst. › System) for kiosk – brukt ved autostart

Kioskmodus: knappen «Vanleg skjerm» i SNOWMAN lukkar kioskvindauget og opnar vanleg vindauge,
«Kioskmodus» går tilbake. Lukkar nokon kioskvindauget (t.d. Alt + F4), blir det opna att (vakthund).
"""
import argparse, json, os, shutil, signal, socket, subprocess, sys, time, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIDS = HERE / "data" / "run.pids"
# Eigne nettlesarprofilar for kiosk og vanleg vindauge: kvart vindauge blir sin eigen prosess som SNOWMAN kan lukke og
# opne att. (Innstillingane i førarskjermen ligg i tenesta, så dei er like i begge.)
PROFILE = {"kiosk": HERE / "data" / "nettlesar-kiosk", "window": HERE / "data" / "nettlesar"}
LAUNCHER = HERE / "data" / "launcher.json"
WREQ = HERE / "data" / "window-request.txt"   # skriven av tenesta når føraren byter mellom kiosk og vanleg skjerm
SYSTEM = HERE / "data" / "system.json"        # Innst. › System: kiosk ved oppstart, autostart
URL = "http://127.0.0.1:8765"
WIN = os.name == "nt"


def port_busy(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def office_paa_porten():
    """True når det er SNOWMAN Office (Office-modus) som svarar på 8765 – Office før 1.3.3 brukte same port."""
    try:
        import urllib.request
        with urllib.request.urlopen("http://127.0.0.1:8765/api/kontormodus", timeout=2) as r:
            return json.loads(r.read().decode("utf-8")).get("modus") == "kontor"
    except Exception:
        return False


def stopp(quiet=False):
    """Stopp prosessar som ein tidlegare oppstart har sett i gang."""
    n = 0
    try:
        for pid in json.loads(PIDS.read_text()):
            if pid == os.getpid():
                continue
            try:
                if WIN:
                    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
                else:
                    os.kill(pid, signal.SIGTERM)
                n += 1
            except (OSError, ProcessLookupError):
                pass
        PIDS.unlink()
    except (FileNotFoundError, ValueError):
        pass
    for _ in range(20):
        if not port_busy(8765):
            break
        time.sleep(0.2)
    if not quiet:
        print("SNOWMAN er stoppa." if n else "SNOWMAN køyrde ikkje.")


def find_browser():
    """Edge eller Chrome/Chromium – desse kan opne førarskjermen som eige vindauge eller i fullskjerm."""
    cands = []
    if WIN:
        for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
            if base:
                cands += [Path(base) / "Microsoft/Edge/Application/msedge.exe", Path(base) / "Google/Chrome/Application/chrome.exe"]
        cands = [str(c) for c in cands if c.exists()]
    else:
        cands = [shutil.which(b) for b in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "microsoft-edge")]
    return next((c for c in cands if c), None)


def open_window(browser, url, kiosk=False):
    """Opne førarskjermen: kiosk (heile skjermen, ingen nettlesarmeny) eller vanleg app-vindauge."""
    if browser:
        mode = "kiosk" if kiosk else "window"
        base = [browser, f"--user-data-dir={PROFILE[mode]}", "--no-first-run", "--no-default-browser-check", "--noerrdialogs",
                "--disable-session-crashed-bubble", "--hide-crash-restore-bubble"]
        if kiosk:
            args = base + ["--kiosk", url + "/?kiosk=1", "--edge-kiosk-type=fullscreen", "--disable-infobars", "--disable-pinch"]
        else:
            args = base + ["--app=" + url, "--start-maximized"]
        return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    webbrowser.open(url)
    return None


def open_checked(browser, url, kiosk):
    """Opne vindauge og sjekk at det faktisk kom opp (prosessen lever etter 3 s). Prøv ein gong til om ikkje."""
    for attempt in range(2):
        p = open_window(browser, url, kiosk)
        if p is None:
            return None
        for _ in range(30):
            if p.poll() is not None:
                break
            time.sleep(0.1)
        if p.poll() is None:
            return p
        time.sleep(1.5)  # profilen var truleg framleis i bruk av eit vindauge som held på å lukke seg
    print("Fekk ikkje opna SNOWMAN-vindauget – opnar i vanleg nettlesar.")
    webbrowser.open(url)
    return None


def close_window(p):
    """Lukk eit nettlesarvindauge som SNOWMAN opna (heile prosesstreet på Windows) og vent til det er heilt borte."""
    if p is None or p.poll() is not None:
        return
    if WIN:
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)
    else:
        p.terminate()
    try:
        p.wait(8)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(3)
    time.sleep(1.0)  # la nettlesaren sleppe profilen før eit nytt vindauge blir opna


def system_cfg():
    try:
        return json.loads(SYSTEM.read_text("utf-8"))
    except Exception:
        return {}


def version():
    import re
    m = re.search(r'^VERSION="([^"]+)"', (HERE / "snowman_pc.py").read_text("utf-8"), re.M)
    return m.group(1) if m else HERE.name


GH = "https://github.com/Snowman6230/Snowman-Snowdeept/archive/refs/heads/"
# v1.6.193: oppdateringa hentar frå greina «stabil» – berre versjonar som eigaren har godkjent etter test i maskin.
# Utviklarar kan velje «main» i data/oppdatering.json: {"kanal": "main"}.
KANAL_FIL = HERE / "data" / "oppdatering.json"


def kanal():
    try:
        k = json.loads(KANAL_FIL.read_text("utf-8")).get("kanal")
        return k if k in ("stabil", "main") else "stabil"
    except Exception:
        return "stabil"


ZIP_URL = GH + "main.zip"   # (eldre namn – oppdater() brukar GH + kanal())
# v1.6.216: lita oppdateringspakke for «stabil» (berre pc/, same mappeoppsett som GitHub-zipen), laga av GitHub
# (.github/workflows/oppdatering-stabil.yml) kvar gong greina «stabil» blir flytt. Manglar ho: heile repoet som før.
STABIL_ZIP = "https://github.com/Snowman6230/Snowman-Snowdeept/releases/download/stabil/snowdeep-oppdatering.zip"
# v1.6.193: «Gå tilbake» går til versjonen maskina hadde FØR siste oppdatering – ein lokal kopi (verkar utan nett).
FORRIGE_ZIP = HERE / "data" / "forrige-versjon.zip"
# v1.6.157: «Gå tilbake til førre versjon». Greina på GitHub med den siste versjonen som er kjend god i bakken.
# Når ein ny versjon er prøvd og verkar, blir han lagra som ny greinsnamn her (snowdeep-<versjon>).
TILBAKE_REF, TILBAKE_VER = "snowdeep-1.6.193", "1.6.193"   # v1.6.194: siste før ny vising (eldre greiner frå 1.6.156 finst framleis)
TILBAKE_FIL = HERE / "data" / "tilbake.json"   # finst når maskina køyrer ein eldre versjon etter «gå tilbake»


def _last_ned(url):
    import urllib.request
    try:
        import nett                      # sertifikat frå Windows (truststore), same som Vêr
        return nett.urlopen(urllib.request.Request(url), timeout=60).read()
    except ImportError:
        return urllib.request.urlopen(url, timeout=60).read()


def _kopi_av_no():
    """v1.6.193: zip av programfilene i pc-mappa (utan data, .venv og __pycache__), same oppbygnad som GitHub-zipen
    (<rot>/pc/...), så _skriv_zip kan leggje han tilbake. Returnerer bytes."""
    import io, zipfile
    pcdir = HERE.parent
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in pcdir.rglob("*"):
            rel = f.relative_to(pcdir).parts
            if not f.is_file() or any(p in ("data", ".venv", "__pycache__", ".git") for p in rel):
                continue
            z.write(f, "snowman-kopi/pc/" + "/".join(rel))
        z.writestr("snowman-kopi/VERSJON.txt", version())
    return buf.getvalue()


def forrige_versjon():
    """Versjonen i den lokale kopien (None om det ikkje finst nokon)."""
    import zipfile
    try:
        with zipfile.ZipFile(FORRIGE_ZIP) as z:
            return z.read("snowman-kopi/VERSJON.txt").decode().strip()
    except Exception:
        return None


def _lagre_kopi(data):
    FORRIGE_ZIP.parent.mkdir(parents=True, exist_ok=True)
    tmp = FORRIGE_ZIP.with_name(FORRIGE_ZIP.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, FORRIGE_ZIP)


def tilbake():
    """Gå tilbake til førre versjon. v1.6.193: frå den lokale kopien som vart teken før siste oppdatering (byter
    plass: versjonen du går frå, blir ny kopi, så du kan gå fram att same veg). Finst ingen kopi, blir greina i
    TILBAKE_REF henta frå GitHub som før. Mappene data og .venv blir aldri rørte."""
    old = version()
    fv = forrige_versjon()
    if fv:
        print(f"Går tilbake til v{fv} (lokal kopi frå før siste oppdatering) …")
        no = _kopi_av_no()
        with open(FORRIGE_ZIP, "rb") as f:
            data = f.read()
        n = _skriv_zip(data)
        _lagre_kopi(no)   # byt plass – «gå tilbake» ein gong til går fram att
        print(f"{n} filer skrivne. Ferdig: v{old} → v{version()}.")
        print(f"Start SNOWMAN på nytt for å bruke v{version()}. Vil du fram att til v{old}: «Gå tilbake» ein gong til.")
        return
    repo = HERE.parent.parent
    if (repo / ".git").exists() and shutil.which("git"):
        print(f"Hentar v{TILBAKE_VER} frå GitHub (git) …")
        r = subprocess.run(["git", "-C", str(repo), "fetch", "origin", TILBAKE_REF])
        if r.returncode != 0:
            return print("Fekk ikkje henta den førre versjonen. Sjekk nettet.")
        r = subprocess.run(["git", "-C", str(repo), "checkout", "FETCH_HEAD", "--", "pc"])
        if r.returncode != 0:
            return print("Fekk ikkje skrive den førre versjonen.")
        n = "alle"
    else:
        print(f"Lastar ned v{TILBAKE_VER} frå GitHub …")
        try:
            data = _last_ned(GH + TILBAKE_REF + ".zip")
        except Exception as e:
            return print(f"Fekk ikkje lasta ned ({e}). Sjekk at PC-en er på nett.")
        n = _skriv_zip(data)
    try:
        TILBAKE_FIL.parent.mkdir(parents=True, exist_ok=True)
        TILBAKE_FIL.write_text(json.dumps({"fra": old, "til": TILBAKE_VER, "ref": TILBAKE_REF, "t": time.time()}), "utf-8")
    except Exception:
        pass
    print(f"{n} filer skrivne. Ferdig: v{old} → v{version()}.")
    print("Start SNOWMAN på nytt for å bruke den førre versjonen.")
    print("Vil du fram att til nyaste versjon seinare: «Hent siste versjon».")
    if (repo / ".git").exists() and shutil.which("git"):
        print(f"(git: før «git pull», køyr «git -C {repo} checkout HEAD -- pc»)")


def _skriv_zip(data):
    """Skriv filene i pc-mappa frå ein GitHub-zip (berre dei som er ulike). data og .venv blir aldri rørte."""
    import io, zipfile
    pcdir, n = HERE.parent, 0
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        # berre versjonsmapper som kan køyrast (har start_snowman.py) – ikkje dei gamle prototypane
        names = z.namelist()
        apps = {n.split("/")[2] for n in names if n.count("/") == 3 and n.endswith("/start_snowman.py") and n.split("/")[1] == "pc"}
        for m in z.infolist():
            parts = m.filename.split("/")
            if m.is_dir() or len(parts) < 3 or parts[1] != "pc":
                continue
            rel = parts[2:]
            if len(rel) > 1 and rel[0] not in apps:
                continue
            if "data" in rel or ".venv" in rel or "__pycache__" in rel:
                continue
            dst = pcdir.joinpath(*rel)
            new_bytes = z.read(m)
            if dst.exists() and dst.read_bytes() == new_bytes:
                continue  # uendra (viktig for .bat-fila som køyrer no)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(new_bytes)
            n += 1
    return n


def _ny_versjon(data):
    """VERSION i nyaste pc/v*/snowman_pc.py i ein GitHub-zip (None om han ikkje finst)."""
    import io, re, zipfile
    best = None
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            p = n.split("/")
            if len(p) == 4 and p[1] == "pc" and p[3] == "snowman_pc.py" and p[2].startswith("v"):
                m = re.search(r'^VERSION="([^"]+)"', z.read(n).decode("utf-8", "replace"), re.M)
                if m:
                    t = tuple(int(x) for x in re.findall(r"\d+", m.group(1)))
                    if best is None or t > best[0]:
                        best = (t, m.group(1))
    return best and best[1]


def oppdater():
    """Hent siste versjon. Med git: git pull. Utan git (t.d. Windows med zip): last ned zip frå GitHub og
    skriv berre filer som er endra inn i pc-mappa. Mappene data og .venv blir aldri rørte."""
    repo = HERE.parent.parent
    old = version()
    if (repo / ".git").exists() and shutil.which("git"):
        print("Hentar siste versjon frå GitHub …")
        if TILBAKE_FIL.exists():   # etter «gå tilbake» er pc-mappa skriven frå ei anna grein – rydd før pull
            subprocess.run(["git", "-C", str(repo), "checkout", "HEAD", "--", "pc"])
        r = subprocess.run(["git", "-C", str(repo), "pull", "--ff-only"])
        if r.returncode != 0:
            return print("Oppdateringa feila. Sjekk nettet, eller om du har endra filer i SNOWMAN-mappa.")
    else:
        k = kanal()
        print(f"Lastar ned siste {'godkjende ' if k == 'stabil' else ''}versjon frå GitHub (greina «{k}») …")
        data = None
        if k == "stabil":   # v1.6.216: lita pakke med berre pc/ (ca. 4 MB) i staden for heile repoet (12–18 MB)
            try:
                d = _last_ned(STABIL_ZIP)
                if _ny_versjon(d):
                    data = d
                    print(f"Henta den vesle oppdateringspakka ({len(d) / 1e6:.1f} MB).")
            except Exception as e:
                print(f"(Fann ikkje den vesle pakka – hentar heile repoet: {e})")
        if data is None:
            try:
                data = _last_ned(GH + k + ".zip")
            except Exception as e:
                return print(f"Fekk ikkje lasta ned ({e}). Sjekk at PC-en er på nett.")
        try:   # v1.6.193: kopi av versjonen som køyrer no, så «Gå tilbake» kan leggje han tilbake (utan nett)
            if _ny_versjon(data) not in (None, old):
                _lagre_kopi(_kopi_av_no())
        except Exception as e:
            print(f"(Fekk ikkje teke kopi av v{old}: {e})")
        n = _skriv_zip(data)
        print(f"{n} filer oppdaterte.")
        req = HERE / "requirements.txt"
        if req.exists():
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(req)])
    TILBAKE_FIL.unlink(missing_ok=True)
    new = version()
    if new != old:
        print(f"Ferdig: v{old} → v{new}. Start SNOWMAN på nytt for å bruke den nye versjonen.")
    else:
        print(f"Ferdig: du har siste versjon (v{new}).")


def meny():
    print()
    print(f"  SNOWMAN by Alpindata  (v{version()})")
    print("  ─────────────────────────────")
    print("  1  Start (GNSS-mottakar)")
    print("  2  Demo – simulert mottakar")
    print("  3  Test over terrengmodellane dine")
    print("  4  Start i kioskmodus (trakkemaskin)")
    print("  5  Hent siste versjon")
    print("  6  Stopp SNOWMAN")
    print(f"  7  Gå tilbake til førre versjon (v{forrige_versjon() or TILBAKE_VER})")
    print("  0  Avslutt")
    print()
    try:
        v = input("  Vel eit tal og trykk Enter: ").strip()
    except (EOFError, KeyboardInterrupt):
        return
    if v == "5":
        return oppdater()
    if v == "6":
        return stopp()
    if v == "7":
        if input(f"  Gå tilbake til v{forrige_versjon() or TILBAKE_VER}? Innstillingar og terreng blir verande. (j/n): ").strip().lower() in ("j", "ja", "y"):
            return tilbake()
        return
    args = {"1": [], "2": ["sim"], "3": ["simanlegg"], "4": ["--kiosk"]}.get(v)
    if args is not None:
        sys.argv = [sys.argv[0]] + args
        main()


def main():
    ap = argparse.ArgumentParser(description="Start SNOWMAN")
    ap.add_argument("mode", nargs="?", default="", help="sim | simterreng | simanlegg | stopp | installer | autostart | seriellport (COM3, /dev/ttyUSB0)")
    ap.add_argument("arg", nargs="?", default="", help="installer: kontor | maskin   autostart: pa | av")
    ap.add_argument("--kiosk", action="store_true", help="kioskmodus (trakkemaskin)")
    ap.add_argument("--auto", action="store_true", help="kiosk eller vanleg etter Innst. › System (autostart)")
    ap.add_argument("--hud", action="store_true", help="opne HUD i eige vindauge")
    ap.add_argument("--lan", action="store_true", help="HUD på mobil i same nett (port 8766)")
    ap.add_argument("--no-browser", action="store_true", help="ikkje opne nettlesaren")
    a = ap.parse_args()
    a.mode = {"demo": "sim", "test": "simanlegg", "start": ""}.get(a.mode, a.mode)
    if a.mode == "stopp":
        return stopp()
    if a.mode == "meny":
        return meny()
    if a.mode == "oppdater":
        return oppdater()
    if a.mode == "tilbake":
        return tilbake()
    if a.mode == "versjon":
        return print(version())
    if a.mode == "installer":  # val i installasjonen: kontor eller maskin
        import oppstart
        return oppstart.install("maskin" if a.arg.lower().startswith("m") else "kontor")
    if a.mode == "autostart":
        import oppstart
        return print(oppstart.autostart_set(a.arg.lower() in ("pa", "på", "on", "1"))[1])
    if port_busy(8765) and office_paa_porten():
        print("\nPort 8765 blir brukt av SNOWMAN Office (kart og anlegg) på denne PC-en, så SNOWMAN Snowdeep kan ikkje starte.\n"
              "Oppdater SNOWMAN Office (det gule varselet, «Oppdater no») – frå 1.3.3 brukar Office port 8770.\n"
              "Eller stopp Office medan du brukar Snowdeep på denne PC-en.")
        if WIN:
            input("\nTrykk Enter for å lukke …")
        return 1
    if port_busy(8765):
        print("SNOWMAN køyrde alt – stoppar den gamle først.")
        stopp(quiet=True)
    PIDS.parent.mkdir(parents=True, exist_ok=True)
    py = sys.executable
    procs, extra, port = [], [], None
    if a.mode in ("sim", "simterreng", "simanlegg"):
        pf = HERE / "data" / "sim-port.txt"
        pf.unlink(missing_ok=True)
        sargs = [py, str(HERE / "simuler-leica.py"), str(pf), "--tcp", "7777"]
        if a.mode == "simterreng":
            if not (HERE / "testterreng.tif").exists():
                subprocess.run([py, str(HERE / "testterreng.py"), str(HERE / "testterreng.tif")], cwd=HERE)
            print("Testterreng: last opp testterreng.tif under Innst. › Terreng, og lagre kalibrering (antenne 2,8 m).")
            sargs.append("--terreng")
        elif a.mode == "simanlegg":
            print("Anleggstest: legg inn terrengmodell under Innst. › Terreng og lagre kalibrering (antenne 2,8 m).")
            print("Maskina køyrer over det øvste aktive terrenglaget. Snøen er simulert.")
            sargs.append("--anlegg")
        procs.append(subprocess.Popen(sargs, cwd=HERE))
        for _ in range(50):
            if pf.exists() and pf.read_text().strip():
                break
            time.sleep(0.1)
        port = pf.read_text().strip()
        extra.append("--simulert")
    elif a.mode:
        port = a.mode
    if a.lan:
        extra.append("--lan")
    if port:
        extra += ["--serial", port]
    srv_args = [py, str(HERE / "snowman_pc.py")] + extra
    procs.append(subprocess.Popen(srv_args, cwd=HERE))

    def on_term(*_):  # «stopp» frå eit anna vindauge: rydd opp som ved Ctrl + C
        raise KeyboardInterrupt
    try:
        signal.signal(signal.SIGTERM, on_term)
    except (ValueError, AttributeError):
        pass
    PIDS.write_text(json.dumps([os.getpid()] + [p.pid for p in procs]))  # oppstartsprogrammet først
    for _ in range(80):  # vent til tenesta svarar
        if port_busy(8765):
            break
        time.sleep(0.1)
    kiosk = a.kiosk or (a.auto and bool(system_cfg().get("kiosk")))
    b, win = None, None
    WREQ.unlink(missing_ok=True)

    def write_state():
        LAUNCHER.write_text(json.dumps({"pid": os.getpid(), "mode": "kiosk" if kiosk else "window", "browser": bool(b)}))

    if not a.no_browser:
        b = find_browser()
        write_state()  # før vindauget opnar: førarskjermen spør straks om kiosk er mogleg
        if a.hud:
            open_window(b, URL + "/hud")
        win = open_checked(b, URL, kiosk)
    write_state()
    print(f"SNOWMAN køyrer på {URL} – trykk Ctrl + C her for å stoppe.")
    if kiosk:
        print("Kioskmodus: knappen «Vanleg skjerm» i SNOWMAN går til vanleg vindauge.")
    restarts = []
    try:
        while True:
            time.sleep(0.5)
            srv = procs[-1]
            if srv.poll() is not None:
                # Tenesta stoppa. Avslutt SNOWMAN (kode 0) → ferdig. Krasj → start på nytt (vakthund, maks 5 gonger på 2 min).
                if srv.returncode == 0:
                    break
                if srv.returncode == 3:  # «Start SNOWMAN på nytt» etter oppdatering: ny teneste og nytt vindauge
                    print("Startar SNOWMAN på nytt …")
                    procs[-1] = subprocess.Popen(srv_args, cwd=HERE)
                    PIDS.write_text(json.dumps([os.getpid()] + [p.pid for p in procs]))
                    for _ in range(80):
                        if port_busy(8765):
                            break
                        time.sleep(0.1)
                    if b:
                        close_window(win)
                        win = open_checked(b, URL, kiosk)
                    continue
                restarts = [t for t in restarts if time.time() - t < 120] + [time.time()]
                if len(restarts) > 5:
                    print("SNOWMAN-tenesta krasjar gong på gong – stoppar. Sjå meldingane over.")
                    break
                print("SNOWMAN-tenesta stoppa uventa – startar på nytt …")
                procs[-1] = subprocess.Popen(srv_args, cwd=HERE)
                PIDS.write_text(json.dumps([os.getpid()] + [p.pid for p in procs]))
                continue
            if WREQ.exists():  # «Vanleg skjerm» / «Kioskmodus» frå førarskjermen
                req = WREQ.read_text().strip()
                WREQ.unlink(missing_ok=True)
                want = req == "kiosk"
                if b and want != kiosk:
                    close_window(win)
                    kiosk = want
                    write_state()
                    win = open_checked(b, URL, kiosk)
                    print("Byta til " + ("kioskmodus." if kiosk else "vanleg skjerm."))
                continue
            if kiosk and b and win is not None and win.poll() is not None:
                print("Kioskvindauget vart lukka – opnar det att (vakthund).")
                time.sleep(1.5)
                win = open_checked(b, URL, True)
    except KeyboardInterrupt:
        pass
    finally:
        LAUNCHER.unlink(missing_ok=True)
        WREQ.unlink(missing_ok=True)
        close_window(win)  # SNOWMAN-vindauget blir lukka saman med tenesta
        for p in procs:
            try:
                p.terminate()
            except OSError:
                pass
        PIDS.unlink(missing_ok=True)
        print("SNOWMAN er stoppa.")


if __name__ == "__main__":
    main()
