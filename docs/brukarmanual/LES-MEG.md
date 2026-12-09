# Brukarmanualane

Fire brukarmanualar med bilete, éin per mappe i **Google Disk › Snowman komplett pakke**:

| Kjelde | Google-dokument | Mappe på Google Disk | Gjeld |
|---|---|---|---|
| `SNOWDEEP.md` | SNOWMAN Snowdeep – brukarmanual | SNOWDEEP | `pc/` |
| `BASE.md` | SNOWMAN Base – brukarmanual (kap. 6: GEO-kalibrering) | BASE | `base/` og `geokalibrering/` |
| `OFFICE.md` | SNOWMAN Office – brukarmanual | OFFICE | `kontor/` (og kartet i Office-modus frå `pc/`) |
| `GPS-KORT.md` | GPS-kort UM981 og UM980 – brukarmanual | GPS-kort innstillingar | kommandoane i UPrecise |

Mappe-ID-ar på Google Disk (ikkje hemmelege): Snowman komplett pakke `1H-HP-DfKN17cXyBf586Xo9Q0ctkGI860`,
BASE `1Xz58AJGDD4iex2dcvMCrNMAGMuO75XBJ`, OFFICE `1bcXcn1s1ceVVGzXx2o7sFlm_-yMWPta9`,
SNOWDEEP `1jpIyq5pVVq3pyyqnR239wfqi4YemD4MH`, GPS-kort innstillingar `1rqF0yBRtfuM8Nx3c12JXe3xQTV0raRiO`,
BASE › GEO kalibrering av BASE `1eaKMJMUGRgrcC6LPBvW0aWsY_EhLIJ9B` (`SNOWMAN-Base-GEO.zip`).

## Regel (eigaren 09.12.2026)

**Manualane skal oppdaterast ved kvar endring** i SNOWMAN Base, SNOWMAN Office, SNOWMAN Snowdeep og i innstillingane
som blir gjorde i UPrecise. Same commit som endringa – eller rett etter – og same dag på Google Disk.

## Slik oppdaterer du

1. Endre teksten i `*.md` her. Oppdater «Gjeld:»-linja (versjon) og «Oppdatert:»-datoen øvst.
2. Har skjermbiletet endra seg: ta nye bilete med `python verktoy/manual-bilete.py` (sjå toppen av skriptet for
   testoppsettet – berre simulert mottakar og demobrukarar, aldri ekte passord). Sjå over bileta.
   Diagramma (`dg0*.png`) og forsidene (`cover_*.png`) blir laga for hand.
3. `python verktoy/lag-manualar.py` – lagar Word-filene i `dist-manualar/` og sjekkar at alle bileta finst.
4. Google Disk: last opp Word-fila til rett mappe som Google-dokument (konvertert), og legg den gamle versjonen i
   papirkorga. (Kontoret si Drive-kopling kan ikkje byte innhaldet i eit Google-dokument direkte.)
5. Ny programpakke (zip) i same mappe når programmet er endra: `python verktoy/lag-pakkar.py` frå greina `stabil`.

## Merk

- Bileta er tekne med simulert mottakar og simulert snø, og er merka TEST/SIMULERT – slik reglane krev.
- Ingen manual skal innehalde passord, CPOS/NTRIP-innloggingar eller andre hemmelegheiter.
- Logoen: kvite fjelltoppar over SNOWMAN, «by Alpindata · <program>» under.
