# Arbeidsreglar for SNOWMAN by Alpindata

- Skriv på nynorsk – i grensesnitt, kommentarar, commit-meldingar og dokumentasjon.
- **Oppdater ENDRINGSLOGG.md ved kvar endring** (nyaste øvst, med dato, kva og kvifor). Ta med avgjerder.
- **Brukarmanualane (2026-12-09):** ved kvar endring i SNOWMAN Snowdeep, Base, Office eller i UPrecise-innstillingane
  skal manualen oppdaterast (`docs/brukarmanual/*.md`, bilete med `verktoy/manual-bilete.py`, Word med
  `verktoy/lag-manualar.py`) og lastast opp til Google Disk › «Snowman komplett pakke» i rett mappe (BASE, OFFICE,
  SNOWDEEP, GPS-kort innstillingar). Sjå `docs/brukarmanual/LES-MEG.md`. Same mappe har installasjonspakkane (zip) –
  legg inn ny zip når ein versjon blir flytt til `stabil`.
- **Oppdateringsvarsel (2026-12-10):** når `stabil` blir flytt, skal `pc/stabil.json` (versjon, dato, nytt, viktig) vere
  oppdatert i den commiten `stabil` peikar på – maskinene les varselet derifrå. `viktig: true` berre for rettingar
  eigaren seier er viktige. Arbeidsflyten `oppdatering-stabil.yml` byggjer då den vesle `snowdeep-oppdatering.zip`.
- Gjeldande PC-versjon: `pc/v1.6/`. Ny versjon = ny mappe (`pc/v1.7/`), eldre versjonar blir ikkje endra.
- Behald førargrensesnittet frå Driver v24. Ikkje lag nytt grensesnitt utan at eigaren ber om det.
- Simulert snødjupne skal aldri sjå ut som ekte måling. Demo skal vere tydeleg merka.
- Systemet skal fungere offline og vere leverandøruavhengig (Leica støtta, ikkje kravd).
- Aldri legg CPOS/NTRIP-innloggingar eller andre hemmelegheiter i repoet.
- Proprietær kode – sjå LICENSE. Ikkje legg til tredjepartskode utan å sjekke lisensen.
- **Oppdatering (2026-12-03):** maskinene hentar frå greina `stabil`. Flytt `stabil` berre når eigaren seier at ein versjon
  er prøvd i maskin og verkar (`git push origin <commit>:refs/heads/stabil` – det finst òg ein tagg «stabil» frå utgåva). Vanleg utvikling går til `main`.
- Test med simulert GNSS før push: `simuler-leica.py` (og `--terreng` + `testterreng.py` for snødjupne mot fasit).
- Spesifikasjon for terreng: `docs/TERRAIN-ENGINE.md`.
- **Terrengfargar (2026-12-15, v1.6.219):** fargar (dronefoto/ortofoto) er eige lag (`pc/v1.6/ortofoto.py`,
  `data/ortofoto/`) og skal aldri inn i høgderutenettet; RGB-verdiar skal aldri kunne bli høgder. Importen går i eigen
  prosess. Endrar du GeoTIFF-lesinga eller fargelaget: `python3 test/testortofoto.py`.
- SNOWMAN Base: `base/v1.0/` (eiga versjonsmappe, same reglar). **Berre satellittar og NTRIP** (avgjerd 2026-11-22) –
  ikkje legg andre funksjonar inn i Base. Endringar i casteren skal testast med
  `cd base/v1.0 && python -m unittest discover -s test` – testen brukar NTRIP-klienten i `pc/v1.6`.
- **Namn (2026-11-23):** programma heiter **SNOWMAN Snowdeep** (`pc/`, maskinene), **SNOWMAN Base** (`base/`) og
  **SNOWMAN Office** (`kontor/`). Bruk desse namna i alt som blir vist. Ikkje endre mappenamna, API-adressene
  (`/api/kontor…`, `/api/v1/…`), innstillingsnøklane (`kontor_*`) eller `--kontor` – oppdateringa og maskinene er avhengige
  av dei. «kontoret» og «snødjupne» som vanlege ord er framleis nynorsk. `TENESTE-SNOWMAN-KONTOR.bat` skal ikkje endrast
  (oppgåva i Windows peikar på ho, og ho køyrer medan oppdateringa skriv filer).
