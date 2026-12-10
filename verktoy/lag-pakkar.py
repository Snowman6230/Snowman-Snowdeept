#!/usr/bin/env python3
"""Lagar dei tre nedlastingane frå repoet – éin for kvart program:

    dist/SNOWMAN-Snowdeep.zip   til tråkkemaskinene (innhaldet i pc/, berre versjonsmapper som kan køyrast)
    dist/SNOWMAN-Base.zip        til Raspberry Pi-en ved antenna: berre korreksjonane (innhaldet i base/)
    dist/SNOWMAN-Office.zip      til kontor-PC-en på anlegget: kontorsida og anleggsdata (innhaldet i kontor/)
    dist/SNOWMAN-Base-GEO.zip    verktøy til PC: GEO-kalibrering (innmåling) av baseantenna (geokalibrering/)

Alle programma ligg i same repo (felles testing av samspelet). Oppdateringa i kvart program hentar berre si
eiga mappe (pc/, base/ eller kontor/), så pakkane blir haldne oppdaterte kvar for seg.

Bruk:  python verktoy/lag-pakkar.py [utmappe]      (standard: dist/)
Køyrer òg automatisk på GitHub ved kvar push til main (.github/workflows/pakkar.yml).
"""
import re
import sys
import zipfile
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
HOPP_OVER = {"data", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "test", "resultat"}
HOPP_OVER_FILER = {".DS_Store"}
HOPP_OVER_ENDINGAR = {".pyc", ".local.json"}


def _skal_med(rel: Path) -> bool:
    if HOPP_OVER & set(rel.parts):
        return False
    if rel.name in HOPP_OVER_FILER or any(rel.name.endswith(e) for e in HOPP_OVER_ENDINGAR):
        return False
    if rel.name == "config.json" or rel.name.startswith("ntrip-config"):
        return False  # lokale innloggingar skal aldri med
    return True


def _versjon(fil: Path, mønster: str) -> str:
    m = re.search(mønster, fil.read_text(encoding="utf-8"))
    return m.group(1) if m else "?"


def _skriv(z: zipfile.ZipFile, kjelde: Path, mål: str) -> int:
    n = 0
    for f in sorted(kjelde.rglob("*")):
        rel = f.relative_to(kjelde)
        if f.is_file() and _skal_med(rel):
            z.write(f, f"{mål}/{rel.as_posix()}")
            n += 1
    return n


def lag_snodjupne(ut: Path) -> Path:
    pc = ROT / "pc"
    appar = sorted(d.name for d in pc.iterdir() if (d / "start_snowman.py").exists())
    versjon = _versjon(pc / appar[-1] / "snowman_pc.py", r'VERSION\s*=\s*"([^"]+)"')
    namn = "SNOWMAN-Snowdeep"
    zp = ut / f"{namn}.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        n = 0
        for f in sorted(pc.iterdir()):
            if f.is_file() and _skal_med(Path(f.name)):
                z.write(f, f"{namn}/{f.name}")
                n += 1
        for a in appar:  # dei gamle prototypane (v1.2–v1.5) er ikkje med
            n += _skriv(z, pc / a, f"{namn}/{a}")
        z.write(ROT / "LICENSE", f"{namn}/LICENSE")
    print(f"{zp.name}: v{versjon}, {n + 1} filer")
    return zp


def lag_base(ut: Path) -> Path:
    base = ROT / "base"
    versjon = _versjon(base / "v1.0" / "konfig.py", r'VERSION\s*=\s*"([^"]+)"')
    namn = "SNOWMAN-Base"
    zp = ut / f"{namn}.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        n = _skriv(z, base, namn)
        z.write(ROT / "LICENSE", f"{namn}/LICENSE")
        z.writestr(f"{namn}/LES-MEG.txt", (
            "SNOWMAN Base – RTK-base og NTRIP-caster (berre korreksjonane)\n\n"
            "Tilrådd: Raspberry Pi ved antenna:  bash v1.0/installasjon/installer-linux.sh\n"
            "Windows (fast drift):  pakk ut utanfor OneDrive, opne v1.0 og dobbeltklikk INSTALLER-WINDOWS.bat\n"
            "NAS (Docker):  sjå v1.0/LES-MEG.md, kapitlet «SNOWMAN Base på NAS»\n\n"
            "Statusside: http://localhost:8780   Oppsett: http://localhost:8780/oppsett/ (lag administrator første gong)\n"
            "Full rettleiing: v1.0/LES-MEG.md\n\n"
            "Kontorsida og anleggsdata er SNOWMAN Office (eiga nedlasting, på ein PC). Programmet til tråkkemaskinene\n"
            "heiter SNOWMAN Snowdeep og er òg ei eiga nedlasting.\n"
        ))
    print(f"{zp.name}: v{versjon}, {n + 2} filer")
    return zp


