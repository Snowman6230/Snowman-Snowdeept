"""v1.6.193 (1.6.216: liten oppdateringszip først, heile repoet som reserve): oppdatering frå greina «stabil», lokal kopi av førre versjon, og «gå tilbake» (fram og tilbake) utan nett.
Køyrer i ein mellombels kopi av pc-mappa (zip-installasjon, utan git)."""
import importlib, io, os, re, shutil, sys, tempfile, zipfile
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent          # pc/v1.6
tmp = Path(tempfile.mkdtemp())
pc = tmp / "pc"
shutil.copytree(SRC.parent, pc, ignore=shutil.ignore_patterns("data", ".venv", "__pycache__", "v1.[2-5]"))
app = pc / SRC.name
old = re.search(r'^VERSION="([^"]+)"', (app / "snowman_pc.py").read_text("utf-8"), re.M).group(1)
new = old + ".9"

# «GitHub-zip» for ny versjon: same filer, høgare VERSION og ein endra fil
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w") as z:
    for f in pc.rglob("*"):
        if f.is_file():
            rel = "/".join(f.relative_to(pc).parts)
            data = f.read_bytes()
            if rel.endswith("snowman_pc.py") and rel.startswith(SRC.name + "/"):
                data = data.decode("utf-8").replace(f'VERSION="{old}"', f'VERSION="{new}"', 1).encode("utf-8")
            z.writestr("Snowman-Snowdeept-stabil/pc/" + rel, data)
NY = buf.getvalue()

sys.path.insert(0, str(app))
os.chdir(app)
import start_snowman as SS
importlib.reload(SS)
urls = []
SS._last_ned = lambda url: (urls.append(url), NY)[1]
assert SS.kanal() == "stabil"
SS.oppdater()
assert urls and urls[0].endswith("/snowdeep-oppdatering.zip") and len(urls) == 1, urls   # 1.6.216: liten zip først
assert SS.version() == new, SS.version()
assert SS.forrige_versjon() == old, SS.forrige_versjon()
SS.tilbake()                                   # utan nett: _last_ned skal ikkje bli kalla
assert SS.version() == old and len(urls) == 1, (SS.version(), urls)
assert SS.forrige_versjon() == new
SS.tilbake()                                   # fram att
assert SS.version() == new and SS.forrige_versjon() == old
# 1.6.216: manglar den vesle zip-en (t.d. før første flytting av «stabil»), blir heile repo-zip-en henta
urls.clear()
SS._last_ned = lambda url: (urls.append(url), NY if url.endswith("/stabil.zip") else (_ for _ in ()).throw(OSError("404")))[1]
SS.tilbake()                                   # tilbake til old, så det finst noko nytt å hente
assert SS.version() == old
urls.clear()
SS.oppdater()
assert urls[-1].endswith("/stabil.zip") and SS.version() == new, (urls, SS.version())
(app / "data").mkdir(exist_ok=True)
(app / "data" / "oppdatering.json").write_text('{"kanal": "main"}')
assert SS.kanal() == "main"
shutil.rmtree(tmp, ignore_errors=True)
print(f"OK – oppdatering frå «stabil», lokal kopi og gå tilbake/fram utan nett (v{old} ↔ v{new})")