- **GEO-kalibrering (2026-12-10):** `geokalibrering/v1.0/` – eige verktøy (PC, port 8785) som reknar innmålinga av
  baseantenna frå rådata-ZIP-en i Base (statisk baseline mot TH/CPOS, RTKLIB via pyrtklib5). Ligg utanfor Base fordi
  Base berre skal gjere satellittar og NTRIP. Les berre filer – sender aldri noko til mottakar eller Base. Eiga zip
  `SNOWMAN-Base-GEO.zip`, Google Disk › BASE › «GEO kalibrering av BASE». Test:
  `cd geokalibrering/v1.0 && python -m unittest discover -s test`. Endrar du rådata-ZIP-formatet i Base
  (`radatazip.py`), må GEO-kalibreringa testast på nytt.
- SNOWMAN Office: `kontor/v1.0/` (eiga versjonsmappe, same reglar). Kontorsida, anleggspakke, forslag, maskinoversikt,
  deling og AI. Køyrer på ein Windows-PC på anlegget (port 8790, berre lokalt nett; port 8791 berre maskin-API for
  sanntid ute). Kart og anlegg er SNOWMAN Snowdeep i Office-modus (`snowman_pc.py --kontor`, port 8770 – 8765 og 8766 (HUD) er Snowdeep), starta av
  Office frå `pc/` i same zip – nye funksjonar i kartet blir laga i `pc/`, ikkje i Office. Test:
  `cd kontor/v1.0 && python -m unittest discover -s test` og `cd pc/v1.6 && python3 test/testkontorkopling.py`.
  Brot i API-et gir ny API-versjon; oppdater `SNOWMAN_MIN` i `kontor/v1.0/konfig.py` når SNOWMAN Snowdeep må oppdaterast.
  Ny versjon av SNOWMAN Snowdeep treng INGEN ny Office-versjon: Office følgjer VERSION i `pc/<nyaste>/snowman_pc.py`
  og varslar og oppdaterer kartet sjølv. Endrar du anleggspakka, maskin-API-et eller terrengformatet, auk både
  `SNOWMAN_MIN` og Office-versjonen (`kontor/v1.0/konfig.py`).
- **Logo (2026-12-03):** alle tre programma brukar same logo: kvite fjelltoppar over SNOWMAN, «by Alpindata · <program>»
  under (sjå `.brand` i `pc/v1.6/driver.html`). Same logo i utkast og materiell. Namnet på anlegget (t.d. Fjellsætra) skal
  ikkje stå fast i teksten – anleggsnamnet frå innstillingane er data.
- **Ny vising (2026-12-03, v1.6.194):** nytt skjermbilete i Snowdeep (panel til høgre, fem knappar nede, profilband).
  Klassisk vising (som v1.6.193) skal alltid kunne veljast i Innst. › System › Skjermbilete, og greinene
  `snowdeep-1.6.193`/`snowdeep-1.6.192` skal ikkje slettast. **Spør eigaren** om han vil behalde ny vising eller gå tilbake
  når han har prøvd ho (sjå prosjektdokumentet «snowdeep-ny-vising-1.6.194»). **Ved justering av skjermbiletet: spør
  først om kvar del av skjermen** – topplinja, kartet/3D, panelet til høgre (snødjupne, skjer, framfor, tverrprofil, tal),
  profilbandet og knappane nede (og «Meir») – kva som fungerer godt i praksis og kva som ikkje gjer det.
- SNOWMAN Snowdeep skal fungere fullt ut utan SNOWMAN Base og SNOWMAN Office. Begge er valfrie tilknytingar
  (Base: korreksjonar; Office: anleggsdata og deling). Det som kjem frå Office, blir lagra lokalt i maskina.
  Sjå VEGEN-VIDARE kap. 19.
