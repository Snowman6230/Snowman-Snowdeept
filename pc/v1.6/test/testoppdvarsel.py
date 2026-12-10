#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""v1.6.216: varsel om ny versjon (oppdvarsel.py) og den vesle oppdateringspakka (start_snowman.py)."""
import io
import json
import sys
import tempfile
import zipfile
from pathlib import Path

HER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HER))
import oppdvarsel as OV  # noqa: E402

feil = 0


def sjekk(namn, ok):
    global feil
    print(("OK   " if ok else "FEIL ") + namn)
    feil += not ok


def ny(d, versjon="1.6.216", tekst=None):
    data = Path(tempfile.mkdtemp()) / "pc" / "v1.6" / "data"
    data.mkdir(parents=True)
    kall = []

    def hent():
        kall.append(1)
        if isinstance(tekst, Exception):
            raise tekst
        return tekst if tekst is not None else json.dumps(d)
    return OV.Varsel(versjon, data, hent), data, kall


# Ny versjon frå GitHub
v, data, kall = ny({"versjon": "1.6.220", "dato": "2026-12-20", "nytt": ["A", "B"], "viktig": True})
s = v.sjekk()
sjekk("ny versjon blir funnen", s["ny"] and s["ny_versjon"] == "1.6.220" and s["viktig"] and s["nytt"] == ["A", "B"])
sjekk("kjelde github", s["kjelde"] == "github")
v.sjekk()
sjekk("høgst kvart 10. min (ikkje nytt kall)", len(kall) == 1)
v.sjekk(tving=True)
sjekk("tving hentar på nytt", len(kall) == 2)

# Same eller eldre versjon: ikkje varsel
v, _, _ = ny({"versjon": "1.6.216"})
sjekk("same versjon gir ikkje varsel", not v.sjekk()["ny"])
v, _, _ = ny({"versjon": "1.6.99"})
sjekk("eldre versjon gir ikkje varsel (1.6.99 < 1.6.216)", not v.sjekk()["ny"])
v, _, _ = ny({"versjon": "1.7.0"})
sjekk("1.7.0 er nyare enn 1.6.216", v.sjekk()["ny"])

# Ugyldig fil og manglande nett
v, _, _ = ny(None, tekst="<html>404</html>")
s = v.sjekk()
sjekk("ugyldig fil: ingen varsel, feil notert", not s["ny"] and s["feil"])
v, _, _ = ny(None, tekst=OSError("ingen nett"))
s = v.sjekk()
sjekk("utan nett: ingen varsel, feil notert", not s["ny"] and "ingen nett" in s["feil"])

# Via SNOWMAN Office (hjarteslaget)
v, _, _ = ny(None, tekst=OSError("ingen nett"))
v.sjekk()
v.fra_office({"versjon": "1.6.230", "dato": "2026-12-21", "nytt": "Frå Office", "viktig": False})
s = v.status()
sjekk("varsel via Office når GitHub ikkje svarar", s["ny"] and s["ny_versjon"] == "1.6.230" and s["kjelde"] == "office" and s["nytt"] == ["Frå Office"])
v.fra_office({"versjon": "tull"})
sjekk("ugyldig frå Office blir oversett", not v.status()["ny"])

# Utviklar: kanal main eller git gir ikkje varsel
v, data, kall = ny({"versjon": "1.6.300"})
(data / "oppdatering.json").write_text('{"kanal": "main"}', "utf-8")
sjekk("kanal main: ingen varsel og ingen henting", not v.sjekk()["ny"] and not kall)
v, data, kall = ny({"versjon": "1.6.300"})
(data.parent.parent.parent / ".git").mkdir()
sjekk("git-installasjon: ingen varsel", not v.sjekk()["ny"] and v.status()["kanal"] == "git")

# stabil.json i repoet er gyldig
m = OV.les_manifest((HER.parent / "stabil.json").read_text("utf-8"))
sjekk("pc/stabil.json er gyldig (" + m["versjon"] + ")", bool(m["versjon"]))

# Den vesle pakka har same oppbygnad som GitHub-zipen, så start_snowman kan lese versjonen
import start_snowman as SS  # noqa: E402
b = io.BytesIO()
with zipfile.ZipFile(b, "w") as z:
    z.writestr("Snowman-Snowdeept-stabil/pc/v1.6/snowman_pc.py", 'VERSION="1.6.250"\n')
    z.writestr("Snowman-Snowdeept-stabil/pc/v1.6/start_snowman.py", "")
sjekk("start_snowman les versjonen i den vesle pakka", SS._ny_versjon(b.getvalue()) == "1.6.250")
sjekk("adressa til den vesle pakka", SS.STABIL_ZIP.endswith("/releases/download/stabil/snowdeep-oppdatering.zip"))

print("\n" + ("Alle OK" if not feil else f"{feil} FEIL"))
sys.exit(1 if feil else 0)
