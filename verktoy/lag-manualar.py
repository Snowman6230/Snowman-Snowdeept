#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Lagar brukarmanualane (Word, .docx) frå docs/brukarmanual/*.md.

Bruk:  python verktoy/lag-manualar.py [utmappe]        (standard: dist-manualar)

Krev pandoc. Kjelda er markdown med bilete i docs/brukarmanual/bilete/. Stilen (skrift, fargar) ligg i
docs/brukarmanual/referanse.docx. Word-filene blir lasta opp til Google Disk som Google-dokument
(«Snowman komplett pakke», sjå docs/brukarmanual/LES-MEG.md).

Kontrollerer at alle bileta finst, og at ingen manual inneheld noko som liknar passord eller CPOS-innlogging.
"""
import re
import subprocess
import sys
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
KJELDE = ROT / "docs" / "brukarmanual"
MANUALAR = {  # kjeldefil -> namn på Word-fila (same namn som Google-dokumentet)
    "SNOWDEEP.md": "SNOWMAN Snowdeep – brukarmanual.docx",
    "BASE.md": "SNOWMAN Base – brukarmanual.docx",
    "OFFICE.md": "SNOWMAN Office – brukarmanual.docx",
    "GPS-KORT.md": "GPS-kort UM981 og UM980 – brukarmanual.docx",
}
FARLEG = re.compile(r"(?:passord|password)\s*=\s*\S{4,}", re.I)


def sjekk(md: Path) -> list:
    tekst = md.read_text(encoding="utf-8")
    feil = []
    for b in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", tekst):
        if not (KJELDE / b).exists():
            feil.append(f"{md.name}: biletet manglar: {b}")
    for m in FARLEG.finditer(tekst):
        feil.append(f"{md.name}: ser ut som eit passord: {m.group(0)}")
    return feil


def main():
    ut = Path(sys.argv[1] if len(sys.argv) > 1 else ROT / "dist-manualar").resolve()
    ut.mkdir(parents=True, exist_ok=True)
    feil = [f for k in MANUALAR for f in sjekk(KJELDE / k)]
    if feil:
        print("\n".join(feil))
        sys.exit(1)
    for kjelde, namn in MANUALAR.items():
        subprocess.run(["pandoc", kjelde, "-o", str(ut / namn), "--reference-doc=referanse.docx",
                        "--resource-path=."],
                       cwd=KJELDE, check=True)
        print(f"{namn}: {(ut / namn).stat().st_size // 1024} kB")


if __name__ == "__main__":
    main()