def lag_kontor(ut: Path) -> Path:
    kontor = ROT / "kontor"
    versjon = _versjon(kontor / "v1.0" / "konfig.py", r'VERSION\s*=\s*"([^"]+)"')
    namn = "SNOWMAN-Office"
    zp = ut / f"{namn}.zip"
    pc = ROT / "pc"
    appar = sorted((d.name for d in pc.iterdir() if (d / "start_snowman.py").exists()),
                   key=lambda x: tuple(int(v) for v in x[1:].split(".") if v.isdigit()))
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        # kontor/ og pc/ side om side – Office startar SNOWMAN Snowdeep i Office-modus (kart og anlegg) frå pc/
        n = _skriv(z, kontor, f"{namn}/kontor")
        n += _skriv(z, pc / appar[-1], f"{namn}/pc/{appar[-1]}")
        z.write(ROT / "LICENSE", f"{namn}/LICENSE")
        z.writestr(f"{namn}/LES-MEG.txt", (
            "SNOWMAN Office – kontorsida og anleggsserveren, med kart og anlegg (SNOWMAN Snowdeep i Office-modus)\n\n"
            "Windows (fast drift):  pakk ut utanfor OneDrive (t.d. C:\\SNOWMAN-Office), opne kontor\\v1.0 og\n"
            "                       dobbeltklikk INSTALLER-WINDOWS.bat\n"
            "Windows (prøve):  dobbeltklikk START-SNOWMAN-OFFICE.bat i kontor\\v1.0\n\n"
            "Kontorsida:      http://localhost:8790 (lag administrator og ein brukar for maskinene første gong)\n"
            "Kart og anlegg:  http://localhost:8770 (terreng, trasear, hindringar, 3D – fana Office: Publiser)\n"
            "Maskinene: IP-adressa til PC-en, port 8790 (wifi på anlegget)\n"
            "Sanntid ute i bakken: send BERRE port 8791 vidare i ruteren (aldri 8790)\n"
            "Full rettleiing: kontor/v1.0/LES-MEG.md\n\n"
            "Mappa pc/ er SNOWMAN Snowdeep – Office brukar ho til kart og anlegg. Ikkje flytt ho.\n"
            "Korreksjonane (NTRIP) er SNOWMAN Base på Raspberry Pi-en – ei eiga nedlasting.\n"
        ))
    print(f"{zp.name}: v{versjon}, {n + 2} filer")
    return zp


def lag_geo(ut: Path) -> Path:
    geo = ROT / "geokalibrering"
    versjon = _versjon(geo / "v1.0" / "geokjerne.py", r'VERSION\s*=\s*"([^"]+)"')
    namn = "SNOWMAN-Base-GEO"
    zp = ut / f"{namn}.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        n = _skriv(z, geo, namn)
        z.write(ROT / "LICENSE", f"{namn}/LICENSE")
        z.writestr(f"{namn}/LES-MEG.txt", (
            "SNOWMAN Base – GEO-kalibrering: nøyaktig posisjon (innmåling) for baseantenna\n\n"
            "Windows:  pakk ut utanfor OneDrive (t.d. C:\\SNOWMAN-Base-GEO), opne v1.0 og dobbeltklikk\n"
            "          START-GEO-KALIBRERING.bat (første gong: installerer RTKLIB, krev nett).\n"
            "Sida opnar seg i nettlesaren: http://127.0.0.1:8785 (berre denne PC-en).\n\n"
            "Treng rådata-ZIP frå SNOWMAN Base (System › Rådata) med eigen base og ein referanse (TH/CPOS) samtidig.\n"
            "Full rettleiing: v1.0/LES-MEG.md og brukarmanualen for SNOWMAN Base.\n"
        ))
    print(f"{zp.name}: v{versjon}, {n + 2} filer")
    return zp


def sjekk_bat() -> None:
    """Windows-filene må ha CRLF. Med berre LF les cmd.exe dei feil («'d' is not recognized …»)."""
    feil = []
    for f in list((ROT / "pc").rglob("*.bat")) + list((ROT / "base").rglob("*.bat")) + list((ROT / "kontor").rglob("*.bat")) + list((ROT / "geokalibrering").rglob("*.bat")):
        data = f.read_bytes()
        if data.count(b"\n") != data.count(b"\r\n"):
            feil.append(str(f.relative_to(ROT)))
    if feil:
        sys.exit("Stoppa: desse .bat-filene manglar Windows-linjeskift (CRLF): " + ", ".join(feil))


def lag_oppdatering(ut: Path) -> Path:
    """v1.6.216: lita oppdateringspakke for maskinene – berre pc/, med same mappeoppsett som GitHub-zipen av greina
    («Snowman-Snowdeept-stabil/pc/...»), så start_snowman.py kan bruke same utpakking. Blir lagd på utgivinga «stabil»
    kvar gong greina «stabil» blir flytt (.github/workflows/oppdatering-stabil.yml)."""
    pc = ROT / "pc"
    appar = sorted(d.name for d in pc.iterdir() if (d / "start_snowman.py").exists())
    versjon = _versjon(pc / appar[-1] / "snowman_pc.py", r'VERSION\s*=\s*"([^"]+)"')
    zp = ut / "snowdeep-oppdatering.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        n = _skriv(z, pc, "Snowman-Snowdeept-stabil/pc")
    print(f"{zp.name}: v{versjon}, {n} filer, {zp.stat().st_size / 1e6:.1f} MB")
    return zp


def main() -> None:
    sjekk_bat()
    ut = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ROT / "dist"
    ut.mkdir(parents=True, exist_ok=True)
    if "--oppdatering" in sys.argv:
        lag_oppdatering(ut)
        return
    lag_snodjupne(ut)
    lag_base(ut)
    lag_kontor(ut)
    lag_geo(ut)


if __name__ == "__main__":
    main()
