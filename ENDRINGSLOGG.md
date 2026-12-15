# Endringslogg – SNOWMAN by Alpindata

Alle endringar i SNOWMAN blir førte her, med den nyaste øvst.
Kvar oppføring seier **kva** som vart endra og **kvifor**. Detaljane står i git-historikken.

Merke: **Nytt** · **Endra** · **Retta** · **Fjerna** · **Avgjerd** (val som styrer vidare utvikling)

---

## 2026-12-15

### SNOWMAN Snowdeep v1.6.219 – terrengfargar (dronefoto/ortofoto) som eige lag i 2D og 3D
- **Bakgrunn (eigaren):** ønskte å importere terreng med originale naturfargar (ortofoto, dronekart, georefererte PDF-ar).
  Fekk «ser ut som eit bilete (8-bit)», «fleire band – berre det første» og «høgdesystem ikkje oppgitt». Bad først om
  analyse og forslag (prosjektdokumentet «forslag-terrengfargar-ortofoto»), så **«Godkjent: 2D og 3D»** (steg 1–3).
- **Analyse:** `analyse_geotiff()` las berre side 1 og band 1. Høgder og RGB 8-bit kan ikkje liggje i same TIFF-bilete
  (same datatype for alle band). Prøvefilene: «fargekart» = berre RGBA (ingen høgder, rutenett frå PDF brent inn);
  «terreng + originalfargar» = side 1 høgder + side 2 fargar; ortomosaikken (Google Disk, 3,9 GB) = RGBA 2,7 cm, WGS 84 UTM
  32, LZW i striper utan oversikt – ligg rett mot køyresporet 11.12 innanfor ca. 1 m.
- **Retta feil:** fem band lagra pikselvis vart lesne som eit rutenett på breidd × 5 der fargar/alfa vart høgder –
  utan feilmelding (stadfesta med testfil).
- **Steg 1 (`terrain.py`):** `klassifiser_geotiff()` – alle sider og band; fargar (8 bit, RGB/YCbCr, eller berre heiltal
  0–255) blir aldri høgder; uklart → ingen høgder. Høgder frå rett side/band (også planar og i store filer via
  `_read_window(band=)`). Nye meldingar: «Fila inneheld berre fargar … importer under Terrengfargar» og «Fila har òg fargar».
- **Steg 2 (ny `ortofoto.py`, API, 2D):** fargelag som flisepyramide (WebP, z14–z20, ca. 7 cm) i `data/ortofoto/`. Import
  i eigen prosess med låg prioritet (les fila éin gong, minnekartlagt mellomlager, reprojisering UTM 32/33 → Web Mercator,
  valfri forskyving N/Ø). API: `/api/ortho`, `/api/ortho/analyse(_path)`, `/import`, `/update`, `/delete`, `/avbryt`,
  `/rydd`, fliser på `/ortho/<id>/{z}/{x}/{y}.webp`. Innst. › Terreng › TERRENGFARGAR: liste, PÅ/AV, metning 0–200 %,
  lysstyrke, kontrast, gjennomsikt, høgdekurver oppå i 3D, tilbake til originalen. Følgjer BAKGRUNN.
- **Steg 3 (3D):** fotoet blir teikna inn i terrengteksturen og detaljflata (`paintBase`, `dPaint`) frå same fliser
  (`createImageBitmap`, LRU-mellomlager); ny måling berre når utsnittet blir bytt eller fliser kjem.
- **Avgjerder:** innstillingane ligg i Innst. › Terreng (ikkje Kart og GNSS som i forslaget) saman med laga. «Kantar» for
  snødjupne oppå fotoet er ikkje laga – spor og snødjupne ligg alltid oppå. Fordeling frå SNOWMAN Office er eige steg (4).
- **Testa:** ny `testortofoto.py` (24 sjekkar: høgder byte for byte med og utan fargar, RGB aldri høgder, plassering 3 cm,
  forskyving, gjennomsiktig kant, bibliotek og stiar); alle 20 pc-testar og Office-testane; nettlesar med simulator over
  Fjellsætra (2D og 3D, ingen JS-feil); import av 1 GB stripefil medan simulatoren køyrde: 33 s, 210 MB minne, posisjonane
  uendra (kvart 0,10 s, lengste opphald 0,107 s med og utan import). Manualen 5.1 og TERRAIN-ENGINE.md oppdaterte.

## 2026-12-11

### Avgjerd: deling mellom maskinene ventar (VEGEN-VIDARE kap. 6)
- **Spørsmål (eigaren):** «Om det er fleire maskiner i anlegget ser dei kvarandre i sanntid også?» Svar: nei – berre
  Office ser alle maskinene og dei delte målingane. Maskinene hentar ikkje noko frå kvarandre.
- **Avgjerd (eigaren):** «Vi venter.» Status og kva som står att er førte inn i kap. 6. Ingen kodeendring.

### «stabil» flytt til v1.6.218 (323dc36)
- **Avgjerd (eigaren):** «ja lag som stabil, lite hakking no». Feltlogg 11.12 08:17–08:27 (PC med Intel HD 620, Flate på,
  72 t, 22–49 km/t): 1 hol over 0,5 s (0,55 s) på 8 min, mot 19–26 i minuttet med v1.6.212 kvelden før. Ingen
  «tenesta heng etter mottakaren». Merkt som **viktig** i `pc/stabil.json`.
- Arbeidsflyten laga `snowdeep-oppdatering.zip` (v1.6.218). Nye `SNOWMAN-Snowdeep.zip` (v1.6.218) og
  `SNOWMAN-Office.zip` (1.5.4) på Google Disk; dei gamle er i papirkorga.
- **Merk:** utgåva «stabil» har laga ein tagg med same namn som greina. `git push origin <commit>:stabil` blir då
  avvist (tvetydig) – bruk `git push origin <commit>:refs/heads/stabil`. Lenkjene til maskinene (raw/stabil og
  refs/heads/stabil.zip) gir greina (sjekka 11.12). Taggen peikar på c86ae6b og er ikkje flytt (krev tvungen push –
  eigaren avgjer).
- **Tilbakemelding (eigaren):** trakkesporet heng litt etter maskina, mest i høgare fart enn ein trakkemaskin. Venta:
  maskina blir framskriven (0,65 s + alder), medan sporet berre blir teikna der det er målt. Ingen endring.

## 2026-12-10

### SNOWMAN Snowdeep v1.6.218 – tidlegare spor (Flate) stoppar ikkje lenger posisjonane
- **Bakgrunn:** feltloggar 10.12 frå PC-en med Intel HD 620. Med Flate «Siste trakking» var det 19–26 hol per minutt på
  1–5 s i posisjonane under køyring («tenesta heng etter mottakaren … 4000 byte ventar på porten»), både i v1.6.216 og
  v1.6.212. Med **Flate AV** (eigaren prøvde 22:02) var det null hol. Når maskina stod, var alt jamt.
- **Årsak:** (1) kartet henta tidlegare spor på nytt kvar gong det stoppa i 0,4 s – hol i posisjonane gav ny henting,
  som gav nye hol. (2) `area()` gjekk gjennom opptil 80 000 ruter (ca. 2 s) og heldt låsen på snøflateminnet under
  gjennomgangen; `ahead()` (FRAMFOR, kvart sekund) heldt låsen medan terrenget vart rekna for 190 punkt. Tråden som les
  mottakaren lagrar kvar posisjon i minnet og måtte vente. (3) Minnet vart 60 døgn i v1.6.211, og «Siste trakking» tok
  med alt sidan starten av den siste trakkinga.
- **Retta (avgjerd frå eigaren: «ja» til punkt 1–4):**
  1. Kartet hentar eit dobbelt så stort område éin gong, og på nytt berre når utsnittet går ut over det, ved ny zoom
     eller nye val – i køyring høgst kvart 15. s. Biletet blir laga med `toBlob` (stoppar ikkje skjermen).
  2. `area()` er mellomlagra i 60 s og går gjennom rutene i bolkar på 5000 med kort lås; `ahead()` les minnet éi rad om
     gongen under lås og reknar terrenget utan lås. Tunge løkker slepper andre trådar til (`time.sleep(0)`).
  3. «Siste trakking» sender tidsrommet (fra/til): berre den siste trakkinga blir vist. Ruter som er køyrde på nytt i
     økta, er med med den førre målinga si, og tel med i starten på trakkinga (`summary()`).
  4. Trådbyte kvart 2. ms (før 5) og 256 KB mottaksbuffer på porten (før 4 KB – feil sjekksum når bufferen var full).
- **Målt (80 000 ruter, kartet spør heile tida, «mottakar» 10 Hz):** forseinking i lesetråden maks 427 → 38 ms,
  p99 364 → 38 ms. Ny test `testflatelast.py`. Alle 19 pc-testar OK. Simulator 20 km/t: ingen JS-feil.
- Med samanslåinga teken bort (1.6.217). `stabil.json` klar for 1.6.218 (viktig).

### SNOWMAN Snowdeep v1.6.217 – samanslåinga av eldre spor er teken bort
- **Bakgrunn (eigaren):** Surface Pro 4, som gjekk jamt med v1.6.210 (5.12), hakka under drift med v1.6.216 – på alle
  innstillingar.
- **Analyse (simulator, 10 Hz, 1368 × 912 @ 2×, CPU 2× nedsett, kart som roterer, 6 min):** 1.6.210 og 1.6.216 var like
  fram til første sporbilete (3 min). Etter det fall 1.6.216 frå ca. 7,5 til 6,3–7,1 bilete/s, sjølv med halvparten så
  mange flater som 1.6.210 (500 mot 1000). 1.6.216 utan samanslåing var like jamn som 1.6.210. Kvar 200 m-rute vart eit
  stort lag som måtte skalerast og blandast inn for kvart bilete – verre di meir som er trakka. Ein variant der bileta
  vart teikna inn i kanvasen til flatene, var endå tregare (5,6). Yting-nivåa og oppdateringsvarselet hadde ingen skuld.
- **Avgjerd (eigaren):** «Ta samanslåinga heilt bort.» SPB-modulen, valet 0,25 / 0,5 m og raden i Yting-tabellen er
  fjerna (attende til teikninga i v1.6.214). Yting Lett / Normal / Kraftig og varselet blir verande. `sporRes` i gamle
  innstillingar blir ignorert.
- **Testa:** alle 18 pc-testar, JS-syntaks, simulator 4 min (7,1–8,1 bilete/s, som 1.6.210), ingen JS-feil. Manualen
  (14.1) oppdatert.

### «stabil» flytt til v1.6.216 (c86ae6b)
- **Avgjerd (eigaren):** v1.6.216 er prøvd i maskin og verkar – flytt «stabil», merkt som **viktig**.
- Arbeidsflyten «Oppdatering stabil» laga `snowdeep-oppdatering.zip` (4,2 MB, v1.6.216) i utgåva «stabil».
- Nye `SNOWMAN-Snowdeep.zip` (v1.6.216) og `SNOWMAN-Office.zip` (1.5.4) på Google Disk; dei gamle er i papirkorga.

### SNOWMAN Snowdeep v1.6.216 og Office 1.5.4 – varsel om ny versjon i maskinene, og mindre nedlasting
- **Bakgrunn (eigaren):** bad om ein analyse av korleis maskinene kan få varsel om oppdatering, og godkjende punkt 1–5:
  varsel i maskina, varsel via Office, versjon per maskin i Office, kartet i Office på same versjon som maskinene, og
  mindre nedlasting. Analysen viste at maskinene sidan ca. 23.10 har lasta ned heile repoet som zip (ca. 12 MB frå
  «stabil», 18 MB frå «main»), sjølv om programmet i `pc/v1.6` berre er ca. 4 MB.
- **Nytt:** `pc/stabil.json` – den godkjende versjonen (versjon, dato, kva som er nytt, `viktig`). Fila ligg i greina
  «stabil» og blir lesen derifrå.
- **Nytt (Snowdeep):** `oppdvarsel.py` ser etter ny godkjend versjon 1 min etter oppstart og kvar 6. time, og tek òg
  imot versjonen frå Office i hjarteslaget. `GET /api/oppdatering` og `POST /api/oppdatering/sjekk`. Ved ny versjon:
  prikk på Meir, knappen «⬆ Ny versjon», varsel øvst i Innst. › System med HENT NO / SEINARE (12 t). `viktig: true` gir
  raudt vindauge. Aldri under preparering – varselet kjem att når prepareringa blir stoppa. Ingenting blir henta før
  føraren trykkjer HENT NO. Git-installasjonar (utviklar) får ikkje varsel.
- **Nytt:** liten oppdateringspakke `snowdeep-oppdatering.zip` (berre `pc/`, ca. 4 MB). Arbeidsflyten
  `oppdatering-stabil.yml` byggjer ho og legg ho i utgåva «stabil» kvar gong greina «stabil» blir flytt
  (`lag-pakkar.py --oppdatering`). `start_snowman.py` prøver den vesle pakka først og hentar heile repoet om ho manglar.
- **Nytt (Office 1.5.4):** svaret på hjarteslaget har `snowdeep` (den godkjende versjonen). Maskinoversikta merkjer
  maskiner med eldre Snowdeep med «eldre».
- **Endra (Office 1.5.4):** kartet (`pc/`) følgjer no greina «stabil» i staden for «main», og blir aldri sett tilbake
  til ein eldre versjon. Zip-installasjonar hentar kartet frå den vesle pakka.
- **Avgjerd:** berre kartet i Office følgjer «stabil». Office sjølv (`kontor/`) følgjer framleis «main» (eigaren svarte
  ikkje på spørsmålet – kan endrast). `SNOWMAN_MIN` er uendra (API-et er bakoverkompatibelt).
- **Merk:** maskiner med v1.6.215 eller eldre hentar heile repo-zip-en éin gong til. Den vesle pakka finst først når
  «stabil» blir flytt neste gong.
- **Avgjerd (eigaren):** v1.6.216 blir merkt som **viktig** i `pc/stabil.json` (raudt vindauge). Maskiner med
  v1.6.215 eller eldre har ikkje varselet enno – det verkar frå neste godkjende versjon.
- **Testa:** `testoppdvarsel` (16), `testoppdatering` (liten pakke + reserve), alle 18 pc-testar, Office (24 testar),
  varselet i nettlesar (vanleg og viktig, prep, SEINARE), oppdatering 1.6.200 → 1.6.216 med den vesle pakka. Manualane
  (Snowdeep 14.2, Office 6.1) oppdaterte.

### SNOWMAN Snowdeep v1.6.215 – eldre spor blir slått saman til bilete (0,25 m eller 0,5 m)
- **Bakgrunn (eigaren):** kartet blir tyngre jo lenger økta varer (sjå v1.6.214). Eigaren spurde først om samanslåinga
  endrar korleis ein les trakka areal med snødjupne – svaret var nei (same fargar, same rekkjefølgje, fargane blir aldri
  teikna om etterpå), og eigaren bad om val mellom 0,25 og 0,5 m «alt etter kva pc ein bruker».
- **Nytt:** sporflater eldre enn 3 minutt blir kvart 20. sekund teikna inn i bilete-ruter på 200 × 200 m (same fargar,
  same rekkjefølgje, nyaste øvst) og tekne bort som flater. Talet på flater held seg på det 3 minutt gir (ca. 3 300 i
  Normal) same kor lenge økta varer.
- **Nytt:** Innst. › System › YTING › «Eldre spor (over 3 min) som bilete»: **0,25 m** (skarpare kantar, ca. 2,5 MB per
  rute) eller **0,5 m** (ca. 0,6 MB per rute). Standard etter yting: Lett 0,5 m, Normal og Kraftig 0,25 m. Tilrådinga
  under «i» viser òg oppløysinga. Valet gjeld spor som blir slått saman frå no av.
- **Avgjerd:** berre visinga. Punkta i økta, areal, prosent preparert, rapportar, 3D, estimatet framfor og Office er
  uendra. Reset spor tømer òg bileta.
- **Testa:** skjermbilete før og etter samanslåing (simulert UM981, 1440×960 @ 1,5×, maskina i ro): 0,001 % av
  bildepunkta ulike ved 0,25 m og 0,00005 % ved 0,5 m. 4,5 min prep: flatene stoppa på ca. 3 300 etter 3 min. Reset
  spor og valet testa, ingen JS-feil, 17 testar OK.

### SNOWMAN Snowdeep v1.6.214 – YTING: Lett / Normal / Kraftig, med tilråding for PC-en
- **Bakgrunn (eigaren):** Surface Pro 3 (4 GB) «hang veldig i trakkemodus og var veldig sein og rykkvis», med
  framskriving 0,65 s. Analysen: sporet på kartet får 10 flater per lagra punkt (5 striper + 5 sirklar, punkt kvart
  0,45 s) og blir teikna om ved kvar kartflytting – 3 190 flater etter 6 min, ca. 60 000 etter 2 t; JavaScript brukar
  under 5 % av tida, resten er teikning (kart 2× ved 150 % skalering, ×1,42 når kartet roterer, kanvas 50 % utanfor
  skjermen). Overgangen til 10 Hz (v1.6.207) dobla talet på flater.
- **Nytt:** Innst. › System › **YTING** med LETT / NORMAL / KRAFTIG og eit **i**-merke som opnar tilrådinga:
  prosessortrådar, minne, grafikk (WebGL) og målt biletfrekvens (3 s), med «BRUK TILRÅDD».
  - **Lett:** kart- og profilkanvas i 1× oppløysing, kanvas 15 % utanfor skjermen, sporet som éi flate kvart sekund
    (ikkje striper/sirklar), ingen piler, posisjon på skjermen kvart 0,4 s, profilane kvart 0,5–0,6 s, 3D 20 b/s, 1×,
    utan kantutjamning, 3D-detalj AV.
  - **Normal:** som før (standard).
  - **Kraftig:** posisjon kvart 0,1 s (kvar posisjon frå UM981 på 10 Hz), profilane 10 gonger i sekundet, 3D 60 b/s
    med inntil 2× oppløysing og høg detalj.
  - Tilråding: Lett ved ≤ 4 GB minne, ≤ 2 trådar, eldre Intel HD (2000–6000), Atom/Celeron eller under 30 b/s.
    Kraftig berre når grafikk (Iris Xe, Arc, RTX/GTX, Radeon RX/Pro, Apple M, UHD 7xx), ≥ 8 GB, ≥ 8 trådar og ≥ 55 b/s
    alle er oppfylte. Elles Normal.
- **Avgjerd:** berre visinga blir påverka. Punkta i økta blir lagra like tett, og snødjupne, snøflateminne, rapportar og
  det som går til Office er like i alle nivåa. Byte krev at skjermen startar på nytt, og er stengt medan preparering køyrer.
- Retta tekst: System › Skjermbilete sa «fem store knappar (Profil, …)» – fire sidan v1.6.212.
- **Testa:** simulert UM981 10 Hz, 1440×960 @ 1,5×: Lett gav 30 flater for 70 punkt (Normal/Kraftig ca. 10 per punkt),
  rett oppsett etter omstart for alle tre, info-dialogen, ingen JS-feil, 17 testar OK.
- **Neste (spurt eigaren først):** slå saman eldre spor til eitt bilete, så kartet ikkje blir tyngre gjennom økta.

### Nytt: SNOWMAN Base – GEO-kalibrering 1.0.0 (innmåling av baseantenna)
- **Bakgrunn (eigaren):** «Legg også til programmet vi laga for å kalibrere BASE for å sette posisjonen til BASE.»
  Det fanst ikkje noko program: innmålinga 29.11 vart rekna for hand i chatten med RTKLIB (convbin + rnx2rtkp). Eigaren
  sa ja til å lage eit program, så han kan gjere innmålinga sjølv (t.d. når basen blir flytt).
- **Nytt:** `geokalibrering/v1.0/` – lokal nettside på http://127.0.0.1:8785 (`START-GEO-KALIBRERING.bat`) og
  kommandolinje (`geo_kalibrering.py rekn <zip>`). Les rådata-ZIP-en frå Base (System › Rådata), gjer kjeldene om til
  RINEX (RTKLIB convrnx), reknar statisk baseline mot referansen (postpos: L1+L2, GPS, 15°, fix-and-hold, same som
  29.11), og gir koordinaten (ARP, ellipsoidisk), NN2000 (HREF2018B), UTM 32, UM980-kommandoane og verdiane til
  «Innmålt basepunkt» i Base, med rapport.
- **Kontrollar:** FIX ≥ 95 %, nok timar for baselinja (2/3/4 t), kvar time rekna for seg (≤ 1,5 cm plan / 3 cm høgd),
  GPS + GLONASS mot berre GPS (≤ 1 / 2 cm). Vurdering GODKJEND / BRUK MED VARSEMD / IKKJE BRUK.
- **Avgjerd:** eige verktøy, ikkje ein del av Base – Base skal berre gjere satellittar og NTRIP (2026-11-22).
  Programmet les berre filer og sender aldri noko til mottakar eller Base.
- **Avgjerd:** motoren er RTKLIB-EX via pyrtklib5 (MIT, installert med pip første gong) – same RTKLIB-variant som
  rnx2rtkp-utrekninga 29.11. Snowdeep brukar framleis pyrtklib (2.4.3); dei to påverkar ikkje kvarandre.
- **Testar:** 8 testar. RTKLIB sine testdata (0759 mot 3040, 3,3 km) koda som RTCM 3 slik Base lagrar dei, gir same
  koordinat som rnx2rtkp på dei originale RINEX-filene (under 3 mm). Nettsida testa i Chrome, og den ferdige pakka i
  eit reint Python-miljø. Ikkje prøvd på dataa frå 29.11 enno (ZIP-fila manglar her) – skal gjerast.
- **Nytt:** `SNOWMAN-Base-GEO.zip` i `verktoy/lag-pakkar.py` og på utgivinga «siste»; Google Disk › BASE ›
  «GEO kalibrering av BASE». Brukarmanualen for Base har nytt kap. 6.

## 2026-12-09

### Brukarmanualar for alle tre programma og GPS-korta – på Google Disk
- **Nytt:** `docs/brukarmanual/` – SNOWMAN Snowdeep, SNOWMAN Base, SNOWMAN Office og GPS-kort (UM981/UM980 i UPrecise),
  med skjermbilete (simulert mottakar, merka TEST) og forklarande diagram. `verktoy/manual-bilete.py` tek bileta på nytt,
  `verktoy/lag-manualar.py` lagar Word-filene (pandoc, stil i `referanse.docx`).
- **Nytt:** Google Disk › «Snowman komplett pakke» med mappene BASE, OFFICE, SNOWDEEP og GPS-kort innstillingar:
  installasjonspakkane (zip frå `stabil`, v1.6.213 / Base 1.5.3 / Office 1.5.3) og manualane som Google-dokument.
- **Avgjerd (eigaren):** manualane skal oppdaterast ved kvar endring i Base, Office, Snowdeep og i UPrecise-innstillingane.
  Lagt inn i CLAUDE.md. Kvifor: pakka skal vere komplett for installasjon seinare.
- Merknad: teksten under Innst. › System › Skjermbilete seier framleis «fem store knappar (Profil, …)» – sidan v1.6.212
  er det fire. Blir retta i neste versjon av Snowdeep.

### Greina `stabil` flytt til v1.6.213 – eigaren sa ja (svart kart med nord låst, før testen fredag)

### SNOWMAN Snowdeep v1.6.213 – kartet blir ikkje lenger svart med nord låst (ny vising)
- **Bakgrunn (eigaren, ny maskin-PC):** «Når eg trykker på "Roterer" så blir kartet svart i modus "Låst".»
- **Årsak (feil frå v1.6.200):** med nord låst fekk kartet høgrekanten `calc(0 + var(--nyPanelW))`. «0» utan eining
  er ugyldig i `calc()` med lengder, så kartet fekk breidda 0 og vart svart. Testen i v1.6.200 målte midten av kartet,
  ikkje breidda, og fanga det ikkje.
- **Retta:** `0px` i staden for `0`. Målt: kartet 980 px breitt (før 0), maskina midt på kartet i alle visingar.
  Klassisk vising var ikkje råka. Alle 17 testane OK.

## 2026-12-07

### SNOWMAN Base v1.5.3: luftlinje frå basen til kvar tilkopla maskin

- **Nytt:** «Tilkopla maskiner» på statussida har kolonnen «Avstand til base»: luftlinje (horisontal) frå
  baseantenna til maskina, og høgdeskilnaden (+ = maskina ligg høgare). Avstanden står òg i maskinlista og
  i kartet på oppsettsida (Oversikt). Kvifor: eigaren ville sjå kor langt unna maskinene er.
- Korleis: reknar frå GGA-en maskina sender til casteren (Snowdeep sender han kvart `gga_interval` s) og
  baseposisjonen i 1005/1006 (eller innmålt posisjon når 1005/1006 manglar). Haversine på kula (< 0,5 % avvik),
  høgd = GGA-høgd + geoideseparasjon mot ellipsoidisk basehøgd. Maskiner som ikkje sender GGA får «–».
- Over 20 km blir avstanden merkt gul: med éin base blir FIX tregare og mindre sikker med lang avstand
  (om lag 1 mm + 1 mm/km i tillegg). Posisjon eldre enn 60 s blir merkt «posisjon … gammal».
- Ingen ny lagring: posisjonen blir berre halden i minnet medan maskina er tilkopla, som før.
- Test: `test_gga_frå_maskina_blir_lagra` sjekkar avstand og høgdeskilnad.

### SNOWMAN Base v1.5.2: NN2000-høgd for basen, og panela på statussida held seg opne

- **Nytt:** Statussida viser no NN2000-høgda til baseposisjonen (H = ellipsoidisk h − geoidehøgd N) under
  den ellipsoidiske høgda, med N i parentes. Kvifor: eigaren såg berre ellipsoidisk høgd og ville sjå
  geoidehøgda òg. Dette er vising av basedata, innanfor avgjerda «berre satellittar og NTRIP».
- **Nytt:** `base/v1.0/geoide.py` og `geoide/href2018b.bin` (Kartverket HREF2018B, CC BY 4.0, same rutenett
  som `pc/v1.6/geoide`, lagra som millimeter og zlib-pakka, 200 kB). Kvifor: Base skal ikkje trenge
  numpy/tifffile/imagecodecs på Pi-en – fila blir lesen med standardbiblioteket. Avvik mot GeoTIFF-lesinga i
  Snowdeep < 0,01 mm.
- **Retta:** «Meldingstypar» og «Tilkopla maskiner» lukka seg att ved kvar oppfrisking (kvart 3. sekund).
  Årsak: variabelen heitte `open`, og i `ontoggle="open[…]"` peika han på `open`-eigenskapen til sjølve
  `<details>`, så tilstanden vart aldri lagra. No lagrar ein felles toggle-lyttar tilstanden i `OPNE`.
- Test: `TestGeoide` i `base/v1.0/test/test_base.py`; statussida testa i Chrome (panela opne gjennom fleire
  oppfriskingar, lukking blir hugsa).

## 2026-12-05

### Greina `stabil` flytt til v1.6.212 – eigaren sa ja (Profil-knappen bort, tydeleg STOR, profilane i Meir)

### SNOWMAN Snowdeep v1.6.212 – Profil-knappen nede teken bort (ny vising)
- **Bakgrunn (eigaren):** «Knappen Profil på menylinja treng kanskje ikkje å vere der, då førar kan trykke på profilane
  i høgre del av skjermen». Analyse levert; eigaren sa ja til alle tre forslaga.
- **Endra (berre ny vising):**
  1. Profil-knappen er teken bort frå knapperada nede – fire knappar att (Flate, START/STOPP PREPARERING,
     Fullskjerm/Kioskmodus, Meir), som får meir plass.
  2. «⤢ STOR» er ein tydeleg blå knapp nede til høgre på kvar liten profil i panelet (grå når boksen er open).
  3. «Profil langs» og «Profil på tvers» ligg øvst i «Meir» (gruppa Profil) som reserve.
- Klassisk vising er uendra (Profil-knappen er der som før). Panelet får framleis plass utan rulling i 1280 × 800.
  Alle 17 testane OK.

### Greina `stabil` flytt til v1.6.211 – eigaren sa ja («Siste trakking», snøminne 60 døgn)

### SNOWMAN Snowdeep v1.6.211 – «Siste trakking» i Flate-valet
- **Bakgrunn (eigaren):** «Kan du også legge til ein funksjon som heiter "Siste trakking". For det kan vere at det går
  lengre tid enn dei opsjonane som er i Snowman» (3–72 t).
- **Nytt:** «⟲ Siste trakking» i Flate-menyen (og i Innst.): flata frå den siste trakkinga før økta som går no blir
  brukt, same kor lenge sidan. Trakkinga er siste samanhengande periode med målingar utan opphald over 3 t (ei natt i
  fleire delar blir éi trakking). Knappen viser kor lenge sidan og arealet. På knappen nede: «Flate sist»; i
  fargeskalaen: «Blek = tidlegare spor (siste trakking)».
- **Endra:** snøflateminnet held på ruter i **60 døgn** (før 7), så valet verkar også etter lange opphald. Minnet har
  éi rute per m² (den nyaste målinga), så det veks berre med nytt areal, ikkje med tida. Ruter som alt er sletta (eldre
  enn 7 døgn før denne versjonen) kjem ikkje att.
- **Teneste:** `/api/surface/summary?before=<start på økta>` gir `sist` (h, start, slutt, area). Eksisterande felt uendra.
- **Ny test:** `test/testsisttrakking.py`. `testsnoindeks.py` brukar no KEEP_DAYS. Alle 17 testane OK.

### Greina `stabil` flytt til v1.6.210 – eigaren sa ja (framskriving 0,65 s som standard)

### SNOWMAN Snowdeep v1.6.210 – framskriving 0,65 s som standard
- **Avgjerd (eigaren):** «0,65 ser ut for å virke bra» – prøvd i maskina (UM981 10 Hz, «I UM981», Kart) med justeringa
  frå v1.6.209.
- **Endra:** standard for Innst. › Kart og GNSS › Framskriving av maskina er 0,65 s (før 0,1 s). Ein verdi som er
  vald for hand, blir verande. Berre visinga.
- Merknad: 0,65 s er meir enn alderen i loggen (≈ 0,35 s) – resten er truleg forseinking i visinga på PC-en i maskina
  (nettlesar/skjermkort). Andre maskiner/PC-ar kan trenge ein annan verdi.

### Greina `stabil` flytt til v1.6.209 – eigaren sa ja (justerbar framskriving av maskina)

### SNOWMAN Snowdeep v1.6.209 – justerbar framskriving av maskina
- **Bakgrunn:** eigaren etter v1.6.208: «kanskje litt betre». Feltloggen 16:36–16:39 (10 Hz, 453 m) viser at lesinga
  no er rett: éin posisjon kvart 0,1 s (6 % klumpar mot 42 %), alder når tenesta får han 0,33–0,62 s (før opptil 4,5 s),
  p95 0,46 s (før 1,42 s). Den faste delen (≈ 0,33 s) er truleg mest klokka på PC-en og kan ikkje målast sikkert.
  Eigaren: maskina ligg framleis litt **bak den verkelege plassen** i **Kart**, og ønskte ei justering.
- **Nytt:** Innst. › Kart og GNSS › **FRAMSKRIVING AV MASKINA** (− / +, 0–1 s i steg på 0,05 s, standard 0,1 s, blir
  hugsa). Kor langt fram maskina blir vist på kartet og i 3D i tillegg til alderen på posisjonen. Berre visinga –
  snødjupne, spor, areal og logg blir ikkje påverka.
- **Målt i simulator (10 Hz, 14 km/t):** 0,1 s → −0,4 m; 0,4 s → −1,6 m (kvar 0,1 s ≈ 0,4 m ved 14 km/t). Alle 16
  testane OK.

### Greina `stabil` flytt til v1.6.208 – eigaren sa ja (posisjonen frå UM981 kjem fram med ein gong)

### SNOWMAN Snowdeep v1.6.208 – posisjonen frå UM981 kjem fram med ein gong
- **Bakgrunn (eigaren):** «Vart ikkje så mykje betre. Framleis heng etter køyringa» – etter UM981 på 10 Hz («I UM981»).
- **Analyse av feltloggen frå maskina (05.12 16:23–16:29, 10 Hz, 99,7 % FIX):** kortet sender jamt kvart 0,1 s, men
  42 % av posisjonane kom inn i PC-en under 0,02 s etter førre (klumpar). Alderen når tenesta fekk posisjonen:
  median 0,59 s, p95 1,4 s, maks 4,5 s. To årsaker i lesetråden:
  1. Porten vart lesen med `read(4096)` og tidsgrense 0,2 s – lesinga venta til tidsgrensa før data vart gitt vidare.
  2. RTK-kontrollen (RTKLIB) rekna éin gong i sekundet i same tråd som les porten – posisjonane frå UM981 måtte vente.
- **Retta:**
  - Porten blir lesen med ein gong det ligg data klar (`in_waiting`).
  - RTK-motoren reknar i ein eigen tråd (kø). Same resultat: avspeling av RTKLIB-testdata gir 108/115 FIX og same
    spreiing som før. `parse_gga` har lås, så posisjonar frå to trådar aldri blir handsama samtidig.
- **Målt med simulator (10 Hz):** før kom posisjonane i par kvart 0,2 s (berre halvparten nådde skjermen); no éin kvart
  0,1 s. Alle 16 testane OK.

### Greina `stabil` flytt til v1.6.207 – eigaren sa ja (klar for UM981 på 10 Hz)

### SNOWMAN Snowdeep v1.6.207 – klar for UM981 på 10 Hz
- **Bakgrunn (eigaren):** «UM981 må sende oftare … for maskinførar må køyringa verke samanhengande og ikkje hakkete.»
- **Avgjerd:** UM981 skal sende posisjon 10 gonger i sekundet, rekna i kortet (RTK-modus «I UM981»). SNOWMAN sender
  framleis aldri kommandoar til mottakaren (regel frå 11.10) – kortet blir sett opp i UPrecise av eigaren:
  `GPGGA 0.1`, `INSPVAXA 0.2`, `SAVECONFIG` (RTCM MSM blir verande 1 Hz til kontrollen i RTKLIB). UM981 kan rekne RTK
  opptil 50 Hz.
- **Endra i SNOWMAN for 10 Hz:**
  - Sporpunkt blir lagra høgst kvart 0,45 s (eller etter 3 m), så økta og lagringa kvart 5. s ikkje blir 10 gonger
    større. Med 1 Hz er det uendra.
  - Skjermen hentar posisjonen kvart 0,2 s (før 0,25). Forseinkinga i mottakaren i framskrivinga er 0,1 s (før 0,25).
  - Kontrollen UM981 ↔ RTKLIB held på dei siste 60 posisjonane frå UM981 (før 20), så same epoke blir funnen også ved
    10 Hz.
- **Målt i simulator (10 Hz, 14 km/t):** kartet rører seg i 98 % av bileta (største steg 1,3 px), etterslep −0,3 m
  (om lag på plass), 1,8 sporpunkt per sekund. CPU i tenesta om lag som ved 1 Hz. Alle 16 testane OK.

### Greina `stabil` flytt til v1.6.206 – eigaren sa ja (maskina heng ikkje etter på kartet)

### SNOWMAN Snowdeep v1.6.206 – maskina heng ikkje etter på kartet
- **Bakgrunn (eigaren):** «Trakkemaskina flyttar seg tregt på kartet … sjølv om eg køyrer 10–15 km/t. Når ho heng etter
  blir det forvirrande for den som preparerer.»
- **Årsak:** mottakaren (UM981, `GPGGA 1`) sender posisjon 1 gong i sekundet, og posisjonen er alt litt gammal når
  skjermen får han (tid i mottakaren og tenesta + skjermen henta berre kvart 0,5 s). Framskrivinga frå v1.6.203 dekte
  tida til neste posisjon, men ikkje alderen. Ved 14 km/t låg kartet i snitt 1,4 m (opptil 3,3 m) etter.
- **Endra (berre visinga):** skjermen hentar posisjonen kvart 0,25 s med mottakar (før 0,5 s). Framskrivinga i kart og 3D
  tek med alderen på posisjonen (frå tenesta, + 0,25 s i mottakaren), og tida mellom posisjonane blir jamna. Høgst 2 s
  fram. Sporet, snødjupna, areal og logg brukar dei målte posisjonane som før.
- **Målt i simulator (1 Hz, 14 km/t):** før 1,4 m etter i snitt (maks 3,3 m); no −0,6 m (framfor) – simulatoren har
  ikkje forseinkinga på 0,25 s som mottakaren har, så i maskina skal det liggje om lag på 0.
- **Neste steg om det trengst (ikkje gjort):** la UM981 sende 5 gonger i sekundet (`GPGGA 0.2` og RTCM MSM 0.2) – krev
  omprogrammering av kortet og meir rekning i RTK-motoren. Spør eigaren først.

## 2026-12-04

### Greina `stabil` flytt til v1.6.205 – eigaren sa ja (terrengbakgrunn i profilen)

### SNOWMAN Snowdeep v1.6.205 – terrenget svakt i bakgrunnen av profilen
- **Bakgrunn (eigaren):** «ta bort dei tynne vertikale lyse strekene … litt kulare om terrenget viste svakt i staden for».
  Eigaren valde «terrenget ved sida av» (av tre forslag).
- **Endra:** rutestrekene kvar 5. m er tekne bort (begge visingar). Bak profilen blir det ekte terrenget 10 og 20 m ut
  teikna som svake silhuettar – langs: til kvar side, på tvers: framfor og bak; lengst unna svakast. Skalateksten heiter
  no berre «høgd ×…».
- **Teneste:** `/api/profil` har fått feltet `bg` i kvart snitt (terrenghøgder, berre til bakgrunnen). Eksisterande felt
  er uendra; snødjupne, snøminne og alt anna er urørt. Rekna éin gong per ny posisjon som før.
- Testa: `testskjer.py` og alle 16 testane OK; simulator utan JS-feil.

### Greina `stabil` flytt til v1.6.204 – eigaren sa ja (profilboksar, estimat i profilane, større tal)

### SNOWMAN Snowdeep v1.6.204 – profilane i panelet og i eigne flyttbare boksar, estimat og større tal
- **Bakgrunn (eigaren):** «Kan ein få estimert snøhøgde framfor maskina også i Profil?» – i begge profilane. Lengdeprofilen
  skal stå under «På tvers» i panelet, og kvar profil skal kunne opnast i ein eigen flyttbar boks (begge samtidig eller
  kvar for seg). Snødjupnetala skal vere tydelegare og gjerne større, utan at det går ut over kartet.
- **Analyse før endring:** profilen viste berre målt snø frå snøminnet. Estimatet «FRAMFOR» kjem frå målingane i økta
  (innanfor 10 m, næraste innanfor 6 m). Det kan lesast utan å endre noko anna.
- **Nytt (ny vising):**
  - Panelet: «På tvers» og under den ein liten lengdeprofil. Trykk på ein av dei (⤢ STOR) opnar ein eigen boks. Begge
    boksane kan vere opne samtidig. Dra i lista øvst for å flytte, i hjørnet nede til høgre for storleik; plass,
    storleik og kva som er ope blir hugsa. Profil-knappen nede opnar/lukkar boksen med lengdeprofilen.
  - Estimatet i begge profilane: gul skravering og gul stipla overkant, tal i gult «≈0,71 EST» – berre der snøminnet
    ikkje har målt snø, langs berre framfor maskina. Same vilkår som FRAMFOR (estimat på, under preparering/demo).
  - Snødjupnetala i profilane: 14 px i panelet, opp til 24 px i boksane (før 12 px). Tal som ville overlappe, blir hoppa over.
- **Endra (ny vising):** profilbandet nedst blir ikkje brukt. Panelet er gjort tettare (luft, merknaden under snødjupna
  på éi line, lågare talfelt), så alt får plass utan rulling i 1280 × 800. Snødjupnetalet øvst er like stort.
- **Uendra:** klassisk vising (profilbandet som før), tenesta, snødjupna, snøminnet, sporet, areal, loggar, HUD, kart,
  3D og FRAMFOR-boksen. Estimatmodulen har fått éin ny lesefunksjon; dei andre er urørte.
- Testa i simulator: boksane opnar, flyttar, endrar storleik og blir hugsa; Profil-knappen; byte ny ↔ klassisk; estimat
  med tomt snøminne; panelet 636 av 636 px; ingen JS-feil; alle 16 testane OK.

### Greina `stabil` flytt til v1.6.203 – eigaren sa ja (jamn rørsle i kart og 3D)

### SNOWMAN Snowdeep v1.6.203 – jamn rørsle i kart og 3D (mindre hakking)
- **Bakgrunn:** eigaren: «når eg køyrer så er det framleis litt hakking» – med ønske om at ingenting anna skal øydeleggjast.
- **Årsak:** førarskjermen hentar posisjonen om lag 2 gonger i sekundet. Kartet hoppa rett til kvar ny posisjon
  (1–2 m ved prepareringsfart) og stod stille i mellom.
- **Endra (berre visinga):** kartet glir jamt fram til der maskina vil vere ved neste posisjon (fart og kurs frå
  tenesta), på same tid som det går mellom posisjonane. 3D og frontrute brukar same framskriving (høgst 1 s fram).
  Under 0,5 m/s, ved hopp over 30 m, under zoom og i demo/avspeling blir kartet flytt straks som før.
- **Uendra:** sporet, snødjupna, arealet, loggen og alt som blir lagra, brukar dei målte posisjonane som før.
- **Målt i simulator (kart, 5 s):** før stod kartet stille i 97 % av bileta og hoppa opptil 10 px; no rørsle i kvart
  bilete, høgst 0,8 px per bilete, same snittfart (ingen etterslep). 3D/frontrute/horisont utan JS-feil; alle testane OK.

### Greina `stabil` flytt til v1.6.202 – eigaren sa ja (større tal under fargeskalaen)

### SNOWMAN Snowdeep v1.6.202 – større tal under fargeskalaen
- **Bakgrunn:** eigaren: tala under fargeskalaen i topplinja var for små og vanskelege å sjå i maskina.
- **Endra (ny vising):** tala er feite og kvite, 18 px (minkar til 13 px på smale skjermar, så alt får plass).
  Fargefelta er lågare (14 px) for å gi plass. «Preparert (ikkje målt)» og «Blek = tidlegare spor» er mindre tekst over
  to liner; i endrings- og målvisinga er tekstane 15 px. Klassisk vising er uendra.
- Testa i 1280 × 800 med 150 % skalering og 1024 × 768: ingen tekst går utanfor topplinja.

### Greina `stabil` flytt til v1.6.201 – eigaren sa ja (frontrute/3D midt i biletet)

### SNOWMAN Snowdeep v1.6.201 – 3D og frontrute midt i biletet
- **Bakgrunn:** eigaren: i frontrute (og 3D) låg biletet til høgre på visingsflata, også når han zooma lengst ut.
- **Årsak:** i ny vising (frå v1.6.194) hadde 3D-lerretet `width: auto`. Eit lerret får då breidda frå biletbufferen,
  som er skjermbreidda × skaleringa i Windows (125–150 %). Lerretet vart breiare enn kartflata og gjekk inn under
  panelet, så midten av biletet låg til høgre. Med 100 % skalering (som i simulatoren) synte det ikkje.
- **Retta:** lerretet har fast breidde (kartflata = skjermen minus panelet). Målt med 150 % skalering: 980 px før
  1272 px, frontrute og 3D midt i biletet.

### Greina `stabil` flytt til v1.6.200 – eigaren sa ja (for å prøve kartrettinga i 3D i maskina)

### SNOWMAN Snowdeep v1.6.200 – maskina på rett stad på kartet i 3D utanfor terrengmodellen
- **Bakgrunn:** eigaren køyrde utanfor terrengmodellen med 3D vald. Maskina låg til venstre for vegen han køyrde på.
  I Kart-visinga var det rett.
- **Årsak:** utan terrengmodell under maskina viser 3D det vippa kartet («horisont»). I ny vising (frå v1.6.194) står
  maskina midt i kartflata til venstre for panelet, men det vippa kartet vart lagt midt på heile skjermen – maskina
  kom då 150 px (halve panelbreidda) til venstre for posisjonen sin på kartet. Same feil i «Førar» og med nord låst opp.
- **Retta:** høgrekanten til kartet blir flytt inn med panelbreidda også i horisont, førar og nord opp. Klassisk vising
  er uendra. Målt i simulator: maskina og kartmidten innanfor 5 px i alle visingar, begge skjermbileta.
- Posisjonen frå GNSS og sporet var heile tida rett – det var berre teikninga av det vippa kartet.

### Greina `stabil` flytt til v1.6.199 – eigaren sa ja (for å prøve fartsrettinga i maskina)

### SNOWMAN Snowdeep v1.6.199 – rett fart når maskina står i ro
- **Bakgrunn:** eigaren stod i ro med RTK FLOAT og såg 2,9 km/t, og tidlegare 91,3 km/t (RTK FIX, SPOR 0 m).
- **Årsak:** farta vart rekna mellom to posisjonar som kom tett i tid – både i tenesta og på nytt i førarskjermen.
  Når posisjonen flytta seg 0,3 m på grunn av støy, gav det fleire km/t, og eit hopp på nokre meter (FLOAT) kunne gi
  over transportgrensa (49 km/t), som igjen kan gjere at køyringa ikkje blir merkt som preparert.
- **Retta:** farta blir rekna over 1–2,5 s. Flyttinga må vere større enn støyen for fix-typen (RTK FIX 0,12 m,
  FLOAT 0,8 m, anna 2,5 m) før maskina reknast å køyre. Hopp som ville gitt over 80 km/t blir ikkje brukte, og farta er
  medianen av det siste sekundet. Førarskjermen brukar no farta og kursen frå tenesta (éi kjelde).
- **Ny test:** `test/testfart.py` – i ro med FLOAT- og FIX-støy (0 km/t), hopp på 4 m (ingen fartstopp), køyring
  10 km/t ved 1–20 GGA i sekundet og stopp (0 innan 3 s).

### Greina `stabil` flytt til v1.6.198 – eigaren valde det for å prøve i maskina
- **Bakgrunn:** «Hent siste versjon» i maskina sa «du har siste versjon (v1.6.196)», fordi maskinene hentar frå `stabil`.
- **Avgjerd (eigaren):** flytt `stabil` til v1.6.198 no, så han kan prøve han i maskina. Om noko ikkje verkar, tek
  «Gå tilbake til førre versjon» maskina attende til v1.6.196 (lokal kopi).

### SNOWMAN Snowdeep v1.6.198 – knappane nede skal ikkje blinke
- **Bakgrunn:** eigaren melde at dei fem store knappane nede blinka, i alle visingar, både i ro og under køyring
  (opplevd når maskina var utanfor terrengmodellen). Det finst ikkje noko varsel som blinkar knappane – gjennomgang av
  koden og git-historikken viser at dei einaste blinkande elementa er åtvaringane for forbode område/trasé/hinder øvst.
- **Funne:** teksten på knappane vart skriven om kvart sekund sjølv utan endring, og heile knapperada vart måla på nytt
  saman med kartet under (Chrome si visning av ommåling). På ein treg grafikkbrikke kan det sjå ut som blinking.
- **Retta:** knappane får eige lag (`will-change`, `contain: paint`), og teksten blir berre skriven når han faktisk endrar seg.
- **Usikkert:** blinkinga lét seg ikkje framkalle med simulatoren. Blinkar det framleis i maskina, treng vi ein kort video.

### SNOWMAN Snowdeep v1.6.197 – ryddigare «Meir» i ny vising
- **Fjerna** frå «Meir» (berre i ny vising): Sentrer, Zoom inn, Zoom ut, Kart, Profil, Flate, Start prep og Fullskjerm. Alle finst
  allereie på skjermen (kartknappane, visingsvalet øvst til venstre og dei fem knappane nede). Eigaren påpeika at dei var doble.
- **Fjerna** «Tal» frå «Meir» i ny vising: tala står alltid i panelet til høgre, så knappen gjorde ingenting.
- **Endra:** dei ni knappane som er att, står i tre grupper med overskrift – Kartlag (Snødjupne, Spor, Maskin),
  Verktøy (HUD, Vêr, AI) og System (Innst., Reset spor). Arket er smalare og dekkjer mindre av kartet.
- **Nytt:** Reset spor spør før sporet på skjermen blir tømt (punkt frå kodegjennomgangen) – eitt feiltrykk skal ikkje tømme kartet.
  Gjeld både ny og klassisk vising. Lagra historikk og ei pågåande preparering blir ikkje rørte.
- Klassisk vising har same knapperad som før.

### Greina `stabil` flytt til v1.6.196
- **Kva/kvifor:** Eigaren sa ja (04.12 kl. 12.34). «Hent siste versjon» gir no Bakgrunn under Vel kartperspektiv
  (v1.6.195), breiare fargeskala og flyttbart innstillingsvindauge (v1.6.196). Vegen tilbake er uendra (klassisk vising,
  «Gå tilbake til førre versjon», greinene `snowdeep-1.6.193`/`snowdeep-1.6.192`).
- Del 2–4 av skjermen (kart/3D, panelet til høgre, profilbandet): ingen merknader no, kanskje seinare.

### Snowdeep v1.6.196 – breiare fargeskala og flyttbart innstillingsvindauge (ny vising)
- **Fargeskalaen i topplinja:** breie fargefelt som fyller plassen mellom logoen og GNSS-statusen, med talet (eller
  teksten) sentrert under kvar farge.
- **Innstillingane som eige vindauge:** dra i lista øvst («⚙ INNSTILLINGAR – dra for å flytte») for å flytte, og i det
  blå hjørnet nede til høgre for å gjere vindauget større eller mindre. Plass og storleik blir hugsa og passar alltid
  innanfor skjermen. Gjeld òg når innstillingane blir opna via «Meir».
- **Kvifor:** Eigaren (svar på spørsmåla om skjermdelane): fargeskalaen bør vere breiare med tala under fargane, og
  innstillingsvindauget skal kunne flyttast og skalerast så ein kan sjå det som er bak.
- Klassisk vising er uendra.

### Snowdeep v1.6.195 – «Bakgrunn» under Vel kartperspektiv
- **Kva:** Knappen Bakgrunn (kart/terreng på/av) ligg no i «Vel kartperspektiv», til høgre for Frontrute. Han har eigen
  stil (stipla kant, grøn når bakgrunnen er på) så han ikkje blir forveksla med perspektiva, og menyen blir ståande open
  så føraren ser at han slo av eller på. I ny vising er han teken bort frå «Meir»; i klassisk vising er knapperada uendra.
- **Kvifor:** Eigaren: enklare og meir logisk for føraren – bakgrunnen høyrer saman med korleis kartet blir vist.
- **Retta samstundes:** menyane «Vel kartperspektiv» og «Flate» vart pressa smale og kunne gå ut over venstre kant når
  knappen sat nær kanten (ny vising). Breidda blir no målt med heile skjermen ledig.

## 2026-12-03

### Greina `stabil` flytt til v1.6.194 (ny vising)
- **Kva:** `stabil` peikar no på v1.6.194, så «Hent siste versjon» i SNOWMAN Snowdeep hentar den nye visinga.
- **Kvifor / avgjerd:** Eigaren sa ja (03.12 kl. 09.31) og vil oppdatere frå SNOWMAN. Vegen tilbake er uendra:
  Innst. › System › Skjermbilete › KLASSISK, «Gå tilbake til førre versjon» (lokal kopi av v1.6.193), eller greinene
  `snowdeep-1.6.193` / `snowdeep-1.6.192`.


### Snowdeep v1.6.194 – NY VISING (nytt skjermbilete), med klassisk vising som val
- **Kva:** Nytt skjermbilete etter utkastet eigaren har godkjent (Design-utkast «SNOWMAN Snowdeep – utkast til nytt
  skjermbilete», A/A2/A3):
  - **Panel til høgre** (300 px): SNØDJUPNE (MIDT), SKJER V/H, FRAMFOR (estimat), tverrprofilen (same teikning som
    «Profil › på tvers», teikna heile tida) og tala (helling, fart, kurs, spor, areal, tid).
  - **Fem store knappar nede:** Profil, Flate, START/STOPP PREPARERING, Fullskjerm/Kioskmodus og Meir. «Meir» opnar den
    vanlege knapperada som eit ark (alle knappane som før, Innst. og Reset spor ligg der).
  - **På kartet:** Kart / 3D / Frontrute / ⋯ øvst til venstre, zoom og sentrer til høgre. Kart og 3D brukar flata til
    venstre for panelet; maskina står midt i kartflata.
  - **Profil:** band nedst over kartet med berre lengdeprofilen (tverrprofilen står i panelet). Handtaket øvst: dra
    opp/ned for større/mindre profil (180 px – nesten heile kartflata). Høgda blir hugsa.
  - Topplinja: logo, fargeskala og GNSS-status som før.
- **Korleis:** dei same elementa (same id) blir flytte inn i panelet (NYV i driver.html), så ingen tal blir rekna
  annleis. Klassisk vising flyttar dei tilbake. SNOWMAN Office (kartet i kontormodus) brukar alltid klassisk.
- **Vegen tilbake (avgjerd, eigaren):**
  1. Innst. › System › SKJERMBILETE › **KLASSISK (som v1.6.193)** – med ein gong, data og økt blir verande.
  2. Greina `stabil` står framleis på v1.6.193 – maskinene får ikkje v1.6.194 før eigaren seier ja.
  3. Heile programmet tilbake: «Gå tilbake til førre versjon» (lokal kopi) eller greinene `snowdeep-1.6.193` og
     `snowdeep-1.6.192` på GitHub (`TILBAKE_REF` peikar no på snowdeep-1.6.193).
  Claude skal seinare spørje eigaren om han vil behalde ny vising eller gå tilbake (sjå CLAUDE.md og prosjektdokumentet
  «snowdeep-ny-vising-1.6.194»).
- **Ikkje ny mappe (avgjerd):** ny vising ligg i `pc/v1.6` som v1.6.194 og ikkje i `pc/v1.7`. Data (kalibrering, terreng,
  historikk, snøflateminne), `.venv`, autostart og Office er knytte til `pc/v1.6`; ei ny mappe ville kravd flytting av
  data og ny installasjon i maskina. Klassisk vising er uendra og kan veljast når som helst.
- **Test:** simulert mottakar mot testterreng, 1280 × 800 og 1024 × 768, kart, 3D, profil (dra større), Meir, store
  knappar, byte ny ↔ klassisk og tilbake (elementa kjem på rett plass), ingen JS-feil; alle 15 testane OK.


### Office v1.5.3 og Base v1.5.1 – same logo som SNOWMAN Snowdeep
- **Kva:** Kontorsida (SNOWMAN Office) og status- og oppsettsida i SNOWMAN Base viser no same logo som førarskjermen:
  kvite fjelltoppar over SNOWMAN, «by Alpindata · Office» / «by Alpindata · Base» under. Før stod det berre
  «SNOWMAN Office» / «SNOWMAN Base» som tekst.
- **Kvifor:** Eigaren vil ha same logo i alle tre programma.
- **Avgjerd (eigaren):** namnet på anlegget skal ikkje stå fast i teksten i SNOWMAN (anleggsnamnet frå innstillingane
  er data og blir vist som før).

### Snowdeep v1.6.193 – tryggleik før montering i maskin (kodegjennomgangen 03.12, punkt 1–4, 9 og 10)
Eigaren bad om ein gjennomgang av koden før maskina skal brukast av førarar, og sa ja til tilrådinga om å rette
punkt 1–4, 9 og 10 først (rapporten: prosjektet «kodegjennomgang-snowdeep-2026-12-03»).
- **1 Innstillingane tolar straumbrot.** `snowman-config.local.json` blir skriven med fsync og ein reservekopi
  (`.bak`, den førre gode utgåva). Er fila øydelagd ved oppstart, blir reservekopien brukt og sett på plass att, den
  øydelagde blir teken vare på (`.oydelagd-<tid>`), og det står i feltloggen. Før: standardverdiar (ingen port, «kalibrering
  manglar») som så vart lagra over den gamle fila. Same reservekopi for `data/ui-config.json`. Test: `testinnstillingar.py`.
- **2 Snøflateminnet held farten når det veks.** Romleg indeks (blokker på 32 m) og lagring i eigen tråd, i bolkar.
  Målt med 500 000 ruter (om lag ei veke på Fjellsætra): kart heile anlegget 4,9 → 0,8 s, kartutsnitt 200 m 0,37 s;
  lagringa (1,6 s kvart 30. s) går ikkje lenger i GNSS-tråden – lengste venting for ei ny måling under lagring 0,18 s
  (før 1,7 s). Ved svært mange ruter i kartet blir naboskapsfilteret bytt med krav om at ¼ av kvar samla rute er målt.
  Test: `testsnoindeks.py` (same svar som full gjennomgang).
- **3 Posisjonen kjem først.** Posisjon og snødjupne blir lagra før snøflateminnet og tverrlinja. Feil i dei to blir
  skrivne i feltloggen (høgst kvart 5. min) og stoppar ikkje lenger GNSS (før: «INGEN DATA»).
- **4 Stabil oppdatering og gå tilbake til førre.** «Hent siste versjon» hentar frå greina **stabil** (berre versjonar
  eigaren har godkjent), ikkje `main`. Utviklar-PC kan velje `{"kanal": "main"}` i `data/oppdatering.json`; git-installasjonar
  er som før. Før kvar oppdatering blir versjonen som køyrer lagra i `data/forrige-versjon.zip`, og «Gå tilbake» legg han
  tilbake utan nett (og byter plass, så ein kan gå fram att). Utan kopi: v1.6.178 frå GitHub som før. Innst. › System viser
  kva «Gå tilbake» går til og kva kanal maskina følgjer. Test: `testoppdatering.py`.
- **9 Førarmodus.** Innst. › System › «LÅS INNSTILLINGANE MED PIN-KODEN»: Innst. (og Historikk) spør då etter PIN-koden
  (same kode som for kioskmodus), rett kode opnar i 15 min. Verktøylinja er open. Feil kode blir logga.
- **10 Status i raudt.** «GNSS AV – IKKJE TILKOPLA / INGA TENESTE» er raud (var grøn), mobil-GPS gul. Heile statusen får
  fargen (før berre øvste linja).
- **Avgjerd:** greina `stabil` startar på v1.6.193. Ho blir berre flytta når eigaren seier at ein versjon er prøvd og
  verkar. SNOWMAN Office og Base hentar framleis frå `main` (eiga avgjerd, krev ny Office-/Base-versjon).
- **Test:** alle 15 testane OK; ende-til-ende med simulert mottakar mot testterreng: snødjupne innan 0–2,2 cm av fasit.

## 2026-12-02

### Snowdeep v1.6.192 – tidlegare trakka spor synest i kartet og 3D (også utan GNSS)
- **Bakgrunn (eigaren):** «Flate 72 t» viste ingen tidlegare spor utan GNSS. Analysen viste tre grunnar: Flate-knappen
  styrte berre estimatet framfor maskina (krev posisjon), kartet viste aldri snøflateminnet, og 3D viste berre ±150 m
  rundt midten av terrengmodellen – med alle spor frå 7 døgn, uavhengig av Flate-valet.
- **Avgjerd (eigaren sa ja til 1–4):**
  1. **Kartet:** med Flate på blir snøflateminnet teikna for heile utsnittet, blekare enn sporet i økta og under det,
     farga etter snødjupne. Berre spor innanfor dei valde timane. Fungerer utan GNSS. Mange ruter blir slått saman
     (2, 4, 8 m) så kartet held seg raskt (maks 40 000 ruter). Ny teneste: `/api/surface/area`.
  2. **3D følgjer same val:** Flate AV = berre denne økta; elles berre spor frå dei valde timane (`maxh` til
     `/api/surface/cells`). Byte av val byggjer flata opp att utan å røre sporet i økta.
  3. **Utan GNSS opnar kart og 3D der det sist vart køyrt** (nyaste ruta i minnet, når ho er innanfor valet og
     terrengmodellen). Teksten seier «VISER DER DET SIST VART KØYRT». Elles midten av terrengmodellen som før.
  4. **Kor mykje som finst:** Flate-menyen viser areal for kvart val («siste 3 t · 1 920 m²» / «ingen spor»), og
     meldinga ved val seier kor mykje som finst eller at det ikkje finst noko. Ny teneste: `/api/surface/summary`.
- **Merk:** fargen i kartet er overflata minus det glatta terrenget som er lagra i minnet (rask, utan oppslag i
  terrengmodellen) – kan skilje litt frå sporet i økta ved skarpe terrengkantar. Legenda: «Blek = tidlegare spor».
- **Test:** testterreng med to lagra spor (2 t og 30 t): 72 t viser begge, 24 t berre det nye, AV ingen; 3D opna ved
  sist køyrde spor; ingen JS-feil. testsnofylling, testsnoklynge, testveg, testtransport og testkontorkopling OK.

### Snowdeep v1.6.191 – grå maskin i 3D og frontrute utan GNSS
- **Kva:** Utan GNSS-posisjon blir maskina no vist midt på terrengmodellen i 3D-terreng og Frontrute, men grå og
  gjennomsiktig. Teksten nedst seier «INGEN GNSS – MASKINA ER IKKJE PLASSERT (GRÅ) – VISER MIDTEN AV TERRENGMODELLEN».
  Når GNSS kjem, får maskina att fargane sine med ein gong.
- **Kvifor:** Eigaren meldte at maskina forsvann i 3D og Frontrute. Det var ein regel sidan v1.6.99 (ingen maskin utan
  posisjon), men då kunne ein ikkje sjå maskinmodellen utan mottakar.
- **Avgjerd (eigaren sa ja):** Maskina skal synast, men aldri sjå ut som ein målt posisjon – derfor grå, gjennomsiktig
  og tydeleg merkt. Snødjupne, spor og areal er framleis tomme («IKKJE MÅLT»).

### Snowdeep v1.6.190 – verktøylinja tilpassar seg skjermen
- **Kva:** Knappane på verktøylinja deler breidda og skalerer skrift og ikon med skjermen (10–13,5 px skrift, aldri
  mindre). **Innst., Start prep, Reset spor og Fullskjerm** står no alltid synlege til høgre. Får ikkje resten plass,
  rullar dei bak desse, og ei pil (› / ‹) viser at det er fleire knappar – trykk på pila for å bla. Regelen som sette
  skrifta til 8 px under 700 px er teken bort. «Store knappar (for hanskar)» er som før, men minstebreidda er auka frå
  58 til 64 px så «Snødjupne» ikkje blir kutta, og dei faste knappane til høgre gjeld der òg.
- **Kvifor:** Fullskjerm-knappen forsvann på skjermar under ca. 1375 px, og på 1024 px forsvann Innst. og Start prep.
  Då fanst det ingen synleg måte å kome ut av fullskjerm på. Eigaren bad om analyse og sa ja til forslag 1–4.
- **Målt (før → etter):** 1366 px: Fullskjerm skjult → alt synleg. 1280 px: Reset spor og Fullskjerm skjult → alt synleg.
  1024 px: AI, Innst., Start prep, Reset spor og Fullskjerm skjult → Flate, HUD, Vêr og AI ligg bak pila, dei viktige synlege.
  800 px: 8 knappar utanfor skjermen utan teikn → 7 bak pila, dei viktige synlege.
- **Avgjerd:** Reset spor er med i den faste gruppa sjølv om forslaget nemnde tre knappar: han står mellom Start prep og
  Fullskjerm, og rekkjefølgja frå Driver v24 skal ikkje endrast. I Office-modus kjem Office og Publiser i den faste
  gruppa (dei blir sette inn før Innst.).

### Snowdeep v1.6.189 – fresen i 3D med detaljfoto bakfrå
- **Kva:** Det nye detaljbiletet av fresen bakfrå er lagt på baksida av fresehuset og finisheren i 3D-modellen
  (`vendor/trakkemaskin-3d-fres-bak.webp`, eige materiale). Øvste del av bandet mellom dei gule skiene (kjededrift,
  armar, stållista) går på huset, nedste del (kamplata) på finisheren. Kjeldebiletet er lagra tapsfritt i
  `verktoy/kjelde/trakkemaskin-fres-bak-detalj.webp`; teksturen blir laga med `python verktoy/lag_maskinmodell.py --fres <bilete>`.
- **Kvifor:** Eigaren sende eit detaljbilete bakfrå etter tilbakemeldinga «ver nøye med detaljane på fres bakfrå».
- **Avgjerd:** Profilen frå sidefotoet stoppar no 0,2 m bak framkanten av fresehuset. Før la han ein smal kloss med
  det gamle bakfotoet over midten av fresen og dekte til armane og slangane som no er med i detaljfotoet.
  Dei gule skiene er framleis teikna (ikkje foto), så dei følgjer fresbreidda frå Innst. › Maskin.

### Snowdeep v1.6.188 – fresen i 3D ser ut som ein fres
- **Eigaren:** «Ver nøye med detaljane på fres bakfrå. Det du har laga ser ikkje ut som ein fres» (med eit bilete av
  maskina skrått bakfrå).
- **Før:** fresen var omrisset frå sida trekt ut i full fresbreidd – ein raud kloss på om lag 1,2 m med slangane i,
  og bakfotoet strekt over skrå flater.
- **No** blir fresen bygd for seg:
  - **fresehus (rotor)** i full breidd, lågt (0,6 m) med skrått lokk framme,
  - **finisher (kamplate)** som slepar flatt etter til bakkanten,
  - **gule skier** i kvar ende: høgast framme ved huset og lågare bakover,
  - **fresbom, armar og slangar** berre på midten (frå profilen, om lag 1,2 m breitt).
  Bakfotoet blir strekt så fresen i fotoet er like brei som fresbreidda i Innst. › Maskin (og frontfotoet tilsvarande
  for skjeret), så det ikkje blir hol i kantane. `lag_maskinmodell.py` målar breidda nedst i front- og bakfotoet.
- **Test:** isolert vising skrått bakfrå, rett bakfrå, frå sida og ovanfrå – fres med hus, finisher og gule skier,
  ingen JS-feil.

### Snowdeep v1.6.187 – 3D-modellen laga frå det nye biletet av maskina
- **Eigaren:** sende eit nytt bilete med fire visingar: oppe til venstre rett framfrå, oppe til høgre rett bakfrå,
  i midten frå venstre side og nedst frå høgre side.
- `verktoy/lag_maskinmodell.py` er gjort meir robust for dette biletet: dei to sidevisingane rørte kvarandre (fresen på
  den eine mot førarhuset på den andre) og blir no skilde ved å krympe biletet til det fell i to, og så gi kvar piksel
  til den næraste delen. Bakken og belta blir funne frå midtre halvdel av sidebiletet (toleranse 3 % av høgda).
- Fotoa og omrisset (`vendor/trakkemaskin-3d-*`) er laga på nytt; kjeldebiletet i `verktoy/kjelde/` er bytt.
  Nettlesaren hentar dei nye filene (`?v=2`).
- **Test:** isolert vising frå høgre, venstre, framme og bak ovanfrå – rett side, rett tekst, ingen JS-feil.

### Snowdeep v1.6.186 – fotomodell av trakkemaskina i 3D
- **Eigaren:** «bruk den nye trakkemaskinmodellen i staden for denne firkanta modellen» – og sende eit bilete av
  maskina i fire visingar (front, bak, venstre og høgre side) med Snowman Snowdeep-dekor. **Avgjerd:** forslag B
  (fotomodell), med alle fire visingane.
- **Korleis:** `verktoy/lag_maskinmodell.py` deler biletet i fire (`vendor/trakkemaskin-3d-{front,bak,venstre,hogre}.webp`)
  og hentar omrisset frå sida (`vendor/trakkemaskin-3d.json`). Ankerpunkt (skjer, belte, flaps) blir knytte til
  same mål som kartet (MFIG), så modellen passar med fotoet ovanfrå og Innst. › Maskin. Kjeldebiletet ligg i
  `verktoy/kjelde/`.
- I 3D blir omrisset trekt ut i to lag: **understell** (skjer, armar, belte og dekk, fres) i breiddene frå Innst. ›
  Maskin, og **overbygg** (førarhus og motor), om lag 0,58 × maskinbreidda. Kvar flate får fotoet for retninga ho
  vender mot: venstre og høgre sidefoto (rett tekst på begge sider), front- og bakfoto, fotoet ovanfrå på toppen.
  Baksida av skjeret og framsida av fresen, som ikkje finst på fotoa, er grå. Smale ting (rekkverk, spegelarmar,
  eksospipe) er ikkje med i forma, berre i fotoa der dei ligg på ei flate.
- **Uendra:** antennene, hellinga, Frontrute (gjennomsiktig skjer og armar frå før), måla. Lastar ikkje fotoa,
  blir klossmodellen brukt. Valet i Innst. › Maskin heiter no **MASKIN PÅ KARTET OG I 3D: FOTO / TEIKNING** og
  byter òg 3D-modellen.
- **Test:** isolert vising frå fem kantar (høgre, venstre, bak ovanfrå, front, rett ovanfrå) og i førarskjermen med
  demo: 3D, Frontrute og byte foto ↔ teikning fram og tilbake, ingen JS-feil.

### Snowdeep v1.6.185 – snøflata i 3D utan hol og trappetrinn
- **Bakgrunn (eigaren):** 3D-biletet av trakka spor hadde «hol» og «avstandar», og kanten såg ut som klossar.
  **Avgjerd (eigaren):** lag alle tre forslaga.
- **Endra (berre visinga i 3D – snødjupna, minnet og arealet er uendra):**
  1. **Runde fargeflekkar** (radius 0,75 rute) i staden for firkantar på lagra ruter – kanten følgjer sporet utan trapper.
  2. **Skrå kant:** utanfor sporet går flata ned til barmarka over 2 m (2/3 og 1/3 av snødjupna 1 og 2 m ut) i staden
     for ein loddrett vegg. Gjeld både lagra flate og sporet i denne økta.
  3. **Hol inntil 2 m** mellom lagra ruter blir fylte – lineært mellom snøruta på kvar side langs ei av fire retningar.
     Berre mellom snø, så sporet veks ikkje utover og stripa mellom to parallelle spor blir ikkje fylt.
- **Merk:** spor lagra før v1.6.184 har ofte større mellomrom (ein strek kvar 1 s); dei blir ikkje fylte, for då måtte
  SNOWMAN gjette. Frå v1.6.184 blir minnet lagra kvar 0,5 m, og saman med dette blir sporet heilt.
- **Test:** i nettlesar med testterreng: gamle, oppstykka data – snøflate 68 → 102 m² og mjukare kantar; data lagra
  slik v1.6.184 gjer – heilt spor med skrå kant. Ingen JS-feil.

### Snowdeep v1.6.184 – heilt spor: stillstand, transportgrense 49 km/t, fargar i avspelinga og heil snøflate i 3D
- **Bakgrunn (eigaren):** sporet etter maskina hadde mellomrom – i avspelinga (Dalevegen, Kyrkjevegen) og i 3D (berre
  spreidde ruter). På Kyrkjevegen var det mellomrom der eigaren stoppa for å lese av djupna, med FIX heile tida.
  Avspelinga viste dessutan alltid gult, så ein grop på 7 cm (fjerna asfalt) kunne ikkje sjåast.
- **Avgjerd (eigaren):** lag 1, 2 og 3 når det gir rett resultat utan feil i systemet. Transportgrensa skal vere
  **49 km/t** – maskina kan «ta laust» i nedoverbakke.
- **Årsaker:**
  - Posisjonar blir ikkje lagra når maskina står (under 30 cm flytting). Første punkt etter eit stopp kom difor meir
    enn 60 s etter det førre, og avspelinga og «Trakka område» trudde signalet var borte.
  - 40 km/t var transportgrensa – bilen køyrde fortare på delar av vegen.
  - Snøflateminnet lagra fresbreidda berre der kvar posisjon kom (1 gong i sekundet). I 30 km/t vart berre om lag
    11 % av midtlinja lagra, og 3D (etter omstart eller avspeling) viste spreidde ruter.
- **Retta:**
  1. **Stillstand bryt ikkje sporet:** eit stykke på opptil 10 m blir rekna som samanhengande same kor lang pausen var
     (avspeling, «Trakka område», trasé-dekning, areal). Prep-tida tel framleis ikkje pausar over 60 s.
  2. **Avspelinga fargar sporet etter den lagra snødjupna**, med same fargar og grenser som i maskina. TEST- og
     demoøkter (simulert snødjupne) er framleis gule, så dei aldri ser ut som ekte målingar.
  3. **Transportgrense 49 km/t**, og ho kan endrast under **Innst. › System › TRANSPORT** (10–150 km/t). Gjeld
     avspeling, «Trakka område», trasé-dekning, areal, prep-tid og drivstoff/økt-tal.
  4. **Snøflateminnet blir fylt kvar 0,5 m mellom posisjonane** (høgd og sidehelling interpolert), ikkje over hopp
     (> 30 m), pausar (> 5 s), ugyldig måling eller transport. Lagra ruter frå før blir ikkje fylte i ettertid.
- **Test:** `test/testtransport.py` (stopp 120 s med 8 m til neste punkt, 45 og 60 km/t, grense 49/40, prep-tid) og
  `test/testsnofylling.py` (30 og 12 km/t: heil midtlinje, før 11 %; 60 km/t og pause 10 s: ikkje fylt). I nettlesar:
  avspelinga gir grøn/oransje etter djupna, heilt over stoppet, tynn linje berre i 60 km/t, demoøkt gul, ingen JS-feil.
  testveg, testovergang, testkontorkopling, testsnoflate og Office-testane OK.

### Snowdeep v1.6.183 – veg i bratt bakke: rett snødjupne ved kvar kant i kart, 3D og snøflateminnet
- **Bakgrunn (eigaren):** på ein veg i bratt terreng kan det vere 0,5 m snø mot fjellsida og 3 m mot dalsida.
  Berre SKJER V/H og tverrsnittet i profilet viste det. Sporet på kartet fekk éin farge (midten), og snøflateminnet
  lagra breidda med hellinga til terrenget – på ein flat veg i ein bakke på 40 % vart kantane då om lag ±1,2 m feil.
- **Avgjerd (eigaren):** lag forslag 1 og 2; forslag 3 (strek for kvar kant i lengdesnittet) blir lagra i
  VEGEN-VIDARE (kap. 24).
- **1 – snøflateminnet:** med målt sidehelling (IMU eller antenne) blir breidda lagra i planet maskina står i.
  Utan målt helling (utrekna eller av): som før. Gjeld 3D, «sist målt her», estimatet framfor og den lagra flata i
  profilet.
- **2 – sporet i striper:** tenesta reknar djupna på tvers under midten av beltet (same utrekning som SKJER V/H, kvar
  0,25 m), og førarskjermen teiknar sporet i 5 striper med kvar sin farge – på kartet og i 3D. Utan linja (demo,
  ingen kurs, ingen RTK FIX): éin farge som før. Fargane og grensene er dei same som før.
- **Test:** `test/testveg.py` (bakke 40 %, flat veg, 1,7 m midt): linja gir 0,50 m mot fjellsida og 2,90 m mot
  dalsida, lagra ruter følgjer planet, utan målt helling som før. I nettlesar: stripene får rett farge på rett side,
  ingen JS-feil. testovergang, testtre, testkontorkopling og testsnoflate OK.

### Snowdeep v1.6.182 – Demo-knappen er flytta frå verktøylinja til Innst. › System
- **Avgjerd (eigaren):** prosjektet er så langt komme at Demo ikkje treng eigen knapp på skjermen. Val **b**: demoen
  i nettlesaren blir verande, men under **Innst. › System › DEMO** («▶ START DEMO» / «■ STOPP DEMO»).
  Oppstartsmenyen (SNOWMAN.bat) er uendra: «2 Demo – simulert mottakar» og «3 Test over terrengmodellane dine».
- **Kvifor:** knappen kunne avslutte ei ekte preparering ved eit uhell (trykkskjerm i maskina), og verktøylinja var full.
- **Endra:** Demo-knappen er fjerna frå verktøylinja. Innstillingane lukkar seg når demoen startar, og merket
  «DEMO – SIMULERTE DATA» øvst stoppar demoen når ein trykkjer på det. Køyrer ei preparering, blir føraren no spurd
  før ho blir avslutta. Merkinga av simulerte data er uendra (DEMO / SIMULERT overalt). Skjult i Office-modus som før.
- **Test:** i nettlesar: ingen Demo-knapp på verktøylinja, start frå Innst. › System, stopp med merket, ingen JS-feil.

## 2026-12-01

### Snowdeep v1.6.181 – posisjonen hang etter med profilet på (opptil 10 s) – retta, og forseinkinga blir målt
- **Bakgrunn (eigaren):** under testkøyring i bil låg maskina «fleire titals meter» bak. **Feltloggen 01.12.2026**
  viste kor gammal posisjonen var når han kom fram (PC-klokka − GGA-tida): 1,3–2,0 s i opptil 27 km/t utan profil,
  men **2–10 s** med ein gong profilet vart slått på (15:51:56), og 4,5 s i snitt på morgonturen med profil. I same
  periode mangla posisjonar og det kom rusk på porten: tenesta rakk ikkje å lese mottakaren.
- **Årsak:** førarskjermen spør etter profilet kvart 0,3 s. Kvart profil (74 punkt) rekna det glatta terrenget
  (49 terrengoppslag) på nytt for kvart punkt med lagra snøflate – over 3600 oppslag, om lag 0,6 s på ei rask maskin
  og meir på PC-en i maskina. Python gjer berre éin ting om gongen her, så lesinga av porten måtte vente.
- **Retta:**
  - Det glatta terrenget blir hugsa per 1 m-rute (og interpolert mellom rutene) til terrengmodellen blir endra.
    Snøflateminnet brukar det same når nye ruter blir lagra.
  - Terrengoppslag for eitt punkt utan numpy-tabellar: 157 → 8 µs.
  - Profilet blir rekna éin gong per ny posisjon; mellom posisjonane får førarskjermen det same svaret.
  - Resultat: profilet 625 ms → 3–5 ms. I simulert køyring (5 Hz) svarte profilet 59 gonger på 60 s før (om lag
    0,7 s kvar), no 191 gonger (avgrensa av spørjeintervallet).
- **Nytt – målt forseinking:** tenesta målar kor gammal kvar posisjon er ved mottak, og kor mykje det er over det
  lågaste dei siste 10 minutta (klokka på PC-en kan gå feil), saman med kor mange byte som ventar på porten.
  Feilsøk RTK viser det under «Posisjon (GGA) frå mottakaren» og åtvarar når det er meir enn 2 s over det vanlege.
  Feltloggen får ei FEIL-linje (høgst kvart minutt) når det skjer.
- **Test:** testovergang, testtre, testpxy, testsnoklynge, testkontorkopling, testsnoflate og sjølvtesten i
  rtksjekk.py OK. Rask og gamal terrengveg gir same høgd; hugsa glatta terreng er likt full utrekning.

### Snowdeep v1.6.180 – Feilsøk RTK: rett råd når porten ikkje er open (USB eller Bluetooth)
- **Bakgrunn (eigaren):** «Porten er open» gav alltid Bluetooth-råd («lampa blir blå», «par på nytt»), også når
  mottakaren sit på USB (UM981-02 på COM3 – «USB Serial Port»). Eigaren har ikkje lenger mottakar med Bluetooth.
- **Endring:** rådet følgjer no porttypen. Bluetooth-port: same råd som før. USB/kabel: sjekk straum og kabel (prøv ein
  annan USB-port), lukk andre program som brukar porten (UPrecise, SJEKK-IMU, eit anna SNOWMAN-vindauge), og vel nytt
  COM-nummer under Innst. › GNSS om Windows har gitt porten eit anna nummer. Rådet ved mange sjekksumfeil nemner òg
  kabel, ikkje berre Bluetooth.
- **Test:** sjølvtesten i `rtksjekk.py` sjekkar begge porttypane.

### SNOWMAN Snowdeep v1.6.179 – den stipla gule linja (planet maskina står i) er fjerna frå profilet
- **Eigaren:** «Kva viser den stipla gule linja som går i overkant av maskina? Den er missvisande og forvirrande.»
- Linja var planet maskina står i: ei rett forlenging av hellinga under maskina (GNSS-høgd og gradient) gjennom
  heile profilet. 20–30 m unna har ho ingenting med terreng eller snø å gjere. Ho ligg over eller under snøen i
  brekk og søkk og kan forvekslast med snøflata.
- Linja er fjerna frå begge profila og frå forklaringa, og planet er ikkje lenger med i høgdeskalaen.
- Planet blir framleis brukt der det ikkje finst snøflate under maskina. Tenaren sender det framleis (`plan`).
- **Testar:** førarskjermen med oppdikta profil. Ingen gul linje, maskina står på snøflata, utan JS-feil.
- **Tilbakerulling:** til v1.6.178 (greina `snowdeep-1.6.178`).

### SNOWMAN Snowdeep v1.6.178 – samanhengande snølag, alder på snøflata og maskina på underlaget
- **Eigaren:** «Ja, men ikkje lag dei sonene som viser vertikalt på bilda no. Den er missvisande. Samme skalering på
  kvart nytt snølag … og maskina må vere i plan med underlaget slik at det ikkje er luft under den.»
- **Snølaga:**
  - Kvart lag har éin og same farge heile vegen.
  - Bleikinga etter alder (v1.6.176) er fjerna. Ho gav loddrette soner gjennom laga og fekk snøen til å sjå ulik ut.
- **Alderen:**
  - Han blir vist med linjestilen på snøflata: heil kvit linje for siste time, grå stipla under 24 t og grå prikka for
    eldre (inntil 72 t).
  - Tala har framleis alderen, til dømes «1,64 · 5 t».
  - Forklaringa er oppdatert.
- **Retting av feil frå v1.6.177:** den kvite snøflata og den stipla linja for planet maskina står i, vart borte då
  laga kom inn. Begge er tilbake.
- **Maskina på underlaget:**
  - Maskina står på snøflata som er teikna (minnet) der ho finst. Elles står ho på planet, og til sist på terrenget.
  - Høgda og hellinga kjem frå ei rett linje tilpassa flata under heile beltet (minste kvadrat). Langs er beltet
    4,6 m kring midten av beltet. På tvers gjeld heile maskinbreidda.
  - Den grå skjerlinja på tvers følgjer same linja.
  - Før vart hellinga rekna frå to punkt (±2 m) på planet. Planet kan ligge over eller under snøflata som er teikna,
    og det gav luft under maskina.
- **Testar:** førarskjermen med oppdikta profil: krumt terreng, planet 15 cm over snøflata og alder 0 t / 5 t / 2 d.
  Laga er samanhengande, maskina og skjerlinja ligg på snøflata og linjestilane viser alderen, utan JS-feil.
- **Tilbakerulling:** til v1.6.177 (greina `snowdeep-1.6.177`).

### SNOWMAN Snowdeep v1.6.177 – snøen i profilet som horisontale lag
- **Eigaren:** «Snøen kjem lagvis horisontalt, ikkje vertikalt som på bildet.»
- **Før:** kvar meter vart fylt i éin farge for heile djupna, så profilet såg ut som loddrette stripar. Med blekare
  farge for eldre målingar gav overlappen mellom stripene i tillegg mørke loddrette skøytar.
- **No:** snøen er lag parallelt med terrenget. 0–0,3 m raudt, 0,3–0,5 m oransje, 0,5–0,8 m gult, 0,8–1,2 m grønt,
  1,2–1,6 m lyseblått og over 1,6 m blått, med grensene og fargane frå kartet. Den øvste fargen viser djupna, og djup
  snø syner alle laga under. Tynne mørke linjer skil laga.
- Kvart lag er éin samanhengande flate for kvart stykke med same aldersklasse (< 1 t, < 24 t, eldre), så det blir
  ingen loddrette skøytar. Alderen bleikar heile stykket som før.
- **Testar:** førarskjermen med oppdikta profil (djupne 0,1–1,7 m, alder 0 t / 5 t / 2 d). Laga følgjer terrenget,
  utan JS-feil.
- **Tilbakerulling:** til v1.6.176 (greina `snowdeep-1.6.176`).

### SNOWMAN Snowdeep v1.6.176 – alderen på målingane i profilet
- **Eigaren:** «Ja» til å vise kor gamal snødjupna i profilet er. Framfor maskina viser profilet djupna frå
  snøflateminnet, slik ho var sist det vart målt der, inntil 72 t gamal.
- `skjer.profil` sender `age` (timar) for kvart punkt, frå `SnowSurface.at` (vekta alder på rutene rundt).
- **Førarskjermen:**
  - Snøbandet er sterkast for målingar under 1 t, blekare under 24 t og blekast for eldre.
  - Tala får alderen etter seg, til dømes «0,83 · 5 t» og «0,89 · 2 d». Ferske målingar har berre talet.
  - Forklaringa nedst seier «blekare = eldre måling».
- **Testar:**
  - `testskjer.py`: ALT OK.
  - Simulert køyring med `age` frå tenaren.
  - Førarskjermen med oppdikta aldrar (0 t / 5 t / 2 d): bleikinga og tala er rette, utan JS-feil.
- **Tilbakerulling:** til v1.6.175 (greina `snowdeep-1.6.175`).

### SNOWMAN Snowdeep v1.6.175 – retting: maskina står på snøen i lengdeprofilet
- **Eigaren:** «Bildet som viser langs køyreretninga ser det ut som snøen er over maskina.»
- **Feil frå v1.6.174:** lengdeprofilet glei bakover mellom oppdateringane, men maskina vart teikna på høgda frå siste
  posisjon (s = 0). I motbakke eller nedoverbakke låg ho då under eller over snøen, med feil på helling × glidd
  lengd. Ved hopp i posisjonen, som i simulatoren (27 m/s), kunne glidinga bli 40 m.
- **Retting:**
  - Høgda og hellinga til maskina blir lesne av der ho er no (s = ds), lineært mellom punkta.
  - Planet glir saman med terrenget igjen.
  - Glidinga er høgst 5 m og berre i 0,3–8 m/s. Elles står profilet stille.
- **Kontroll:** ved s = 0 låg snøflata (minne) og planet maskina står i innanfor 6 cm av kvarandre, med djupne 0,88–0,91 m.
- **Testar:** simulert køyring i bakke over testterrenget. I fire bilete med 0,7 s mellomrom står maskina på snøflata,
  utan JS-feil.
- **Tilbakerulling:** til v1.6.174 (greina `snowdeep-1.6.174`).

### SNOWMAN Snowdeep v1.6.174 – raskare profil, tydeleg snødjupne i profilet og maskina sett bakfrå
- **Eigaren:** «Profil er veldig treg på skifte av terreng når maskina beveger seg. Litt vanskelig å sjå kva snødjupna
  er også på profilkartet. Endre også maskina slik at den blir lik den nye.»
- **Raskare:** profilet blir henta kvart 0,3 s (før 1 s) og teikna 10 gonger i sekundet. Tenaren svarer på 10–16 ms.
  Ho sender no også alderen på posisjonen (`age`) og farten (`spd`). Mellom oppdateringane glid lengdeprofilet, med
  terreng, snø og rutenett, bakover med farten × tida sidan posisjonen, høgst 1,5 s. Planet maskina står i følgjer
  maskina. Før kunne profilet liggje opptil 2 s etter med 1 Hz GNSS.
- **Snødjupna:**
  - Terrenget er fylt i jordfarge (før raudt, som var forveksla med «< 0,4 m»).
  - Snøen mellom terreng og snøflate er fylt i djupnefargen, med same grenser og fargar som kartet.
  - Djupna står i tal kvar 10. m langs og kvar 5. m på tvers, men ikkje rett under maskina.
  - Forklaringa nedst er oppdatert.
- **Maskina på tvers** er no sett bakfrå i staden for ein raud boks: beltar, raudt karosseri med motorgrill og baklys,
  førarhus med bakvindauge og varsellamper, feste og fres med gule flapsar i fresbreidda. Ho følgjer hellinga.
  Lengdeprofilet har fotoet frå v1.6.165.
- **Testar:** SNOWMAN med simulert GNSS over testterrenget, kalibrert, med snøflateminne.
  - `/api/profil` svarar på 10–16 ms.
  - Profilet viser snøband i farge med tal (1,14–1,42 m) og maskina bakfrå, utan JS-feil.
  - `rtksjekk` OK.
  - I sandkassa mangla `imagecodecs` for geoidefila. Det gjeld berre testmiljøet.
- **Tilbakerulling:** til v1.6.173 (greina `snowdeep-1.6.173`).

### Vegen vidare kap. 23: snøkart utanfor terrengmodellen (oversiktslag) – ventar
- Eigaren spurde kvifor snøkartet berre kan visast der terrengmodellen er, og bad om for og imot. Etter analysen sa han:
  «Ikkje nå, men sett det inn på vegen vidare.»
- Analysen og tilrådinga står i docs/VEGEN-VIDARE.md kap. 23. Tilrådinga er ein ny lagtype «oversikt» (DTM10) for
  snøkart, 3D og bakgrunn, som aldri blir brukt til snødjupnemåling.
- Ingen kodeendring.

### SNOWMAN Snowdeep v1.6.173 – større utsnitt i snøkartet: opp til ±5 km
- **Eigaren:** «Kartet viser berre eit begrensa område. Ønsker å vise eit større utsnitt.»
- Vala for utsnitt er no ±300 m, ±600 m, ±1,2 km, **±2,5 km** og **±5 km**. Grensa i tenaren er heva frå 1500 til
  5000 m.
- **Kostnad:** rutenettet er framleis om lag 300 × 300 (steg = half/150), så utrekninga tek like lang tid. Rutene blir
  større: 17 m ved ±2,5 km og 33 m ved ±5 km. Med zoomen frå v1.6.172 kan ein sjå nærare, men oppløysinga er den same.
  Vel eit mindre utsnitt for detaljar.
- Målestokken går no til 2 og 5 km, og viser «km» frå 1000 m.
- Kartet kan berre vise der terrengmodellen har data. Utanfor er det tomt.
- **Testar:** SNOWMAN med eit syntetisk terreng på 12 × 12 km (20 m) og demovêr:
  - `/api/snowmap` ved ±600 m, ±2,5 km og ±5 km: ok, n = 301, om lag 1,1 s kvar
  - førarskjermen byter til ±5 km med målestokk 2 km, utan JS-feil
- **Tilbakerulling:** til v1.6.172 (greina `snowdeep-1.6.172`).

### SNOWMAN Snowdeep v1.6.172 – zoom og forskyving i snøkartet (estimat frå vêrmodell)
- **Eigaren:** «Ønsker å kunne zoome inn og ut og forskyve estimatkartet også.»
- Snøkartet kan no zoomast og forskyvast. Det blir gjort på skjermen, utan ny utrekning:
  - knappane **+**, **−** og **⤢** (heile kartet) nede til høgre på kartet, 44 × 44 px for hanskar
  - musehjulet zoomar rundt peikaren
  - dra med finger eller mus for å forskyve
  - knip med to fingrar for å zoome
  - eit kort trykk (under 6 px rørsle) les av staden som før
- Zoom frå 1× til 8×, og visinga blir halden innanfor kartet. Ved zoom er biletet jamna ut.
- Målestokken vel 10–1000 m etter zoomen. Maskina, valt punkt og snøproduksjon følgjer zoomen.
- Zoomen blir verande når kartet blir rekna på nytt kvart 10. minutt. Han blir nullstilt når snøkartet blir opna og
  når utsnittet ±300/600/1200 m blir endra.
- **Testar:** førarskjermen med oppdikta snøkart:
  - +, + og dra frå 500 m til 100 m målestokk, kartet forskyvd
  - musehjulet zoomar
  - trykk etter zoom les av rett rute
  - utan JS-feil
- **Tilbakerulling:** til v1.6.171 (greina `snowdeep-1.6.171`).

## 2026-11-30

### SNOWMAN Snowdeep v1.6.171 – «Snowdeep» på taket i fotoet ovanfrå
- **Eigaren:** «Endre det til Snowdeep.»
- I fotoet til eigaren er «Sowdeep» fjerna: x 848–899, y 230–437 i originalen er fylt med raudt, interpolert mellom
  kantane rad for rad.
- «Snowdeep» er skrive inn med Poppins Bold (OFL), rotert så teksten les nedanfrå og opp, som originalen. Teksten har
  same x-høgd (23 px), same grunnlinje (x 885) og same start (y 430).
- `vendor/trakkemaskin-ovanfra.webp` er bytt (133 kB, `?v=5`). Måla er uendra.
- **Testar:** foto og teikning med tre sett mål, utan JS-feil.
- **Tilbakerulling:** til v1.6.170 (greina `snowdeep-1.6.170`).

### SNOWMAN Snowdeep v1.6.170 – fotoet ovanfrå med gjennomsiktig bakgrunn frå eigaren
- **Eigaren:** «Her er transparent» – same bilete som i v1.6.169, men med gjennomsiktig bakgrunn (RGBA).
- Kantane blir reinare enn med frikoplinga frå svart. Måla er like innanfor ±2 px (skjer y 4–720, beltar y 9–705,
  fres y 4–719, x 112–2088), så måla frå v1.6.169 gjeld framleis.
- `vendor/trakkemaskin-ovanfra.webp` er bytt (133 kB, `?v=4`).
- Teksten på taket er framleis «Sowdeep». Eit bilete med rett tekst kan bytast inn utan nye mål.
- **Testar:** foto og teikning med tre sett mål, utan JS-feil.
- **Tilbakerulling:** til v1.6.169 (greina `snowdeep-1.6.169`).

### SNOWMAN Snowdeep v1.6.169 – nytt foto av maskina rett ovanfrå på kartet
- **Eigaren:** «Denne er bedre» – nytt bilete rett ovanfrå, 2172 × 724, på svart bakgrunn.
- **Frikopla:** bakgrunnen er fylt frå kanten for piksler med maks 10 i alle fargane, så svarte delar inne i maskina
  blir verande. Kanten er mjuk (min-filter 3 og uskarpheit 0,8).
- **Nye mål:**
  - skjer x 111–288, y 3–720
  - maskin med beltar x 430–1710, y 7–704
  - fres med flapsar x 1763–2090, y 4–720
  Utsnittet x 100–2100 er rotert så fronten er opp. Biletet er 360 × 994, 120 kB WebP. Dei tre banda blir framleis
  skalerte til breiddene i Innst. › Maskin.
- **Merk:** teksten på taket i biletet er «Snowman Sowdeep» – det skal vere «Snowdeep». Eigaren er varsla.
- **Testar:** foto og teikning med tre sett mål, utan JS-feil.
- **Tilbakerulling:** til v1.6.168 (greina `snowdeep-1.6.168`).

### SNOWMAN Snowdeep v1.6.168 – fotoet ovanfrå med taket rett ovanfrå og Snowman-logoen midt på
- **Eigaren:** «Fotoet er ikkje heilt rett ovanfrå» og «Det er mine bilder så du kan gjere det». Han ønskte også
  «Snowman med logo på taket».
- Biletet til eigaren er redigert. Førarhuset var fotografert litt frå sida og framanfrå: frontruta og eitt sidevindauge
  var synlege, og taket var forskuva.
  - Førarhuset (x 526–986, y 98–558 i originalen) er erstatta med eit raudt tak sett rett ovanfrå. Fargen er henta frå
    taket i fotoet (RGB 245/41/50), med skugge mot kantane.
  - Snowman-logoen med fjell, «Snødjupne» og «PB600» er kopiert frå fotoet, berre dei kvite pikslane, og flytt midt
    på taket.
  - Lufteliste, arbeidslys, varsellamper og speglar er teikna på nytt, symmetrisk. Frontruta er ei smal stripe framme.
  - Beltar, skjer, motorpanser, plattform og fres er uendra frå fotoet.
- `vendor/trakkemaskin-ovanfra.webp` er bytt (135 kB). Måla i fotoet er dei same, så skaleringa frå v1.6.167 gjeld
  framleis. `?v=2` på adressa gjer at nettlesaren hentar det nye biletet.
- **Testar:** foto og teikning med tre sett mål, utan JS-feil.
- **Tilbakerulling:** til v1.6.167 (greina `snowdeep-1.6.167`).

### SNOWMAN Snowdeep v1.6.167 – fotoet av maskina på kartet følgjer måla
- **Eigaren:** «Gjer også foto som teikning at det justerer seg etter mål.»
- Fotoet ovanfrå er delt i tre band på langs. Kvart band blir skalert på tvers til breidda frå Innst. › Maskin:
  - skjeret (x 160–370 i originalen) → frontskjeret (`blade`/`bladeN`)
  - maskina med armar og beltar (x 370–1650) → maskinbreidda (`machine`)
  - fresen med kamplate og flapsar (x 1650–2010) → fresbreidda (`tiller`/`tillerN`)
- Arbeidsstillinga (full breidde eller innkøyrd) gjeld no også for fotoet, slik ho alltid har gjort for teikninga.
- **Ope:** eigaren ønskjer eit foto som er meir rett ovanfrå, med Snowman-logoen på taket. Det må vere eit nytt bilete
  frå eigaren. Måla i fotoet blir då målte på nytt.
- **Testar:** foto og teikning side om side med 5,5/5,0/5,5 m, 4,2/4,2/6,4 m og 6,5/4,6/4,0 m. Skjer, maskin og fres
  i fotoet stemmer med mållinjene, utan JS-feil.
- **Tilbakerulling:** til v1.6.166 (greina `snowdeep-1.6.166`).

### SNOWMAN Snowdeep v1.6.166 – foto av maskina ovanfrå på kartet
- **Eigaren:** «kan denne brukast på kartet?» – eit foto av PB600 ovanfrå med frikopla bakgrunn.
- Fotoet ligg i `vendor/trakkemaskin-ovanfra.webp`: utsnitt rotert så fronten er opp, 360 × 919 pikslar (154 kB, WebP
  med gjennomsikt).
- `groomerSVG(…, {photo: true})` teiknar fotoet i staden for den teikna maskina.
  - Breidda: beltekantane i fotoet = maskinbreidda (`cfg.machine`).
  - Lengda: fremste kant av skjeret = `MFIG.bladeFront`, bakkant av fresen = `MFIG.flapBack`.
  - Fotoet er derfor om lag 20 % kortare enn originalen, så det passar med den typiske lengda for ei PB600.
  - Antenne, mållinjer og plassering på kartet er som før.
- **Nytt val** i Innst. › Maskin: «MASKIN PÅ KARTET: FOTO / TEIKNING» (`cfg.machinePhoto`, standard foto). Breidda på
  skjer og fres i fotoet følgjer ikkje innstillingane. Det gjer mållinjene, og teikninga om ein vel henne.
- Figurane i Innst. › Maskin og Antenne er framleis teikning, med mål.
- **Testar:** førarskjermen med simulert GPS. Kartet viser fotoet med antenne og mål, og valet byter til teikning og
  tilbake utan JS-feil. `/vendor/trakkemaskin-ovanfra.webp` svarar 200 `image/webp`.
- **Tilbakerulling:** til v1.6.165 (greina `snowdeep-1.6.165`).

### SNOWMAN Snowdeep v1.6.165 – foto av maskina i profilet langs køyreretninga
- **Eigaren:** «Bruk dette bildet» – eit foto av PB600 med SNOWMAN-dekor, frå sida og med frikopla bakgrunn.
- Fotoet ligg i `vendor/trakkemaskin-side.png`: spegla så fronten peikar mot høgre, som i profilet, og 820 × 273 pikslar
  (305 kB). Det blir servert på `/vendor/trakkemaskin-side.png`.
- **Mål i fotoet:** beltet er 1154 px ≈ 4,6 m (251 px/m). Bakken er i rad 706, og skjeret er 4,33 m framfor midten av
  beltet.
- **Teikning:**
  - Maskina blir teikna i rett målestokk, utan å strekkje fotoet.
  - Fremste kant av skjeret står der `bladeX` seier. Midten av beltet er avgrensa til mellom −2,5 og +0,5 m frå antenna.
  - Maskina følgjer hellinga, som før.
  - Den teikna maskina frå v1.6.164 blir brukt til fotoet er lasta.
- **Merk:** sidan fotoet er spegla, står teksten på maskina baklengs. Han er for liten til å lesast i profilet.
- **Testar:** førarskjermen med oppdikta profil i motbakke og på flatt. Fotoet står på snøflata, utan JS-feil.
  `/vendor/trakkemaskin-side.png` svarar 200.
- **Tilbakerulling:** til v1.6.164 (greina `snowdeep-1.6.164`).

### SNOWMAN Snowdeep v1.6.164 – tydeleg tråkkemaskin i profilet langs køyreretninga
- **Eigaren:** «På profil langs køyreretninga er maskina ein dårleg kopi. Gjer ho endå tydelegare som trakkemaskin.»
- Den raude boksen er bytt ut med eit sidebilete av ei tråkkemaskin (`groomerSide`):
  - mørke beltar med fem hjul og knastar
  - raudt karosseri med kvit kant
  - førarhus med vindauge og varsellampe
  - skjer framme med skyvearmar og sylinder, på same stad som før (`bladeX`)
  - fres med kamplate bak
- Maskina følgjer hellinga i profilet: fronten opp i motbakke og ned i nedoverbakke, høgst ±34°.
- Lengda er i rett målestokk med profilet. Høgda er minst om lag 24 pikslar, så maskina syner også når profilet viser
  eit langt stykke.
- Profilet på tvers er uendra.
- **Testar:**
  - Testside med flatt, motbakke og nedoverbakke ved 9–20 px/m.
  - Førarskjermen med eit oppdikta profil i motbakke: maskina står rett på snøflata, utan JS-feil.
- **Tilbakerulling:** til v1.6.163 (greina `snowdeep-1.6.163`).

### SNOWMAN Snowdeep v1.6.163 – mjuke linjer også i rapporten på skjermen og på mobilen
- **Eigaren:** «ja» til å gjere det same som i PDF-en (v1.6.162) i rapporten på førarskjermen og på leiarsida (mobil).
- `drivstoff.report(maps=True)`: områda (`area.parts`) blir rekna med fine ruter (`refine_part`, høgst 120 000 ruter
  per område). Arealet per område blir rett. Det grove heilskapskartet (`area.age`) er som før. PDF-en reknar
  framleis finare, med høgst 400 000 ruter.
- **Førarskjermen** (`drawRepMap`) og **leiarsida** (`gridOverlay`) teiknar med `softGrid`. Det er same metode som i
  PDF-en: eit gaussisk felt rundt rutene med terskel og mjuke kantar.
- **Leiarsida:**
  - Ho viser no områda med fine ruter når dei finst, i staden for det grove heilskapskartet.
  - Biletet blir laga i opptil 8× oppløysing, høgst om lag 2 M pikslar.
  - `image-rendering` er sett til `auto` (før `pixelated`).
- **Testar:**
  - SNOWMAN med oppdikta køyring:
    - `/api/report?maps=1` gir område med 2,1 m og 0,5 m ruter (før 3,4 m).
    - Karta i rapporten på førarskjermen er mjuke, utan JS-feil.
    - Leiarsida: `gridOverlay` gir 1064 × 1556 pikslar med mjuke kantar, utan JS-feil.
  - `testrapportkart`: OK. `testkontorkopling`: ALT OK.
- **Tilbakerulling:** til v1.6.162 (greina `snowdeep-1.6.162`).

### SNOWMAN Snowdeep v1.6.162 – mjuke linjer og område i kart i PDF-rapporten
- **Eigaren:** «Linjene som viser trakka område er veldig hakkete – eg ønskjer meir smoothe linjer og område, ikkje
  firkanta boksar.»
- **Årsak:** utan trasear blir kartet over heile døgnet rekna i eitt rutenett for alt som er køyrt, med høgst 250 000
  ruter. Etter køyreturen på fleire km vart rutene 3–5 m. Fresbreidda på 6,6 m vart då berre 1–2 ruter, og linja vart
  trappeforma. Arealet per område vart dessutan for lite, fordi disken i fresbreidda fekk berre midtruta. I testen var
  det grove arealet 0,6× det rette.
- **Retting:**
  1. `drivstoff.refine_part`: kvart område i PDF-en blir rekna på nytt med fine ruter, 0,5 m eller meir og høgst
     400 000 ruter. Det blir gjort med `trasear.coverage(frame=…)` og `depth_grid` i utsnittet til området. Det grove
     området avgrensar kva som høyrer til delen. Arealet per område blir då rett (testen: 1,04× lengd × fresbreidd).
     Rapporten på skjermen og på mobilen er uendra, med same data og storleik.
  2. `pdfrapport._map`:
     - Karta blir teikna i om lag 1 300 pikslar breidd.
     - Trakka område får mjuke kantar: eit gaussisk felt rundt kvar rute med terskel, så trapper blir runda av.
     - Høgdekurvene får jamn breidd (om lag 0,9 og 1,7 pt) med kantutjamning, frå bilineært forstørra og lett utjamna
       høgder.
     - Gjeld både trasékart og områdekart.
- PDF-en blir noko større, men framleis liten: eksempelrapporten med trasear er om lag 300 kB.
- **Tilbakerulling:** «Gå tilbake til førre versjon» går no til v1.6.161 (greina `snowdeep-1.6.161`).
- **Testar:**
  - Ny `test/testrapportkart.py` med oppdikta køyretur, langt område, S-sving og kort strekning: fine ruter, rett areal,
    kantutjamning. RAPPORTKART: OK.
  - `lag-eksempel.py` utan feil: trasékart med hindringar på rett stad.
  - `testkontorkopling`: ALT OK.

### SNOWMAN Snowdeep v1.6.161 – «utanfor terrengmodellen» er ikkje lenger vist som ein feil
- **Bakgrunn:** etter køyreturen 30.11 trudde eigaren at FIX vart borte utanfor terrengmodellen. Feltloggen viste RTK FIX
  kvart sekund (19:49:56–20:16:40, 775 s utanfor modellen). Snødjupneruta viste «UTANFOR TERRENGMODELL» i same gule
  tekst som GPS-feil, og det såg ut som FIX var borte.
- **Avgjerd (eigaren):** «Grå tekst i ruta». Snødjupneruta viser «--» med grå tekst når det ikkje er ein feil:
  - «Ingen terrengmodell her» (før «UTANFOR TERRENGMODELL»)
  - «Ventar på RTK FIX» (før «IKKJE MÅLT – KREV RTK FIX»)
  - «Ventar på GNSS-høgd» (før «INGA GNSS-HØGD»)
  - «Ventar på GNSS» (før «GNSS HAR STOPPA»)
  GPS-feil blir viste i GPS-ruta som før, i raudt eller gult. Gul tekst i snødjupneruta er no berre feil i oppsettet av
  snødjupna, til dømes kalibrering, høgdesystem, terrengmotor og geoide.
- HUD-en (port 8766) får dei same tekstane (`DEPTH_VIS`). Feltloggen brukar framleis dei gamle tekstane (`DEPTH_TXT`),
  så eldre loggar kan samanliknast.
- **Køyretest «I UM981» 30.11 kl. 20.03–20.13 mot FJELL, opptil 61 km/t:**
  - UM981 hadde FIX i 586 av 586 s.
  - RTKLIB hadde FIX i 436 av 553 epokar.
  - Kontrollen der begge hadde FIX: median 0,7 cm grunnriss og 0,9 cm høgd, maks 2,6/4,1 cm, ingen over grensa.
  - UM981 hadde FIX 10 s etter at korreksjonane kom.
- **Tilbakerulling:** «Gå tilbake til førre versjon» går no til **v1.6.160** (greina `snowdeep-1.6.160`). Greinene
  1.6.159 og 1.6.156 finst framleis.
- **Testar:**
  - Førarskjermen i Chrome med simulert GNSS utanfor modellen: grå «Ingen terrengmodell her», ingen JS-feil.
  - Kalibreringsfeil framleis gul.
  - `rtksjekk.py` OK. `testkontorkopling` ALT OK.

## 2026-11-29

### Avgjerd: RTK-motoren i SNOWMAN blir verande RTKLIB 2.4.3. UM981 er hovudmotoren
- **Bakgrunn:** eigaren spurde om nyare og opne RTK-motorar og bad om «det beste valet for SNOWMAN».
- **Prøvd på dei to opptaka frå 29.11:**
  - **Slik SNOWMAN reknar** (korreksjonar og rådata som straum gjennom rtkmotor.py). Talet er FIX-skifte, med valde
    system og med alle fire:
    - RTKLIB 2.4.3: 40 og 49 på opptak 1, 59 og 68 på opptak 2.
    - RTKLIB-EX 2.5.0 (pyrtklib5 0.2.8): 32 og 42 på opptak 1, 35 og 47 på opptak 2.
  - **Etterprosessering** (rnx2rtkp med same oppsett som motoren): RTKLIB-EX 2.5.1 gav 85–91 % og 74–77 % FIX.
    RTKLIB 2.4.3 gav 64–100 % og 0 %. Dette er ikkje same vegen som i maskina, så det avgjer ikkje.
  - **Andre opne motorar:** GICI-LIB er forsking, laga for Linux og truleg GPL. Ginan er for PPP, ikkje RTK mot lokal
    base. rtklib-py reknar berre i ettertid. Laika og gnss_lib_py har ikkje RTK. Ingen av dei passar betre enn RTKLIB.
- **Avgjerd:**
  - UM981 («I UM981», v1.6.160) er tenkt som hovudmotor for maskiner med Unicore-kort, når han er prøvd ute.
  - RTKLIB 2.4.3 blir verande i SNOWMAN som kontroll og reserve, og for andre mottakarar.
  - RTKLIB-EX blir ikkje teke inn no. Han kan prøvast på nytt med fleire opptak, også i fart.
- **Ingen kodeendring.**

### SNOWMAN Snowdeep v1.6.160 – nytt val: «I UM981» – Unicore-kortet reknar RTK, RTKLIB kontrollerer
- **Avgjerd (eigaren):** «Ok då prøver vi å la UM981 rekne sjølv. Men gjer slik at vi kan rulle tilbake til tidlegare
  versjon.» Avgjerda gjeld berre det nye valet. Avgjerda frå v1.6.94 («SNOWMAN skal aldri sende noko til GPS-antenna»)
  gjeld framleis for «I SNOWMAN» og «Mottakaren hentar sjølv».
- **Bakgrunn:** RTKLIB 2.4.3 er ustabil med BeiDou-3 og refleksar nær huset (v1.6.158/159). RTKLIB demo5 var ikkje
  betre. Motoren i UM981 kan ikkje leggjast inn i SNOWMAN: han er lukka fastvare på ein eigen prosessor og brukar
  signalsporinga og IMU-en inne i kortet. Han kan berre brukast ved at kortet sjølv får korreksjonane.
- **Nytt val** i Innst. › GNSS › «Kvar blir RTK rekna?»: **I UM981 (Unicore)**. `rtk_mode` er `unicore`.
  - SNOWMAN sender korreksjonane frå NTRIP til kortet. Porten blir pakka inn i `SendePort`, som berre slepp gjennom
    **heile RTCM 3-rammer med rett CRC** (`rtcm.only_frames`). Tekst, kommandoar og halve eller øydelagde rammer blir
    stoppa og talde. Skrivinga har ei tidsgrense på 0,5 s, så ein port som heng, stoppar ikkje NTRIP.
  - Posisjonen (GGA) frå UM981 er hovudkjelda.
  - RTKLIB i SNOWMAN reknar samstundes på rådataa frå kortet og samanliknar kvar epoke der begge har FIX. Grensa er
    5 cm i grunnriss og 8 cm i høgd. Over grensa 10 epokar på rad blir det varsla i feilsøkaren, statusen og
    feltloggen.
  - **Reserve:** har UM981 ikkje FIX, men RTKLIB har det, blir posisjonen frå RTKLIB brukt. Statusen viser «reserve».
  - Feilsøkaren har tre nye steg: «Korreksjonar til UM981», «UM981 brukar korreksjonane» og «Kontroll med RTKLIB i
    SNOWMAN». RTK FIX viser kven som reknar.
  - Når valet blir endra, blir porten opna på nytt. «I SNOWMAN» gir berre lesing att med ein gong.
- **Tilbakerulling:**
  - Valet «I SNOWMAN» gir same RTK som v1.6.159.
  - «Gå tilbake til førre versjon» (menyval 7 / Innst. › System) går no til **v1.6.159** (greina `snowdeep-1.6.159`).
    Der blir `unicore` lese som «I SNOWMAN». Greina `snowdeep-1.6.156` finst framleis.
- **Kortet:** ingen nye kommandoar. UM981 står i `MODE ROVER` og sender GGA, RTCM-rådata og banar som før (sjå
  docs/GNSS-OPPSETT). Unicore-korta tek imot RTCM på porten utan eige oppsett. SNOWMAN sender aldri kommandoar.
- **Testar:**
  - Ny `test/rtk/e2e_unicore.py`: falsk UM981 og falsk caster med tekst innimellom. Alle fem stega gav OK:
    - reserve
    - FIX frå UM981, der kontrollen var einig med median 0,4/0,8 cm
    - varsel ved 20 cm hopp
    - kortet fekk berre heile RTCM-rammer og ingen tekst
    - tilbake til «I SNOWMAN» gav 0 byte til kortet
  - `rtksjekk.py` sjølvtest med nye scenario: OK.
  - replay.py 108/115. testubx, testrekkjefolgje og testraim: ALT OK.
  - e2e_ubx: OK. testkontorkopling: ALT OK.
  - Simulert GNSS i begge vala: ingen feil.

### SNOWMAN Snowdeep v1.6.159 – FLOAT-vakt: RTK-motoren startar på nytt når han har sett seg fast
- **Bakgrunn (felttest 29.11, v1.6.158):** UM981 i ro 40 m frå eigen base, med 20 brukbare satellittar (GPS +
  Galileo). Live gav det 9 FIX og 282 FLOAT. Same data spela av frå kald start gav 59 av 64 FIX etter om lag 20 s.
  Motoren hadde altså sett seg fast i ein dårleg tilstand frå oppstarten, då banane for fleire satellittar mangla.
  Eigaren godkjende rettinga etter analysen.
- **Nytt:** står RTKLIB i FLOAT samanhengande i 60 s (GNSS-tid) med minst 10 satellittar og basedata, blir filteret
  starta på nytt med det same oppsettet. Baseposisjonen og valde satellittsystem blir med vidare. Kontrollen av FIX
  (ratio 3 og 3 FIX på rad) er uendra, så vakta gir ikkje fleire falske FIX.
- **Feilsøkaren:** «RTK-motoren i SNOWMAN» viser kor mange omstartar det har vore («· 1 omstart etter 60 s FLOAT»).
- **Avgjerd:** RTKLIB demo5 (pyrtklib5) vart prøvd på dei to opptaka frå 29.11. Han var ikkje betre (32–47 mot
  40–68 FIX), så motoren blir verande RTKLIB 2.4.3.
- **Testar:**
  - Dei to opptaka frå 29.11: same FIX som før (40/58 og 59/64), og vakta slår ikkje inn når det går bra.
  - Omstart tvinga midt i opptaket: FIX att etter 1–15 epokar, med navsys og baseposisjon behaldne.
  - replay.py 108/115. testubx, testrekkjefolgje og testraim: ALT OK.
  - e2e_kjelder: 108 FIX, ingen omstart. Simulert GNSS: RTK FIX.

### SNOWMAN Snowdeep v1.6.158 – RTK-motoren vel satellittsystem: GPS + Galileo, ikkje BeiDou
- **Bakgrunn (felttest 29.11):** UM981 i bil mot eigen base (UM980, stasjon 980), 935 m, bilen heilt i ro. FIX kom og
  gjekk sjølv om basen, nettet og sikta var i orden. Eigaren bad om ein analyse av kvifor, før det vart gjort endringar.
- **Analyse (same opptak, 94 epokar):**
  - Med alle fire system i dagens motor (RTKLIB 2.4.3 i pyrtklib) fall ratio kvart 10. s, og FIX/FLOAT skifta.
  - Det skjedde berre når BeiDou var med. Med GPS + Galileo var det ingen fall, og ratio steig jamt til om lag 600.
  - Standard RTKLIB 2.4.3 (rnx2rtkp, RINEX frå same opptak): alle system 49 FIX, GPS + Galileo **92 FIX**.
  - RTKLIB demo5: alle system 86 FIX, GPS + Galileo 80 FIX.
  - **Årsak:** RTKLIB 2.4.3 er eldre enn BeiDou-3-signala (B1C, B2a, B2b) som UM980/UM981 sender. GLONASS mellom to
    mottakarar gav også svakare løysing.
- **Endra:** RTK-motoren vel satellittsystem ut frå kva **både** basen og mottakaren sender (sett siste 30 s):
  - Galileo hos begge: GPS + Galileo.
  - Elles: GPS + GLONASS, som før. Det gjeld TH og andre basar med berre GPS + GLONASS.
  - BeiDou blir aldri brukt i RTK. Systema blir framleis tekne imot og vist, berre ikkje rekna med.
- **Feilsøkaren:**
  - «RTK-motoren i SNOWMAN» viser kva system som blir brukte, og kvifor BeiDou og GLONASS står utanfor.
  - «Felles satellittar» tel berre systema i bruk, og viser resten som «ikkje i RTK».
- **Avgjerd:** færre, rett modellerte satellittar er betre enn fleire som motoren ikkje handterer. BeiDou kan kome
  tilbake med ein nyare RTK-motor (t.d. demo5), men berre etter test på opptak.
- **Avgjerd:** SNOWMAN Base er uendra. Basen sender framleis alle fire systema.
- **Testar:**
  - Opptaket frå 29.11: ratio stig jamt til 610 utan fall.
  - Same opptak med basen avgrensa til GPS + GLONASS (som TH): motoren vel GPS + GLONASS, 44 FIX.
  - replay.py: 108/115 FIX som før. testubx, testrekkjefolgje og testraim: ALT OK.
  - e2e_kjelder (heile SNOWMAN, falsk caster og mottakar): «reknar med GPS», 106 FIX.
  - Simulert GNSS (simuler-leica): RTK FIX.

### SNOWMAN Snowdeep v1.6.157 – snødjupne ved skjeret, nøyaktigheit i cm, profil frå sida og tilbake til førre versjon
- **Bakgrunn (eigaren):** samanlikning med Leica iCON alpine (MCP80) og Snowright. «Gjer 1 til 7 og resten i vegen
  vidare. For å få skjeret må eg vel sette på fleire gps? Analyser før du gjer endringar. Og gjer det slik at eg kan gå
  tilbake på den versjonen som eg har no som eg veit virker.»
- **Analyse før endring:** punkt 3 (fast fargeskala raud → blå med eigne grenser) fanst alt. Punkt 4 (helling FRAM/SIDE)
  og 7 (knapperad langs kanten, ca. 17 mm høg) fanst delvis. Punkt 1, 2, 5 og 6 var nye.
- **Nytt – snødjupne ved skjeret (V og H) øvst på skjermen**, med fargane til snødjupna. Ved under 10 cm blinkar feltet
  og det står «⚠ NÆR BARMARK».
  - Kjem frå tenesta (`skjer.py`): ei linje på tvers av maskina der skjeret er (kvar 0,25 m, ±4 m). Førarskjermen vel sjølv
    breidda (frontskjer full eller innkøyrd).
  - Ny innstilling: Innst. › Maskin › **Skjeret framfor midten av beltet (m)**. Tomt = 3,0 m, merka «STANDARD».
  - Antenneplasseringa (fram/side) blir no brukt til skjeret. Ho var før «berre til informasjon».
- **Avgjerd – éi antenne er nok for dette steget:** IMU-en (krenging, stamp og kurs) og målet fram til skjeret gir kvar
  skjerhjørna er. Snøflata blir rekna i same plan som beltet og samanlikna med terrenget der.
  - SNOWMAN veit ikkje om skjeret er heva eller tilta i forhold til maskina, og dét er grunnen til at Leica har følarar
    på skjeret.
  - Neste steg er ein hellingsfølar eller givar på skjeret (VEGEN-VIDARE kap. 22), ikkje fleire GPS-ar.
  - Ingen kurs (står i ro utan IMU), eller ikkje RTK FIX: «KREV RTK FIX OG KURS».
- **Nytt – nøyaktigheit i cm:** RTK-boksen viser «SAT 19 · ± 1,9 cm» (3D, som «CQ 3D» hos Leica), med side og høgd i
  satellittpanelet.
  - Talet kjem frå kovariansen til RTKLIB med RTK i SNOWMAN, eller frå `$xxGST` når mottakaren reknar sjølv.
  - Utan tal står HDOP som før.
  - RTK FIX med meir enn 5 cm blir gul.
  - RTKLIB er ofte optimistisk ved FIX, så talet er eit kvalitetsmål.
- **Nytt – BAKKE:** bakkehellinga totalt i hellingsfeltet (FRAM, SIDE, BAKKE).
- **Nytt – knappen Profil:** feltet til høgre for maskina viser to profilar frå sida, éin langs køyreretninga
  (−15 til +35 m) og éin på tvers (±12 m).
  - Innhald: terreng (raudt, som Snowright), snøflate frå minnet (kvit), planet maskina står i (stipla, berre ved
    RTK FIX), maskina og skjeret.
  - Høgda er overdriven, og faktoren står i hjørnet.
  - Nytt API: `GET /api/profil`.
- **Nytt – store knappar for hanskar** (Innst. › Maskin):
  - knapperad 100 px
  - knappane deler breidda, så dei ikkje må rullast på vanlege skjermar
  - større ikon og større lukkeknapp i innstillingane
- **Nytt – gå tilbake til førre versjon:**
  - Versjonen eigaren veit verkar, ligg som greina **`snowdeep-1.6.156`** på GitHub.
  - Menyval **7** og Innst. › System › **↶ GÅ TILBAKE TIL FØRRE VERSJON** hentar akkurat den.
  - Mappene `data` og `.venv` blir ikkje rørte, så innstillingar, terreng, kalibrering og historikk blir verande.
  - «Hent siste versjon» går fram att til nyaste.
  - Når ein ny versjon er prøvd i bakken, blir han lagra som ny grein og sett i `TILBAKE_REF` i `start_snowman.py`.
- **Avgjerd:** bygd i v1.6, ikkje i ei ny v1.7-mappe (som i v1.6.98). Kvar versjonsmappe har eigne innstillingar,
  terreng og `.venv`, så ei ny mappe ville ha starta tomt. Tilbakegangen skjer med greina på GitHub.
- **Simulatoren** sender `$GNGST` (ca. 1 cm sidevegs og 1,5 cm i høgd ved FIX).
- **Testar:**
  - Ny `test/testskjer.py` (ALT OK) dekkjer:
    - skjeret i bakke for fire kursar
    - søkk til høgre og venstre ved kurs nord, sør, aust og vest
    - profilen
    - kovarians frå RTKLIB til side, høgd og 3D
  - testimu, testautoport, testsnoklynge og testkontorkopling: ALT OK. Base- og Office-testane: OK.
  - Simulator med testterreng og IMU: skjeret blir rekna med RTK FIX, og ± cm frå GST blir vist.
  - Midten av skjeret var innanfor 1 cm av fasit. Endane var innanfor om lag 4 cm, sidan den simulerte snøflata ikkje
    er plan.
  - Chrome (headless) på 1920 × 1080, 1280 × 800 og 1024 × 768: ingen JS-feil, og toppfeltet får plass.
  - Tilbakegangen er testa mot zip frå greina: v1.6.157 → v1.6.156, og `data/` vart ikkje rørt.

### SNOWMAN Base – skript som sjekkar kva portar som slepp trafikk gjennom
- **Bakgrunn (eigaren):** «Korleis kan eg sjekke kva porter som slipp trafikk igjennom? Lag eit skript» – før Norman
  skal kople seg til FJELL utanfrå.
- **Nytt:** `base/v1.0/installasjon/sjekk-portar.ps1` (PowerShell på Windows-PC-en). Skriptet:
  - testar 2101 (NTRIP), 8780 (oppsettsida), 22 (SSH) og 9090 (Cockpit), både lokalt (Pi-en) og utanfrå (DuckDNS-namnet)
  - seier OK eller FARE etter regelen: berre 2101 skal vere open utanfrå
  - hentar mountpoint-lista på 2101, slik at det ser at det er SNOWMAN Base med FJELL som svarar
  - åtvarar når PC-en står på same nett som basen, sidan testen utanfrå då ikkje er til å stole på (NAT loopback)
- `.gitattributes`: `*.ps1` får CRLF. Skriptet er lagra med UTF-8 BOM, så æøå blir rett i Windows PowerShell 5.1.
- **Testar:** PowerShell 7 parsar skriptet utan feil. Køyrt mot test-tenarar på 2101 og 8780: rett «OK» for 2101, «FARE» for
  8780 og funne FJELL i mountpoint-lista.

### SNOWMAN Base v1.5.0 – last ned rådata som ZIP frå oppsettsida
- **Bakgrunn (eigaren):** «Kan du lage ei oppdatering på BASE som gjer at eg kan trykke på ein knapp som gjer at eg kan
  laste ned zip fil med dette.» Basepunktet skal målast inn med ein statisk baseline mot TH. Det krev rådata frå
  begge kjeldene samtidig, og til no måtte dei hentast med `scp` frå kommandolinja.
- **Nytt:** oppsettsida › System › **Rådata (innmåling og feilsøking)**:
  - Vel mountpoint, tidsrom (siste time, 3 t, 6 t, døgn, 3 døgn eller alt) og kjelder, og trykk **Last ned ZIP**.
  - Tabellen viser kva som finst per kjelde: frå, til, filer og MB.
- **Nytt:** ZIP-fila inneheld:
  - timefilene (`radata/<dato>/<kjelde>_<dato>_<time>.raw`, UTC)
  - `LES-MEG.txt` med ein RTKLIB-kommando
  - `info.json` med versjon, tidsrom og innmålt punkt, og for kvar kjelde type, aktiv, satellittsystem, sist kjende
    baseposisjon og stasjons-ID. Inga innlogging eller passord er med.
- **Nytt API:**
  - `GET /api/v1/radata` (oversikt)
  - `POST /api/v1/radata/billett` (utval → billett)
  - `GET /api/v1/radata.zip?billett=…`
  - Endringa er berre eit tillegg, så API-versjonen og `SNOWMAN_MIN` er uendra.
- **Avgjerd:** nedlastinga går med ein **eingongsbillett** (2 min) som ein innlogga administrator lagar. Grunnen er at
  ei vanleg nedlasting i nettlesaren ikkje kan sende innlogginga, og nettlesaren skal kunne lagre store filer
  direkte, også på mobil. Innlogging i adressa (`?okt=`) vart vald bort, sidan ho då blir verande i historikken.
- **Avgjerd:** ZIP-fila blir laga i `data/tmp/` og sletta med ein gong etter sending, eller etter 1 t om sendinga
  vart broten. Utval over 2000 MB blir avviste, så Pi-en ikkje skal sende månader med data over mobilnett.
- **Testar:** Base-testane (45) OK, med ny test for tidsrom, kjeldeval, eingongsbillett og at passord ikkje er med.
  Nedlasting i nettlesar er testa med Chrome (headless): ZIP-fila vart lasta ned, utan JS-feil.

## 2026-11-28

### SNOWMAN Base v1.4.2 – passord på minst 5 teikn
- **Bakgrunn (eigaren):** «Når eg skal legge inn nye brukarar så treng eg ikkje meir enn 5 teikn langt passord.»
- **Endra:** minstelengda på passord er 5 teikn (før 8) for alle brukarar: på oppsettsida, i første oppsett og på
  kommandolinja.
- **Avgjerd:** 5 teikn er nok fordi sperra står fast. Etter 10 feil frå same adresse blir ho sperra i 10 min, så ein som
  prøver å gjette, får berre om lag 60 forsøk i timen. Port 8780 (oppsettsida) er aldri open mot internett. Lengre
  passord for administrator er framleis lurt.
- **Testar:** Base-testane OK (4 teikn blir avvist, 5 teikn blir godteke).

### SNOWMAN Base v1.4.1 – DDNS-adresse med mellomrom, og token blir aldri vist
- **Bakgrunn (oppsett av DuckDNS på Pi-en):** token vart limt inn med eit mellomrom framfor seg. Oppdateringa feila
  med «URL can't contain control characters», og feilmeldinga på sida viste heile tokenen.
- **Retta:** alle mellomrom blir fjerna frå oppdateringsadressa, både når ho blir lagra og når ho blir brukt. Adresser
  som alt er lagra med mellomrom, verkar difor etter oppdateringa utan at noko må skrivast inn på nytt.
- **Retta:** token (og password/key) i DDNS-adressa blir skjult som `***` i feilmeldingar, i hendingane og på sida.
  Tokenen er hemmeleg: med han kan kven som helst flytte namnet.
- **Testar:** Base-testane OK, med ny test for mellomrom og skjult token.

### SNOWMAN Snowdeep v1.6.156 – betre melding og ingen sjølvsperre ved feil NTRIP-passord
- **Bakgrunn (test mot SNOWMAN Base):** med feil brukarnamn/passord prøvde SNOWMAN på nytt kvart 10. sekund. Etter
  10 feil sperra Base adressa i 10 min og lukka sambandet utan svar – og SNOWMAN viste berre «Casteren svarte ikkje
  på førespurnaden», som såg ut som at casteren var nede. Eigaren bad om eit betre hint.
- **Retta:** tomt svar frå casteren (ved tilkopling og HENT MOUNTPOINTS) seier no at casteren kan ha sperra maskina
  etter fleire feil innloggingar (SNOWMAN Base: 10 min), og kva ein gjer: rett brukarnamn/passord, lagre, vent –
  eller start casteren på nytt.
- **Endra:** etter feil passord (401) ventar SNOWMAN 90 s før neste forsøk (før 10 s). Då blir det høgst 7 forsøk på
  10 min, så SNOWMAN sperrar seg ikkje ute sjølv. Ventinga sluttar med ein gong NTRIP-innstillingane blir endra, så
  LAGRE / KOPLE TIL med rett passord koplar til med det same.
- **Avgjerd:** Base skal framleis lukke utan svar når ei adresse er sperra (gir ingenting til den som gjettar passord).
  Forklaringa høyrer heime i klienten.
- **Testar:** Base-testane (44) OK, testkontorkopling ALT OK. Ende-til-ende med simulert GNSS mot lokal Base: feil
  passord gav 2 avviste forsøk på 150 s og inga sperre; rett passord lagra → tilkopla etter 1,5 s. Med 11 feil frå
  same adresse (som før) blir maskina sperra, og meldinga viser hintet.

## 2026-11-24

### SNOWMAN Snowdeep v1.6.155 – dempa bakgrunnskart med høgdekurver og hindringar i rapporten
- **Bakgrunn (eigaren):** «I rapporten kan du også ha bakgrunnskart dempa slik ein klarer å sjå høgdekurvar og
  eventuelle hindringar.»
- **Nytt:** karta i PDF-rapporten (per trasé, og «heile området som er køyrt») har ein dempa bakgrunn frå
  terrengmodellen i maskina: lys relieffskugge og brune høgdekurver (intervall etter terrenget, t.d. kvar 5 m, tjukk
  kvar 25 m). Kartet viser òg ca. 35 m rundt traseen, så ein ser terrenget omkring. Kurvene synest svakt gjennom
  snødjupnefargane, og ikkje trakka del av traseen er gjennomsiktig grå.
- **Nytt:** hindringane i kartet er raude prikkar med symbol (H, SK, M …) og namn. Forklaringa under tittelen seier
  kurveintervallet.
- **Avgjerd:** bakgrunnen blir laga frå terrengmodellen i maskina, ikkje frå nettkart. Rapporten fungerer då offline
  (CLAUDE.md), og kurvene er dei same høgdene som snødjupna blir rekna mot. Utan terrengmodell blir berre hindringane
  teikna.
- **Endra:** `TerrainLibrary.heights_local()` (høgder på eit vilkårleg lokalt rutenett) – 3D-utsnittet brukar same kode.
  Eksempelrapportane i `docs/eksempel-rapportar` er laga på nytt (oppdikta terreng og hindringar).
- **Testar:** alle testane i pc/v1.6 ALT OK. Rapport med ekte terrengbibliotek (testterreng) og med simulert GNSS
  (`/api/report/pdf` med hindring) gir gyldig PDF.

### SNOWMAN Office 1.5.2 og SNOWMAN Snowdeep v1.6.154 – varsel om ny pakke, angre og slette
- **Bakgrunn (eigaren):** «I maskin bør det komme eit varsel om at ny pakke er klar. Den pakken bør ein også kunne angre
  på at ein godtar. Og ein bør kunne slette den frå maskin. Og om ein slettar den frå kontor, bør det også spørrast om
  den skal slettast også i maskin.» Val: 1a, 2a, 3a.
- **Avgjerd 11** (VEGEN-VIDARE kap. 16): heile pakka blir teken i bruk berre når føraren godtek og prepareringa er
  stoppa; SLETT går tilbake til det maskina hadde før kontoret; sletting frå kontoret blir gjort i maskina når
  prepareringa er stoppa, med melding til føraren.
- **Endra (Snowdeep):** ny pakke blir lasta ned og kontrollert av seg sjølv (hjarteslag kvart 30. s når sanntid er av),
  men **ikkje** teken i bruk. Føraren får eit varsel øvst: **📦 Ny anleggspakke vN · innhald · merknad – TA I BRUK /
  SEINARE**. TA I BRUK tek trasear, hindringar, kontrollpunkt og terreng i bruk samla. Før: trasear og hindringar vart
  bytte med éin gong ved henting, og berre terrenget venta på føraren.
- **Nytt (Snowdeep, Innst. › Trasear):** **↶ ANGRE – GÅ TILBAKE TIL vN** (eller «før kontoret») og **🗑 SLETT PAKKA FRÅ
  KONTORET**. Begge tek òg terrenget med (lokale lag blir slått på att). Angra eller sletta pakke blir ikkje tilboden att
  før kontoret legg ut ein ny versjon. Lokale hindringar og kontrollmålingar blir verande. Alt blir nekta medan
  prepareringa går.
- **Nytt (Office › Pakkar):** **SLETT** på kvar versjon. Den aktive gir valet **SLETT OGSÅ I MASKINENE** (maskinene gjer
  det når prepareringa er stoppa, og føraren får melding) eller **SLETT BERRE PÅ KONTORET**. Maskinoversikta viser
  om ei pakke ventar på føraren, eller er angra eller sletta i maskina.
- **Nytt (API):** `POST /api/v1/anleggspakke/slett {versjon, i_maskinene}`; svaret på hjarteslaget har `pakke_info` og
  `slett`. Snowdeep: `POST /api/kontor/ta-i-bruk` (`/api/kontor/terreng` er att som alias), `/api/kontor/angre`,
  `/api/kontor/slett`.
- **Retta (Office):** eit versjonsnummer blir aldri brukt to gonger (før kunne v6 kome att etter at v6 var sletta).
- **Retta (Office-oversikt):** terrengversjonen til maskina blir vist (låg i `ekstra`).
- **Testar:** testkontorkopling ALT OK (nye: varsel før bruk, angre, slett, slett frå kontoret, terreng tilbake),
  Office 21 OK (ny: sletting), testautoport/-overgang/-pxy/-tre/-snøklynge ALT OK. Ende-til-ende med Office og
  Snowdeep: varselet kom, TA I BRUK og ANGRE i nettlesaren, sletting frå kontoret gjennomført av maskina med melding.
  Prøvd med simulert GNSS (RTK FIX); handlingane blir nekta medan prepareringa går.

## 2026-11-23

### SNOWMAN Snowdeep v1.6.153 – trykk på ei hindring: kva ho er og kven som la ho inn
- **Bakgrunn (eigaren):** «Når ein trykker på hindring så får ein opp kva dette er og kven som har lagt den inn.»
- **Nytt:** trykk på symbolet til ei hindring i kartet (maskina og Office) → boks med namn, type, radius, merknad,
  **Lagd inn av** (maskinnamnet, «Office», eller «PB600_1, godkjend på kontoret») og dato, og om ho er eiga, lokal og
  ventar på kontoret, eller kjem frå kontoret. Maskinfiguren blir gjennomsiktig medan boksen er open.
- **Nytt:** hindringar får feltet `laga_av` når dei blir lagde inn, og det følgjer med i anleggspakka. Eldre hindringar
  viser «denne maskina» eller «kontoret».
- **Testar:** testkontorkopling ALT OK. Prøvd med simulert GNSS.

### SNOWMAN Office 1.5.1 og SNOWMAN Snowdeep v1.6.152 – godkjend hindring kjem i kartet, og tilkopla maskiner synest
- **Bakgrunn (eigaren):** «Ser verken maskin eller godkjent hindring i kartet.» Maskina var tilkopla utan GNSS (ingen
  posisjon), forslaget var ein merknad utan posisjon, og «Godkjenn» endra berre status.
- **Nytt:** **GODKJENN** på ei hindring med posisjon legg ho inn i kartet på kontoret (type, namn og radius frå maskina)
  og seier at ho blir med i neste publisering. Forslag utan posisjon får melding om at dei ikkje kan visast i kartet.
- **Nytt:** maskiner som er tilkopla utan posisjon, står nede til venstre («tilkopla – ingen posisjon (GNSS)») og i
  boksen oppe til høgre.
- **Retta:** forslag frå maskina har namnet frå innstillingane (t.d. PB600_1), ikkje maskin-ID-en (PC-namnet).
  Hindringsforslag tek med type, namn, radius og merknad (ny kolonne i Office).
- **Testar:** Office 20 OK (ny: forslag med hindring), testkontorkopling ALT OK. Ende-til-ende: tilkopla maskin utan
  posisjon vist, hindring godkjend og lagd inn i kartet.

### SNOWMAN Office 1.5.0 og SNOWMAN Snowdeep v1.6.151 – Claude fjerna, ingen språkmodell i SNOWMAN
- **Bakgrunn (eigaren):** «Er det nødvendig å ha Claude? For at Snowman skal vere eit godt program?» → «Fjern Claude og
  knappen heiter fortsatt AI». Sjå VEGEN-VIDARE kap. 16, avgjerd 10.
- **Fjerna (Office):** ai.py, fana AI (Office › AI og på reservesida), forbetringsanalysen med AI, «Spør SNOWMAN Office»,
  SNOWMAN AI for maskinene (`/api/v1/ai/…`) og «ai» i hjarteslaget og statusen. Ein lagra API-nøkkel blir sletta frå
  data/kontor.json ved oppdateringa, og opne forslag frå AI blir lukka.
- **Fjerna (Snowdeep):** «Spør SNOWMAN AI» i AI-panelet, at talespørsmål blir sende vidare, og `/api/ai/spor`.
- **Uendra:** knappen **AI** i maskina – reknereglane for snøkart, preparering, hol, kvalitet og vêr, lokalt og utan
  nett – og talesvara. Forbetringsreglane i Office.
- **Testar:** Office 19 OK (nye: AI-adressene finst ikkje, nøkkelen blir sletta), testkontorkopling ALT OK,
  testautoport ALT OK. AI-panelet i maskina og Office-modus prøvde utan feil.

### SNOWMAN Office 1.4.0 og SNOWMAN Snowdeep v1.6.150 – lokal AI fjerna, AI er berre Claude (valfri)
- **Bakgrunn (eigaren):** «Ta bort lokal AI … Ta også bort andre leverandørar. Viktig å halde Snowman så enkel som
  mogleg. Det kan bli for komplisert å forstå for brukarar.» Mange PC-ar på anlegga er eldre. VEGEN-VIDARE kap. 16,
  avgjerd 9.
- **Fjerna:** lokal AI (Ollama): installasjonssteget, Office › AI › Lokal AI (hent modell, spar ressursar, frigjer
  minnet), felta Modell og Adresse, og alt API-et for dette. Var lokal AI i bruk, blir AI slått av ved oppdateringa,
  med melding i hendingane.
- **Endra:** AI har to val: **Av** (standard) eller **Claude** med API-nøkkel (berre på kontor-PC-en). Modell:
  claude-haiku-5-5 (rask og billeg). Klare meldingar når nøkkelen blir avvist, kontoen er tom eller nettet manglar.
- **Nytt:** **TEST TILKOPLINGA** og **månadstak** (500 kall, `ai.maks_per_manad`), med «brukt denne månaden» i Office › AI.
- **Uendra:** AI-råda i maskina (reknereglar i Snowdeep – snøkart, preparering, hol, kvalitet, vêr) og «Spør SNOWMAN
  AI» i AI-panelet (går no til Claude via Office).
- **Testar:** Office 19 OK (Claude med falsk API: anonymisering, svar til maskina via maskinporten, månadstak, avvist
  nøkkel, gammal «ollama» blir av), testkontorkopling ALT OK.

### SNOWMAN Office 1.3.4 og SNOWMAN Snowdeep v1.6.149 – lokal AI sparer PC-en
- **Bakgrunn (eigaren):** «llama-server brukar for mykje av prosessor og minne så alt går tregt.» (llama-server er
  prosessen Ollama køyrer modellen i.)
- **Nytt (Office):** **Spar ressursar** (på som standard): Ollama brukar halve prosessoren, mindre kontekst (2048), og
  modellen blir teken ut av minnet etter 1 minutt utan bruk (før: 5 minutt). Kan slåast av under Office › AI › Lokal AI.
- **Nytt:** **⏏ FRIGJER MINNET NO** tek modellen ut av minnet med éin gong, **🪶 BYT TIL LETT MODELL** vel gemma3:1b
  (ca. 1 GB), og Lokal AI viser kva modell som ligg i minnet og kor mykje han tek.
- **Testar:** Office 20 OK (opsjonane blir sende til Ollama, og blir borte når spar er av), testkontorkopling ALT OK.

### SNOWMAN Snowdeep v1.6.148 – Office-modus heiter SNOWMAN Office i fana
- **Endra:** i Office-modus står det «SNOWMAN Office (kart v…)» i fana og «Office · kart v…» under logoen, så Office og
  Snowdeep ikkje blir blanda når begge køyrer på same PC (eigaren utviklar på éin PC).

### SNOWMAN Office 1.3.3 og SNOWMAN Snowdeep v1.6.147 – port 8770, og ingen dobbel opning av porten på Windows
- **Feil (funne på skjermbiletet til eigaren):** Snowdeep brukar også **8766** (HUD på mobil), så 8766 frå Office 1.3.2
  kolliderte med det. Og på Windows let SO_REUSEADDR to program opne same port – derfor «køyrde» Snowdeep på 8765 medan
  Office svarte der.
- **Retta (Office):** kart og anlegg brukar **port 8770**. Lagra 8765 eller 8766 blir flytta av seg sjølv.
- **Retta (Snowdeep):** tenesta og HUD-porten opnar ikkje lenger ein port som alt er i bruk på Windows. Er han
  oppteken, står det kvifor og kva som hjelper, og Snowdeep stoppar i staden for å dele porten.

### SNOWMAN Office 1.3.2 og SNOWMAN Snowdeep v1.6.146 – Office og Snowdeep på same PC
- **Feil (eigaren):** «Opna Snowman Snødjupne og det som opna seg var kontor delen.» Kart og anlegg i Office
  (Office-modus) brukte port 8765 – same port som SNOWMAN Snowdeep. Med begge på same PC opna Snowdeep Office.
- **Retta (Office):** kart og anlegg brukar no **port 8766** (http://localhost:8766). Lagra innstilling med 8765 blir
  flytta av seg sjølv. Snarvegen, kontorsida, installasjonen og LES-MEG er oppdaterte. Snowdeep brukar 8765 som før.
- **Retta (Snowdeep):** finn oppstarten SNOWMAN Office på 8765 (gammal Office), seier han kvifor Snowdeep ikkje kan
  starte og kva som hjelper – i staden for å opne Office.
- **Testar:** Office 20 OK (flyttinga av porten prøvd for seg), testkontorkopling ALT OK, oppstarten mot ein falsk
  Office på 8765.

### SNOWMAN Office 1.3.1 og SNOWMAN Snowdeep v1.6.145 – «unknown url type: 'ollama/api/chat'»
- **Feil (eigaren):** «Feil: unknown url type: 'ollama/api/chat'» – feltet Adresse under Office › AI inneheldt
  «ollama», og Office sette det saman til ei ugyldig adresse.
- **Retta:** adressa til Ollama blir no gjort om til ein full URL: tomt, «ollama» eller «localhost» → denne PC-en
  (http://localhost:11434), «192.168.1.20» → http://192.168.1.20:11434. «ollama» i feltet Modell blir standardmodellen
  (gemma3:4b). Felta blir retta når dei blir lagra. Feltet Adresse viser «tomt = denne PC-en».
- **Testar:** Office 20 OK (ny: adresse og modell).

### SNOWMAN Office 1.3.0 og SNOWMAN Snowdeep v1.6.144 – snarveg på skrivebordet og lokal AI (SNOWMAN AI)
- **Bakgrunn (eigaren):** «Lag eit eige oppstartsikon som kan ligge på skrivebordet. Lag også ein lokal AI som Snowman
  systemet kan bruke (Office og Snowdeep).»
- **Nytt (Office):** eige ikon (`kontor/v1.0/ikon/`, laga med lag-ikon.py i same stil som Snowdeep-ikonet: skjerm med
  kart og maskiner) og snarvegen **SNOWMAN Office** på skrivebordet og i startmenyen. `OPNE-SNOWMAN-OFFICE.vbs` startar
  Office om han står (tenesta, elles START-SNOWMAN-OFFICE.bat) og opnar kart og anlegg i eige vindauge (Edge/Chrome).
  INSTALLER-WINDOWS.bat lagar snarvegen, og Office lagar han éin gong sjølv etter oppdatering (merket data/snarveg.txt).
  Ny kommando: `snarveg`.
- **Nytt (Office):** **lokal AI** med Ollama: Office › AI › Lokal AI viser om Ollama køyrer og kva modellar som finst,
  **HENT MODELL** (standard gemma3:4b, med framdrift) og **BRUK LOKAL AI**. INSTALLER-WINDOWS.bat kan installere
  Ollama (valfritt, winget).
- **Nytt:** **SNOWMAN AI for maskinene:** `POST /api/v1/ai/maskin` (rolla maskin, også på maskinporten 8791) svarar
  førarane med AI-en i Office – éitt spørsmål om gongen. Hjarteslaget seier om AI er på.
- **Nytt (Snowdeep):** **✦ SPØR SNOWMAN AI** nedst i AI-panelet. Spørsmålet går med eit samandrag av skjermen (råda,
  snødjupne, GNSS, preparering) til Office. Talespørsmål som dei faste svara ikkje dekkjer, går òg dit. Utan kopling til
  Office eller med AI av står det kvifor. Feilmeldingar frå Office blir viste som dei er.
- **Testar:** Office 19 OK (ny: lokal AI med falsk Ollama – status, henting, ta i bruk, svar til maskina via
  maskinporten, Ollama borte), testkontorkopling ALT OK (ny: AI av gir klar melding). Ende-til-ende med simulert GNSS:
  modellen henta og teken i bruk frå Office › AI, føraren spurde i AI-panelet og fekk svar.

### SNOWMAN Office 1.2.1 og SNOWMAN Snowdeep v1.6.143 – klar feilmelding når Ollama ikkje svarar
- **Bakgrunn:** eigaren fekk «Feil: <urlopen error [WinError 10061] …avslo tilkobling>» under Office › AI med «Lokal
  modell (Ollama)» – Ollama var ikkje installert eller starta på PC-en, og feltet Modell stod som «Ollama».
- **Retta:** Office forklarer no på nynorsk når Ollama ikkje svarar (installer frå ollama.com, «ollama pull llama3.1»,
  eller vel Claude eller Av), og når Ollama ikkje kjenner modellen. Andre nettfeil blir forklarte som elles i Office.
- **Nytt:** Office › AI har ein kort forklaring og eit døme i feltet Modell (t.d. llama3.1 – ikkje «Ollama»).

### Nye namn: SNOWMAN Office 1.2.0 og SNOWMAN Snowdeep v1.6.142
- **Bakgrunn (eigaren):** «Kan du døype om namnet frå kontor til Snowman Office?» og «Du kan også bytte frå SNOWMAN
  snødjupne til Snowman Snowdeep. Då forstår folk det også.» Sjå VEGEN-VIDARE kap. 16, avgjerd 8.
- **Endra:** alle namn som blir viste: SNOWMAN Kontor → **SNOWMAN Office**, SNOWMAN snødjupne → **SNOWMAN Snowdeep**,
  kontormodus → **Office-modus**, fana og knappen «Kontor» → «Office», «HENT FRÅ OFFICE», «KOPLING TIL SNOWMAN OFFICE»,
  tittel på sidene, varsel, hendingar, forbetringar, LES-MEG, README og CLAUDE.md.
- **Endra:** nedlastingane heiter **SNOWMAN-Snowdeep.zip** og **SNOWMAN-Office.zip**. Dei gamle namna (SNOWMAN-snodjupne.zip
  og SNOWMAN-Kontor.zip) blir lagde ved sida av som kopi, så gamle lenkjer verkar. `START-SNOWMAN-KONTOR.bat` heiter no
  `START-SNOWMAN-OFFICE.bat`.
- **Endra (Windows):** INSTALLER-WINDOWS.bat lagar oppgåva og brannmurreglane som «SNOWMAN Office» og fjernar dei gamle
  («SNOWMAN Kontor»). Utan ny installasjon held dei gamle fram og verkar som før.
- **Uendra med vilje:** mappene `pc/`, `base/`, `kontor/`, API-adressene, innstillingane i maskinene (`kontor_*`),
  `--kontor` og `TENESTE-SNOWMAN-KONTOR.bat` – elles ville den automatiske oppdateringa og koplinga i maskinene gått tapt.
  Tidlegare oppføringar i denne loggen har dei gamle namna.
- **Testar:** Office 18 OK, testkontorkopling ALT OK, testautoport OK, Base 44 OK.

### SNOWMAN Kontor 1.1.2 og PC-prototype v1.6.141 – kontoret har same layout som SNOWMAN snødjupne
- **Bakgrunn (eigaren):** «Har Snowman Kontor same layout som snødjupne?» → «gjer 1 og 2»: (1) rydd bort det som berre
  gjeld maskina i kontormodus, (2) flytt alt kontorsida gjer inn i same layout.
- **Rydda (kontormodus):** Start prep, Reset spor, Demo, Maskin, helling/fart/kurs/spor/areal/tid, eiga snødjupne og
  maskinfiguren er skjulte, og fanene Maskin, Antenne og helling og Drivstoff. GNSS-boksen oppe til høgre viser
  **KONTOR** og kor mange maskiner som er på kartet (trykk = maskinene og Base).
- **Nytt:** nede til venstre står **maskinene i sanntid** som fliser (namn, snødjupne, fix, fart, PREP) – trykk for å
  gå til maskina på kartet. Verktøylinja har **▤ Kontor** (med tal på nye forslag) og **⇪ Publiser**.
- **Nytt:** Innst. › **Kontor** (fyrste fane) har alt frå kontorsida: Publiser, Oversikt (maskinene og korreksjonane
  frå Base), Forslag (godkjenn/avvis/gjort, «Vis på kartet»), Pakkar (versjonar, gjer aktiv), Brukarar (ny, endre,
  passord, slett), Forbetringar, AI og System (oppdatering, Base-adresse, hendingar). Kontorsida på 8790 er ein reserve.
- **Tryggleik:** kalla går via `/api/kontormodus/k/…` til Kontor med den lokale nøkkelen. Berre i kontormodus, berre
  127.0.0.1, berre ei fast liste adresser og berre med headeren `X-Snowman-Kontor` (andre nettstader kan ikkje sende han).
  I maskina svarar adressa 403.
- **Testar:** testkontorkopling ALT OK, Kontor 18 OK, testautoport OK. Ende-til-ende: to simulerte maskiner og eit
  forslag – alle sju delane opna, ny brukar lagra, forslag godkjent, «Vis på kartet». Maskinmodus med simulert GNSS
  uendra (RTK FIX, Start prep og Demo synlege, ingen Kontor-knappar).

### SNOWMAN Kontor 1.1.1 og PC-prototype v1.6.140 – varsel og éin knapp for ny versjon av Kontor og kartet
- **Bakgrunn (eigaren):** «Lag også slik at eg får varsel i Snowman kontor om at det er ny versjon tilgjengeleg og at
  eg kan laste den ned, slik som i Snowman snødjupne. Det blir tungvindt om eg manuelt må laste ned ein ny zip-fil.»
  Før: Kontor såg berre på sin eigen versjon, så ein ny versjon av SNOWMAN snødjupne kom aldri inn i kartet på kontoret.
- **Nytt (Kontor):** sjekken les både Kontor-versjonen og versjonen av kartet (`pc/<nyaste>/snowman_pc.py`) på GitHub,
  ved oppstart og kvar 3. time. Ny versjonsmappe (t.d. `pc/v1.7`) blir funnen via lista over `pc/`.
- **Nytt:** **gult varsel øvst på kontorsida og i kartet** med «Oppdater no» og «Seinare». Varselet står òg i hendingane
  og under Forbetringar.
- **Nytt:** er berre kartet nytt, blir **berre kartet** starta på nytt – kontorsida, maskinporten og maskinene held fram.
  Er Kontor nytt, startar heile Kontor på nytt som før.
- **Nytt (PC):** i kontormodus går «Hent siste versjon» og varselet via SNOWMAN Kontor, så begge blir oppdaterte saman.
- **Retta:** pakkane til kartet blir installerte frå nyaste `pc/v*/requirements.txt` (før fast `pc/v1.6`). Oppdateringa
  hentar berre versjonsmapper i `pc/` som kan køyrast – ikkje dei gamle prototypane.
- **Regel (CLAUDE.md):** ny versjon av snødjupne treng ingen ny Kontor-versjon. Endrar ein anleggspakka, maskin-API-et
  eller terrengformatet, blir `SNOWMAN_MIN` og Kontor-versjonen auka.
- **Testar:** Kontor 18 OK (nye: varsel berre for kartet, ny versjonsmappe, oppdatering av berre kartet startar berre
  kartet), testkontorkopling ALT OK. Ende-til-ende mot GitHub: Kontor med kart 1.6.100 varsla om 1.6.139, «Oppdater no»
  i kartet henta han, og berre kartet starta på nytt (Kontor gjekk vidare).

### SNOWMAN Kontor 1.1.0 og PC-prototype v1.6.139 – kontoret får same kart som maskinene, terreng ut til maskinene og sanntid
- **Bakgrunn (eigaren):** «Snowman Kontor bør ha meir eller mindre same funksjonar som Snowman Snødjupne. Det gjer det
  lettare å sjå kva som skjer i maskinene. Det bør også kunne lastast inn karta som eg brukar i dag. Eg må kunne legge
  inn nye kart og desse pushest ut til maskinene. Den kontorversjonen som du laga, vil ikkje fungere.»
  **Avgjerd (eigaren):** karta = terrengmodellane; kontoret = SNOWMAN snødjupne i kontormodus; sanntid ute i bakken;
  føraren tek nytt terreng i bruk. Sjå VEGEN-VIDARE kap. 16, avgjerd 7.
- **Nytt (Kontor):** Kontor startar SNOWMAN snødjupne frå `pc/` i **kontormodus** (utan GNSS, NTRIP og motor) på
  http://localhost:8765/ – same kart, 3D, terrengbibliotek, trasear, hindringar og kontrollpunkt som i maskina.
  Lenkje «Kart og anlegg» på kontorsida. Kontor-zip-en har no `kontor/v1.0` og `pc/v1.6`; oppdateringa tek begge.
- **Nytt (PC):** fana **Kontor** i kontormodus: publiser til maskinene med merknad og terrengmodellane (aktive lag),
  status for pakka og maskinene. Kartet viser **maskinene i sanntid** (namn, snødjupne, fix, PREPARERER, fart) og dei
  delte RTK FIX-målingane siste 12 t, farga etter snødjupne. Eiga maskin blir ikkje vist i kontormodus.
- **Nytt:** **terreng i anleggspakka** (`terreng/<id>/meta.json` + `grid.npy`, maks 4 GB, sha256 per fil). Maskina lastar
  ned på wifi og viser **⛰ TA I BRUK NYTT TERRENG**. Blir avvist medan prepareringa går. Lokale lag blir slått av (ikkje
  sletta), det gamle terrenget blir teke vare på (tre siste). Kontoret ser terrengversjonen til kvar maskin.
- **Nytt:** **sanntid** frå maskina: posisjon, snødjupne, fix og «preparerer» kvart 10. s og RTK FIX-målingar (berre
  kalibrert, ikkje demo). Wifi på anlegget først, så **port 8791 ute** (Innst. › Trasear › Kopling til SNOWMAN Kontor:
  «Adresse ute», «Port ute», «Sanntid til kontoret»). Linja «Sanntid: sender via …» viser vegen.
- **Nytt (Kontor):** **maskinporten 8791**: berre maskin-API-et og berre rolla «maskin» – kontorsida, innlogging og
  kontor-API finst ikkje der. INSTALLER-WINDOWS.bat opnar 8791 i brannmuren. Pakker over 50 MB blir berre henta på wifi.
  **Opne aldri 8790 i ruteren** – send berre 8791 vidare.
- **Endra:** hjarteslaget held på siste posisjon og verdiar når eit felt manglar (t.d. ved pakkehenting).
- **Testar:** Kontor 14 OK (ny: maskinporten), testkontorkopling ALT OK (ny: terreng, sanntid via 8791, feil når
  begge vegar er nede), Base 44 OK. Ende-til-ende med simulert GNSS: maskina sender via 8791, kartet i kontormodus
  viser maskinene og målingane.

## 2026-11-22

### PC-prototype v1.6.138 – 3D-oversikt over heile terrenglaget
- **Bakgrunn:** 3D-visinga viser berre 300 × 300 m rundt maskina (eller midt i modellen utan GNSS), så heile
  «Fjellseter 2025.pxy» (1,2 × 1,2 km) var aldri synleg. **Avgjerd (eigaren):** forslag 2 – eiga oversiktsvising.
- **Nytt:** knappen **🗺 OVERSIKT** i 3D/Frontrute og **3D-OVERSIKT** per lag i Terrengbiblioteket opnar eit eige
  vindauge med heile laget i 3D. Ruta blir vald etter storleiken (2 m for 1,2 km, maks om lag 620 × 620 punkt).
  Høgdekurver kvar 5. m (tjukkare kvar 25. m), trasear, forbodne område, hindringar og ei raud nål der maskina står.
  Dra for å snu og vippe, to fingrar eller høgre museknapp for å flytte, klyp eller hjul for zoom, og knappane
  ⟲ ⟳ ＋ － TOPP HEILE LUKK. Lag under det valde laget blir tekne med rundt kanten (same mjuke overgang som i
  «mjuk overgang mellom terrenglag» under).
- **Avgrensing (med vilje):** oversikta er ikkje for køyring og opnar ikkje under preparering. Køyrevisinga er uendra
  (300 × 300 m, 1 m rute, detaljflate nær maskina). Snødjupna blir ikkje vist i oversikta.
- **Ny API:** `GET /api/terrain/overview?id=…` (eller `lat`/`lon` for laget under maskina).
- **Test:** lag på 2400 × 2400 ruter (0,5 m) med 300 «tre»: henta og teikna på om lag 2 s i nettlesar utan skjermkort,
  snu, zoom, dra og lukk utan JS-feil.
- **Merknad om versjonsnummer:** to arbeidsøkter jobba parallelt i dag. «Mjuk overgang mellom terrenglag» og
  «anleggspakke frå kontoret» kom begge ut som v1.6.136, og Kontor-delinga tok v1.6.137. Denne endringa er difor
  v1.6.138.

### SNOWMAN Kontor 1.0.0, SNOWMAN Base 1.4.0 og PC v1.6.137 – Base og Kontor blir to program (VEGEN-VIDARE kap. 16, avgjerd 6)
- **Avgjerd (eigaren):** SNOWMAN Base på Raspberry Pi-en skal berre ha med satellittar og NTRIP å gjere – «ikkje noko
  anna som kan rote ting til». Kontordelen blir eit eige program, **SNOWMAN Kontor**, på ein **Windows-PC** på
  anlegget. Maskinene når Kontor **berre på wifi på anlegget** – ingen open port mot internett for Kontor.
  **Kvifor:** ei oppdatering av kontordelen starta heile Base på nytt, så maskinene mista korreksjonane. Feil eller
  store filer i kontordelen kunne ramme casteren. Anlegg som brukar CPOS (utan eigen base) treng òg kontoret.
- **Nytt program `kontor/v1.0` (SNOWMAN Kontor 1.0.0, port 8790):** kontorsida, anleggspakke (formatversjon 1, flytta
  frå Base), forslag frå førarane, maskinoversikt med pakkeversjon, deling (API v1, for v1.8), forbetringar og AI.
  Eigne brukarar: rolla **maskin** (tråkkemaskinene) og **kontor** (administrator). Les statusen til SNOWMAN Base
  (berre lesing): korreksjonsstraumane på oversikta, og åtvaringane frå Base i forbetringslista. Funn frå reglane som
  ikkje slår til lenger, blir merkte «gjort» av seg sjølv. Windows: `INSTALLER-WINDOWS.bat` (oppgåve ved oppstart,
  brannmur 8790 berre privat nett), `START-SNOWMAN-KONTOR.bat`, oppdatering som dei andre programma. Ny nedlasting
  `SNOWMAN-Kontor.zip`. 13 testar.
- **SNOWMAN Base 1.4.0:** kontorsida, anleggspakke, forslag, deling, forbetringslager (database) og AI er tekne bort.
  Maskin-API-et på port 2101 (Base 1.3) er fjerna – casteren svarar berre på NTRIP. Den lokale sida heiter no
  **oppsettsida** (`/oppsett/`, `/kontor/` blir sendt dit): mountpoints, tilgang/DDNS, brukarar, oppdatering.
  Statussida viser **åtvaringar** om korreksjonane (reglane, utan database), og `/api/status` har med åtvaringane,
  dagstal per mountpoint og tilkoplingar i dag, som Kontor les. Gamle innstillingar for deling, anleggspakke og AI
  blir ignorerte. 44 testar (nye: kontordelen er borte, casteren svarar berre NTRIP, åtvaringar i statusen).
- **PC v1.6.137:** «Kopling til SNOWMAN Base» heiter no **«Kopling til SNOWMAN Kontor»**, med eiga adresse (IP-adressa
  til kontor-PC-en), port 8790 og eigen brukar (rolla maskin) – ikkje lenger same som NTRIP. Knappen heiter
  **HENT FRÅ KONTOR**. Innstillingane frå v1.6.136 (`base_*`) blir gjorde om automatisk. Peikar adressa til Base
  eller casteren, forklarar SNOWMAN kva som er feil. `basekopling.py` → `kontorkopling.py`,
  `test/testbasekopling.py` → `test/testkontorkopling.py` (23 kontrollar mot ein ekte SNOWMAN Kontor).
- Testa saman: Base 1.4 + Kontor 1.0 + SNOWMAN 1.6.137 – Kontor les statusen og åtvaringane frå Base, maskina hentar
  pakka frå Kontor, melder seg med namn og pakkeversjon, og sender ein lokal hindring som forslag. Skjermbilete av
  kontorsida, statussida og oppsettsida i Base og Trasear-fana.

### PC-prototype v1.6.136 – anleggspakke frå kontoret (SNOWMAN Base), VEGEN-VIDARE kap. 16 steg 2
- **Nytt:** Innst. › Trasear › «Anleggsdata frå kontoret (SNOWMAN Base)». Valfri kopling (av som standard). Tomme felt
  = same adresse, port og innlogging som NTRIP, sidan Base 1.3.0 svarar på maskin-API-et på port 2101.
  **HENT FRÅ BASE** hentar den aktive anleggspakka (trasear, forbodne område, hindringar, kontrollpunkt).
  **Kvifor:** første steg i at kontoret kan styre anlegget – kontorsida har ingen verknad før maskina kan ta imot.
- Pakka blir kontrollert (sha256 for heile pakka og kvar fil, manifest, formatversjon, innhald) og teken i bruk heilt
  eller ikkje i det heile. Ho blir lagra i `data/anleggspakke/` og gjeld sjølv om Base er borte. Det som låg i maskina
  før, blir teke vare på i `data/anleggspakke/forrige/`. Ei fil som manglar i pakka, betyr at maskina held på det ho har.
- **Avgjerd 1 (2026-11-20) er innført:** når koplinga er på og ei pakke er henta, er trasear, forbodne område og
  kontrollpunkt **styrte frå kontoret** (låste i maskina, merkte 🔒). Ei **ny hindring** kan framleis leggjast inn: ho
  gir varsel med éin gong, er merkt «lokal – ventar på kontoret» og blir sendt som forslag. Når kontoret tek ho med i ei
  ny pakke (same id, eller same type innan 2 m), blir den lokale fjerna. Slår ein av koplinga, kan alt redigerast att.
- **SEND FORSLAG TIL KONTORET:** fritekst med posisjonen til maskina. Forslag som ikkje kjem fram, ligg i kø og blir
  sende ved neste henting.
- Maskina sender hjarteslag med namn, SNOWMAN-versjon og pakkeversjon, så kontoret ser kva versjon kvar maskin har.
  Fast maskin-ID i `data/maskin-id.txt`.
- Passordet til Base blir aldri sendt til nettlesaren; endringar blir skrivne i feltloggen utan passord.
- Står att: automatisk henting, administrator-PIN på av-brytaren, fingeravtrykk av terrenget, lokale hindringar på
  kartet på kontorsida.
- Test: `python3 test/testbasekopling.py` (21 kontrollar mot ein ekte SNOWMAN Base: henting via 2101, lås, lokal
  hindring som blir godkjend, kø når Base er borte, omstart, skadd pakke). Testa med simulert GNSS (RTK FIX) og
  skjermbilete av Trasear-fana.

### PC-prototype v1.6.136 – mjuk overgang mellom terrenglag og samanlikning med overlappande lag
- **Bakgrunn:** når maskina køyrer ut av det detaljerte laget (t.d. Sykkylven Skisenter frå drone), brukar SNOWMAN
  allereie neste aktive lag i lista. Men er laga ikkje heilt like i høgd, gav det eit trinn i 3D og eit hopp i
  snødjupna ved grensa. **Avgjerd (eigaren):** lag forslag 1 (mjuk overgang) og 2 (mål skilnaden).
- **Nytt – mjuk overgang:** dei siste 15 m inn mot kanten av eit lag, og kring hol i laget, blir høgda gradvis blanda
  med laget under (jamn S-kurve frå 0 til 100 %). Gjeld både snødjupna og 3D/Frontrute. Hol under om lag 4 m blir ikkje
  rekna som kant. Er det ikkje noko lag under, blir laget brukt som før. Avstanden til kanten blir rekna éin gong per
  lag (om lag 1,5 s for 5,7 mill. ruter) og lagra som `edge-*.npy`.
- **Nytt – samanlikning:** ved import blir den nye modellen samanlikna med kvart aktive barmarkslag han overlappar
  (median, spreiing som 95 % innanfor, største skilnad, del i overlapp). Åtvaring når medianen er 0,10 m eller meir
  (trinn ved overgangen) eller spreiinga er 0,50 m eller meir (tre, bygg eller endra terreng). Same samanlikning blir
  vist under kvart lag i Terrengbiblioteket, og blir rekna på nytt i bakgrunnen etter import, sletting, PÅ/AV,
  prioritet og jamning.
- **Test:** `test/testovergang.py`: grunnlag 0,20 m over det detaljerte laget → største sprang 0,5 cm per 25 cm (før
  20 cm), 3D-utsnitt maks 2 cm per meter, hol på 30 × 30 m utan trinn, lite hol utan overgangssone, oppslag 0,3 ms,
  samanlikninga finn −0,20 m. Testterrenget (`testterreng.py` med og utan `--detalj`) importert gjennom vanleg
  import: 0,000 m avvik mot fasit over overgangen. `testtre.py` og `testpxy.py` OK.

### Dokumentasjon – ortofoto som lag (VEGEN-VIDARE kap. 21)
- **Nytt:** analyse av ortofoto (flybilete) som lag i kart, 3D og Frontrute. Det er mogleg: som bakgrunn med PÅ/AV i
  kartet, og som botnlag i 3D-teksturen, så biletet følgjer terrenget. Krev GeoTIFF eller JPG/PNG med world-fil.
  Biletet blir gjort om til lokale kartfliser ved import.
- **Avgjerd (eigaren):** lagt til i vegen vidare. Ingen kodeendringar. Ventar på fila frå dronefirmaet.
- **Kvifor:** eigaren har eit ortofoto frå same droneflyging som terrengmodellen for Sykkylven Skisenter.

### PC-prototype v1.6.135 – eigne område for jamning av terrenget
- **Avgjerd (eigaren):** føraren skal kunne markere område sjølv, med alle tre typane.
- **Nytt:** under kvart lag i Terrengbiblioteket: «Teikn område» med **🌲 FJERN TRE HER** (filteret berre inni),
  **▭ JAMN UT HEILT** (alt inni blir glatt bakke frå kanten – for tett skog eller bygg som filteret ikkje tek) og
  **🛡 VERN** (blir aldri endra – t.d. ein hoppkant). Teikninga brukar same verktøy som trasear (trykk hjørne på kartet,
  ✓ FERDIG), og terrenget blir rekna ut på nytt med éin gong. Områda står i lista under laget med VIS og SLETT, og blir
  viste på kartet saman med terrengomrisset (grøn, oransje, blå). **FJERN TRE** slår no filteret på heile laget av og på;
  **ANGRE ALT** gir originalen tilbake og slettar områda.
- **Korleis:** alt blir alltid rekna frå originalen i rekkjefølgja fjern → jamn → vern, så eit område kan slettast
  utan at noko blir ståande att. «Jamn ut heilt» tilpassar eit plan til ein ring på 3 m rundt området og interpolerer
  avviket frå planet inn over området, så skråninga held fram. Område utanfor laget blir avviste. Kvar endring blir
  logga.
- **Test:** `test/testtre.py` utvida: vern, fjern tre her, jamn ut heilt (tett skog 40 × 40 m, 12–16 m høg → maks feil
  0,39 m), område utanfor laget, og attende til originalen. Flyten i førarskjermen er testa i nettlesar utan JS-feil.

### PC-prototype v1.6.134 – «FJERN TRE»: jamn ut tre og bygg i terrengmodellen
- **Bakgrunn:** 3D-biletet frå laget «Sykkylven Skisenter» (.pxy, 119 mill. punkt) hadde mange piggar. Fila har ingen
  klassar (bakke/vegetasjon/bygg), så SNOWMAN brukar snittet av alle punkt i kvar rute på 0,5 m – då kjem trekroner
  og tak med i terrenget.
- **Nytt:** knappen **FJERN TRE** per lag i Terrengbiblioteket. Han verkar på laget som alt er importert – ingen ny
  import av 9,2 GB. Laget blir merkt «🌲 Tre og bygg fjerna …», og knappen blir til **ANGRE JAMNING**. Originalen blir
  teken vare på (`grid_orig.npy`), og fylgjer med til eldre versjonar ved ERSTATT. Køyrt på nytt går filteret alltid
  frå originalen. 3D hentar terrenget på nytt med éin gong. Endringa blir logga (del av rutene, største endring, tid).
- **Korleis:** forenkla progressiv morfologisk filtrering (Zhang mfl. 2003) i rein numpy: flata blir «opna» (minimum,
  så maksimum) med vindauge 2 → 24 m. Ruter som stikk meir enn 0,4 m + 0,25 · vindauge (maks 2,5 m) over den opna
  flata, er tre/bygg. Kronekanten blir teken med når ho ligg meir enn 0,3 m over (inntil 8 m ut). Bakken under blir
  den opna flata pluss avviket frå bakkerutene rundt, så skråninga held fram rett under treet. To rundar, så tre langs
  kanten av dekninga òg blir tekne. Ruter utan data blir aldri fylte.
- **Test:** `test/testtre.py` (syntetisk 35 % skråning med bølger, knaus på 4 m, hus og 400 tre): snittfeil 0,21 m →
  0,012 m, ruter med feil over 1 m 4,7 % → 0,03 %. Knaus, bølger og bratt plan (60 %) blir ikkje endra. 2385 × 2379
  ruter tek om lag 2 s og 0,4 GB minne.
- **Avgrensing:** smale, bratte ting (t.d. ein hoppkant på 1,5 m og 4 m brei) kan ikkje skiljast frå ei hekk og kan bli
  jamna ut. Store tette skogsområde breiare enn om lag 24 m blir ikkje tekne. Importen er uendra.

## 2026-11-20

### SNOWMAN Base v1.3.0 – maskin-API på port 2101 og format for anleggspakka («SNOWMAN Kontor», VEGEN-VIDARE kap. 16)
- **Avgjerder (eigaren):** kontordelen blir verande i Base. Rekkjefølgje: format for anleggspakka → maskina tek imot
  (pc/v1.7) → kartfane i 2D på kontoret → innstillingar → 3D. Lokal redigering når maskina er kopla til Base: berre
  forslag for trasear, men ny hindring lokalt med éin gong. Terreng blir ikkje sendt i første versjon (fingeravtrykk i
  staden). Innstillingar i tre grupper (automatisk / føraren godtek / berre ved maskina). Maskinene når Base gjennom
  port 2101 som Norman sin base. Base skal stå åleine på Raspberry Pi 5 ved antenna.
- **Nytt:** maskindelen av API-et (info, hjarteslag, målingar, maskiner, anleggspakke, forslag, baner) svarar òg på
  casterporten. **Kvifor:** maskinene på mobilnettet nådde berre korreksjonane – API-et låg på 8780, som aldri skal
  opnast. No treng ruteren berre port 2101. Kontoret, innlogging til kontoret og økter er aldri tilgjengelege på 2101.
  «api» er reservert og kan ikkje brukast som mountpoint-namn.
- **Nytt:** format for anleggspakka, formatversjon 1 (`anleggspakke.py`): `manifest.json` med sha256 per fil, og
  `trasear.json`, `objekt.json`, `kontrollpunkt.json` i same format som SNOWMAN snødjupne lagrar. Base kontrollerer
  pakka ved opplasting (manifest, sha256, ukjende filer, filnamn, storleik utpakka, koordinatar, radius, UTM-sone,
  like id-ar) og avviser feil med forklaring. Innhaldet blir lagra og vist på kontorsida (tal på trasear, hindringar …).
  **Kvifor:** pakka var ei zip-fil utan definert innhald, så maskina kunne ikkje vite kva ho skulle gjere med henne.
- **Endra:** opplasting av anleggspakke utan manifest blir no avvist (ingen pakker er i bruk i drift).
- Testar: 8 nye (format, API på 2101, kontoret stengt på 2101, NTRIP uendra, reservert namn). Alle 56 går gjennom.

---

## 2026-10-31

### SNOWMAN Base v1.2.0 – brukarnamn og passord, rettingar frå analysen, tilgang som Norman sin base
- **Avgjerd (eigaren):** ingen nøklar – berre brukarnamn og passord («nøklar er lett å miste»). Anlegget har fiber, så
  maskinene skal nå Base som Norman sin base: fast namn (dynamisk DNS) og port 2101.
- **Innlogging (nytt):**
  - Brukarar med rolla **ntrip** (maskinene: NTRIP og API med same brukarnamn og passord, Basic) og **kontor**
    (administrator: kontorsida med økt som gjeld 12 t etter siste bruk).
  - Første administrator blir laga på kontorsida (berre frå det lokale nettet) eller med `brukar legg-til NAMN --rolle kontor`.
  - Fana «Brukarar»: lag, endre, nytt passord, slett (ikkje siste administrator). Nytt passord loggar ut gamle økter.
  - Gløymt passord: `brukar passord NAMN` på maskina Base køyrer på. Kommandoen `nokkel` og `NOKLAR.txt` er fjerna;
    gamle nøklar i `base.json` blir ignorerte. NTRIP-brukarar frå før held fram (rolla ntrip).
  - API v1 er uendra bortsett frå innlogginga (ingen maskiner brukar API-et enno; SNOWMAN v1.8 brukar NTRIP-brukaren).
- **Retta (frå analysen 2026-10-31):**
  - H1: kommandoar (`brukar`, `mountpoint ny`) medan Base køyrer gjeld innan 2 s, og blir ikkje overskrivne når
    kontorsida lagrar (innstillingane blir lesne på nytt før kvar endring).
  - H2: ventetid før byte tilbake til kjelde med høgare prioritet (`tilbake_etter_s`, standard 60 s, på kontorsida).
  - H3: statussida krasjar ikkje når berre eit tillegg sender.
  - M1: tcp-tenar – ny tilkopling tek over, og ei stille tilkopling blir lukka etter 60 s.
  - M2: alle byte av kjelde blir logga og talde.
  - M3: éin Base per port (Windows: SO_EXCLUSIVEADDRUSE; tydeleg feilmelding om porten er i bruk).
  - M4: sperre i 10 min etter 10 feil passord frå same IP (NTRIP, opplasting og kontor), maks 20 tilkoplingar per IP
    og 200 i alt, `hendingar.log` blir rotert ved 5 MB.
  - M5: .bat-filene er bygde slik at oppdateringa kan byte dei ut medan Base køyrer.
  - M6: `INSTALLER-WINDOWS.bat`: oppgåve ved oppstart av Windows (`TENESTE-SNOWMAN-BASE.bat`, startar på nytt ved
    feil), brannmur (2101, og 8780 berre privat), ingen dvale i straumen, USB-straumsparing av. Ikkje testa på Windows.
  - L1: sending til maskinene har eigen frist (30 s), lesing av GGA brukar select. L2: kopi av mountpoint-lista der ho
    blir gått gjennom. L3: rydding av rådataloggen med lås. L4: ny opplasting tek over utan å blande data. L7: AI-samandraget
    fjernar også brukarnamn.
  - Åtvaring (forbetringsforslag) når to kjelder har same stasjons-ID.
- **Tilgang (nytt):** fana «Tilgang» viser lokale og offentleg IP, CGNAT-sjekk, kva som skal stå i SNOWMAN ute og på
  anlegget, og dynamisk DNS: Base kallar oppdaterings-adressa (t.d. DuckDNS) kvart 10. min og sjekkar at namnet peikar rett.
- **Testa:** 48 testar (18 nye), mellom anna innlogging og roller, første administrator, kommandoar medan Base køyrer,
  ingen blafring, tcp-tenar og opplasting som tek over, sperre og to Base på same port. Kontorsida klikka gjennom i nettlesar.

### Analyse av SNOWMAN Base v1.1.1 (berre dokumentasjon)
- **Bakgrunn:** eigaren bad om ein grundig analyse: programmeringsfeil, mottak frå GPS-antenna, og korleis SNOWMAN
  snødjupne kan nå Base slik som Norman sin base.
- **Funn:** tre feil med høg prioritet (H1–H3) og seks middels (M1–M6), dei fleste stadfesta med testskript.
  Ført inn i VEGEN-VIDARE kap. 18 med tilrådd rekkjefølgje for Base v1.2.
- **Ingen kodeendring.**

## 2026-11-19

### PC-prototype v1.6.133 – trasear, forbodne område og hindringar i 3D og Frontrute
- **Nytt:** 3D-terreng og Frontrute viser no det som er teikna på kartet: trasear som kantlinje i fargen til traseen
  (svak farge inni), forbodne område med raud stipla kant og raud skravering, og hindringar som raud ring på bakken med
  radiusen til hindringa og ein liten namnelapp om lag 1,5 m over flata (snur seg alltid mot føraren).
- **Korleis (analyse og avgjerd):** teikninga blir måla inn i same tekstur som høgdekurvene, snødjupna og spora – både
  grunnbiletet (±150 m, 4 px/m, linjer 1,5 m) og detaljflata nær maskina (12–16 px/m, linjer 0,6 m). Ingen 3D-linjer:
  det som er måla inn, ligg alltid på flata og følgjer terrenget, og når snøflata løftar nettet, blir teikninga med opp.
  Eigaren valde «ring + liten namnelapp» for hindringar.
- **Endra:** `TRA.geo3d()` gir geometrien til 3D; `T3D.traChanged()` teiknar på nytt når trasear eller hindringar blir
  endra, viste eller skjulte. «VIS TRASEAR PÅ KARTET» gjeld òg 3D og Frontrute.
- **Merknad:** three-pakka i SNOWMAN har ikkje `Sprite`; namnelappane er flate plater som blir snudde mot kamera kvar
  ramme.
- **Test:** simulator med testterreng, éin trasé («Nedfarten»), eitt forbode område («Bekk») og ein hydrant via API.
  Chromium (WebGL): 3D-terreng viser kantane til traseen som gule linjer som følgjer bakken, det forbodne området med
  raud skravering og namnelappen «H Hydrant 3»; Frontrute viser kanten til traseen framfor maskina. `node --check` på
  skriptet og ingen JavaScript-feil.

### PC-prototype v1.6.132 – store punktfiler blir alltid lesne berre éin gong
- **Bakgrunn:** importen av «Sykkylven Skisenter terreng pxy fil.pxy» (9,2 GB, 119 464 803 punkt) i v1.6.131: prøvane
  bomma på kantane, så tryggleiksnettet las heile fila ein gong til (om lag 30 min totalt). Resultatet var rett: 0,5 m
  rute, 2385 × 2379 ruter, 0,92 km², høgd 347–777 m, +0,03 m mot «Fjellsetra GEOData» (NN2000).
- **Endra:** `punktsky.Gridder.grow` – når punkt fell utanfor rutenettet, blir det utvida undervegs (med margin), og det
  som alt er samla, blir flytta over. Fila blir aldri lesen på nytt. Tomme kantar blir skorne bort til slutt. Tak på
  utvidinga: 4 × `MAX_CELLS` (om lag 650 MB minne), elles melding om å dele opp fila.
- **Endra:** XYZ/PXY blir merkt som terrengpunkt («bakkepunkt brukte») i staden for «ikkje klassifisert».
  Åtvaringa om koordinatsystem seier no «ein kjend stad i nærleiken (maskina, sist kjende posisjon eller eit
  terrenglag)».
- **Test:** `test/testpxy.py` (no 14 punkt – m.a. for små prøvekantar: utvida éin gong, ingen ny gjennomgang, same
  høgder): ALT OK. `test/lidar/testlidar.py`: ALLE TESTAR OK. 760 MB-fila: 15 s, tomme kantar skorne bort.

### PC-prototype v1.6.131 – UTM-sona blir funnen også utan GNSS
- **Retta:** .pxy-fila for Sykkylven Skisenter gjekk gjennom på Fjellsætra (v1.6.128, med GNSS-posisjon), men vart
  avvist heime i v1.6.130: «Fila manglar koordinatsystem». Fila har ingen koordinatsystem, og sona vart berre funnen
  frå GNSS-posisjonen til maskina i augeblinken.
- **Endra:** `punktsky.epsg_from_hint` tek imot fleire kjende stader. SNOWMAN prøver i rekkjefølgje maskina no, sist
  kjende posisjon (`data/sist-posisjon.json`, same som Vêr brukar) og midten av kvart terrenglag i biblioteket, og vel
  sona der midten av fila ligg innan 30 km av ein av dei.
- **Test:** `test/testpxy.py` (no 13 punkt, m.a. inga sone utan stad, inga sone med berre ein stad 45 km unna, sone 32
  frå eit terrenglag når GNSS manglar): ALT OK. Analyse frå sti utan GNSS i SNOWMAN: «EUREF89 UTM 32N», ingen feil.

### PC-prototype v1.6.130 – terrenganalysen held fram når ein går ut av Terreng
- **Retta:** gjekk føraren ut av Terreng-fana, lukka innstillingane eller lasta sida på nytt medan ei stor fil vart
  analysert, forsvann analysen eller resultatet (melding frå eigaren).
- **Endra:** «ANALYSER FRÅ STI» køyrer no analysen i bakgrunnen i SNOWMAN-tenesta. Resultatet blir verande i tenesta
  til førarskjermen har vist det (`/api/terrain/progress` gir `result`, `/api/terrain/progress/clear` etter visning).
  Når Terreng-fana blir opna, held framdrifta fram der ho var, eller resultatet blir vist. Med opplasting blir
  resultatet òg teke vare på (men opplastinga sjølv krev at sida er open – bruk «frå sti» for store filer).
  Berre éi analyse om gongen; ei ny blir avvist med melding medan den første går. Start og slutt blir skrivne i
  feltloggen.
- **Test:** Chromium: analyse frå sti (760 MB), byte fane, lukk innstillingane, last sida på nytt, opne Terreng:
  «Les punkta: 62 % … om lag 7 s att», deretter resultatet. Tenesta tømde resultatet etter visning. Ingen
  JavaScript-feil.

### PC-prototype v1.6.129 – store terrengfiler: lesing der fila ligg, framdrift og éin gjennomgang
- **Bakgrunn:** eigaren importerte .pxy-fila for Sykkylven Skisenter (8,7 GB). Det tok over 30 min utan teikn til
  framdrift: nettlesaren kopierte heile fila til SNOWMAN (om lag 13 MB/s), og fila vart så lesen to gonger.
- **Nytt – les fila der ho ligg:** Innst. › Terreng har eit felt for stien til fila på PC-en («Kopier som bane» i
  Utforskar) og knappen «ANALYSER FRÅ STI». SNOWMAN les fila direkte (`POST /api/terrain/analyse_path`): ingen
  opplasting, ingen kopi på disken, og fila blir aldri flytta eller sletta. Store GeoTIFF-filer blir klipte rett frå
  originalfila.
- **Nytt – framdrift:** «Tek imot fila» / «Les punkta»: prosent, GB og tid att, med stolpe. Førarskjermen spør
  `GET /api/terrain/progress` kvart sekund. Gjeld både opplasting og lesing frå sti.
- **Endra – éin gjennomgang:** for XYZ/PXY blir ytterkantane og talet på punkt anslått frå 64 prøvar spreidde over
  fila (med margin), i staden for å lese heile fila éin gong ekstra. Fell punkt likevel utanfor, blir fila lesen ein gong
  til med dei faktiske kantane (og framdrifta seier frå). Små filer (under 64 MB) blir lesne heilt som før.
- **Kvifor / avgjerd:** eigaren bad om alle tre forbetringane etter importen av .pxy-fila.
- **Test:** `test/testpxy.py` (no 9 punkt, m.a. prøvar og ny gjennomgang): ALT OK. `test/lidar/testlidar.py`: ALLE
  TESTAR OK. Laga .pxy med 10 mill. punkt (760 MB): 13 s med éin gjennomgang (før 22 s). I Chromium frå sti: framdrift
  «Les punkta: 9 % (0,1 av 0,8 GB) – om lag 2 min att», resultat utan feil, ingen kopi i `data/upload`. Ingen
  JavaScript-feil.

### PC-prototype v1.6.128 – .pxy (XYZ-koordinatfil) og store punktfiler
- **Bakgrunn:** eigaren har terrengmodellen for Sykkylven Skisenter som «Sykkylven Skisenter terreng pxy fil.pxy»
  (8,56 GB). Dei første 4 KB viste ei tekstfil: overskrifta «XYZ-COORD-FILE ,V1.00,2025-11-21» og deretter éin
  punkt per linje: **nording austing høgd** (t.d. 6913803.858 383462.862 620.026) og komma til slutt. Koordinatane
  passar med EUREF89 UTM 32 ved Fjellsætra.
- **Nytt:** `.pxy` blir godteke i Terreng › Legg til terreng og lese som XYZ (format «PXY (XYZ-koordinatfil)»).
- **Endra:** XYZ/CSV/TXT/PXY blir lesne bit for bit (64 MB om gongen, to gjennomgangar) i staden for alt inn i minnet.
  Før ville ei fil på 8,6 GB krevje langt meir enn 10 GB RAM. Nording/austing-rekkjefølgja blir avgjord frå første bit.
- **Test:** `test/testpxy.py` (overskrift hoppa over, nording/austing bytt, linjer kutta mellom bitar, sone 32 frå
  posisjonen, høgder rette): ALT OK. Laga .pxy med 10 mill. punkt (760 MB): 21 s og 528 MB minne – fila på 8,6 GB
  tek då om lag 4–5 min. `test/lidar/testlidar.py`: ALLE TESTAR OK.

### PC-prototype v1.6.127 – nytt namn på terrenglag
- **Nytt:** knappen «NYTT NAMN» på kvart lag i Innst. › Terreng › Terrengbibliotek. Ein dialog (med skjermtastatur
  når det er slått på) viser det noverande namnet, som kan rettast. Namnet blir lagra i laget, og endringa blir skriven
  i feltloggen («Terrenglag fekk nytt namn: «…» → «…»»). Tomme namn blir avviste, og namnet er høgst 60 teikn.
- **Endra:** `tastatur.js` – `SKB.ask(tittel, {value})` kan fylle ut feltet på førehand.
- **Kvifor:** eigaren har fleire lag med same namn («dtm1_33_111_134 (utsnitt)») og ville kunne skilje dei,
  t.d. «Fjellsætra».
- **Test:** testterreng importert som «dtm1_33_111_134 (utsnitt)» via API og omdøypt i Chromium til
  «Fjellsætra 2026»: dialogen viste det gamle namnet, lista og `/api/terrain` viste det nye. Ingen JavaScript-feil.

### PC-prototype v1.6.126 – mottakaren kjem att av seg sjølv etter USB-brot
- **Bakgrunn (logg 20.11, Fjellsætra):** kl. 11:54:32 forsvann COM3 i Windows (USB-kortet UM981 mista sambandet). Porten
  kom att etter 13 s, og det kom bytes, men verken posisjon (GGA) eller rådata i 4 min – til føraren tok USB-kabelen ut
  og inn kl. 11:58:53. Vakthunden såg at det kom bytes og opna difor ikkje porten på nytt.
- **Nytt:** `snowman_pc.py` – kjem det bytes, men ingen gyldig NMEA og ingen RTCM-rådata på 30 s (`SERIAL_JUNK`),
  blir porten opna på nytt. Dei siste 48 bytane blir skrivne i loggen som hex, så vi ser kva mottakaren sende.
- **Retta:** førarskjermen gav ein JavaScript-feil når SNOWMAN vart avslutta (`traseWarn` var borte, 11:52:39).
- **Funne i loggen – ikkje feil i SNOWMAN:** NTRIP kopla seg til att av seg sjølv ved begge brota (11:18:51 etter 33 s
  utan korreksjonar, 11:23:50 då casteren lukka sambandet) og stod tilkopla heile tida etter omstarten 11:52:57.
  Problemet var mottakaren, ikkje innlogginga. COM3 mangla 08:35–09:39 (kortet ikkje kopla til).
- **Test:** tilfeldige bytes over TCP i staden for mottakar: porten vart opna på nytt etter ~30 s. Ingen endring med
  simulatoren (gyldige data).

### PC-prototype v1.6.125 – hellingsfeltet står alltid når det er slått på
- **Retta:** hellingsfeltet på førarskjermen kom berre fram når mottakaren sende posisjon (GGA). Utan posisjon var det
  borte, og det såg ut som funksjonen ikkje fanst (melding frå eigaren med skjermbilete). No står feltet heile tida
  når «Vis hellinga på førarskjermen» er på, med «HELLING --» til det kjem data. «Tal» skjuler det framleis.
- **Test:** Chromium utan mottakar: feltet viser «HELLING --»; «Tal» av skjuler det, «Tal» på viser det att.
  Ingen JavaScript-feil.

### Analyse: språkmodul (nynorsk, bokmål, engelsk, svensk) – VEGEN-VIDARE kap. 20
- **Nytt (dokumentasjon):** analyse av språkval. Omfanget er om lag 2 500–3 000 tekstar. Tilrådd måte: nynorsk som
  nøkkel og ei ordliste per språk, med automatisk omsetjing på skjermen og `T()` for meldingar. Plan i fire steg.
- **Avgjerd:** språka blir nynorsk, bokmål, engelsk og svensk. Feltloggen blir skriven på same språk som føraren har
  valt (med faste koder per hending for felles analyse). Ventar – ingen kode er endra.

### PC-prototype v1.6.124 – tydelegare namn i Innstillingar, fargane står ved grensene
- **Endra (fanenamn):** «Snøintervall» → **Snødjupne**, «Målprofil» → **Måldjupne**, «Kart» → **Kart og GNSS**,
  «Kalibrering» → **Antenne og helling**, «Kontroll» → **Kontrollmåling**. Overskrifter i fanene same stad
  (SNØDJUPNE – FARGAR, MÅLDJUPNE). Alle tilvisingar «Innst. › …» i SNOWMAN, LES-MEG-filene, `docs/` og
  Word-rettleiinga for UM981/UM980 er oppdaterte (30 stader). Historiske oppføringar i endringsloggen er ikkje endra.
- **Endra:** i Snødjupne står kvar grense med fargane ho skil, t.d. «■ raud → ■ oransje», i staden for «Grense 1».
- **Nytt:** åtvaring når grensene ikkje aukar: «⚠ gul har inga snødjupne: grensa over må vere større enn grensa
  under.» (eigaren hadde to grenser på 0,8, så gult var tomt).
- **Kvifor / avgjerd:** eigaren bad om «Snødjupne» i staden for «Snøintervall» og valde dei fire andre namna etter
  forslag, for at det skal vere lettare å forstå kva fanene inneheld.
- **Test:** Chromium: fanene har dei nye namna, fargane står ved grensene, åtvaringa kjem med like grenser og
  forsvinn når dei er retta. Ingen JavaScript-feil.

### PC-prototype v1.6.123 – kvadratiske fargar i teiknforklaringa
- **Endra:** fargane for snødjupne øvst er like høge som breie: 32 × 32 px på brei skjerm, 30 × 30 px opp til 1600 px
  og 22 × 22 px opp til 1300 px (der fargane kan bryte til to rader, og begge radene må få plass). Med estimat-boksen
  (FRAMFOR) synleg: 22 × 22 px.
- **Kvifor:** eigaren ville ha fargane like høge som breie.
- **Test:** Chromium på 900–1920 px: alle sju fargane synlege frå 1024 px og oppover; 6 av 7 på 900 px
  (v1.6.120: 4 av 7 på 800 px).

### PC-prototype v1.6.122 – kursen som himmelretning
- **Endra:** KURS på førarskjermen (og ved avspeling) og kursen på HUD-en viser himmelretning med åtte retningar –
  N, NØ, Ø, SØ, S, SV, V, NV – i staden for grader. Kvar retning dekkjer 45° (N = 338°–22°).
- **Kvifor:** eigaren ønskte himmelretning, lettare å lese for føraren enn grader.
- **Test:** omrekninga kontrollert for 0, 22, 23, 45, 90 … 359, −10 og 725°. Simulator mot SNOWMAN i Chromium:
  førarskjermen og HUD viser «N» på lanane mot nord, ingen JavaScript-feil.

### PC-prototype v1.6.121 – breiare fargestolpar, og «Tal» skjuler òg hellinga
- **Endra:** fargestolpane i teiknforklaringa for snødjupne øvst er breiare: 40 × 30 px (før 20 × 32), og 30 × 18 px
  når fargane bryt til to rader (før 16 × 18). Grensa for to rader er flytt frå 1250 til 1600 px skjermbreidd, så
  alle sju fargane får plass. Kontrollert i Chromium på 1024–1920 px: alle sju synlege. På 800 px blir tre borte, som
  før endringa.
- **Endra:** knappen «Tal» skjuler no òg hellingsfeltet (før stod det att). «Vis hellinga på førarskjermen» i
  Innst. › Kalibrering › Helling gjeld framleis åleine.
- **Kvifor:** eigaren ville ha breiare fargar som er lettare å tolke, og venta at «Tal» tok med seg hellinga.
- **Merknad:** skjermbiletet frå eigaren viste «0.8–0.8 m» for gult – to av grensene i Snøintervall er like (0,8),
  så gult er tomt. Det er innstillinga, ikkje koden.

### PC-prototype v1.6.120 – «GNSS-mottakar» i staden for «Leica»
- **Endra:** tekstar som føraren og brukaren ser: startmenyen «1 Start (GNSS-mottakar)», under fix-status
  «Mottakar / mobil / demo», satellittpanelet «Ekstern GNSS-mottakar (RTK) …», knappen «GNSS / CPOS / NTRIP-OPPSETT»,
  `LES-MEG-WINDOWS.txt` (GNSS-MOTTAKAR, USB/USB-RS232/Bluetooth), `pc/v1.6/LES-MEG.txt`, `start-snowman.sh`,
  `docs/FELTPROVE.md` og det simulatoren skriv ut. Kommentarar i `snowman_pc.py` og `driver.html` same stad.
- **Ikkje endra:** filnamnet `simuler-leica.py` (brukt i arbeidsreglar, skript og dokumentasjon), eldre versjonar
  (v1.2–v1.5) og historiske oppføringar i endringsloggen.
- **Avgjerd:** eigaren valde ordet «GNSS-mottakar» (ikkje «GPS-mottakar»). Kvifor: SNOWMAN er leverandøruavhengig
  (Leica støtta, ikkje kravd), maskinkortet er no Unicore UM981, og mottakaren brukar fire satellittsystem.
- **Test:** ingen funksjon er endra. `start_snowman.py` og `simuler-leica.py` vart kompilerte, og `driver.html`
  vart opna i Chromium utan JavaScript-feil.

### Verktøy: SJEKK-IMU.bat – roleg visning av kva mottakaren sender
- **Nytt:** `pc/SJEKK-IMU.bat` og `pc/v1.6/sjekk_imu.py`. Les porten (berre lesing, DTR/RTS av, som SNOWMAN) og skriv
  éi linje i sekundet: tal på RTCM-rammer, GGA og INSPVAXA det siste sekundet, og siste helling frå IMU-en
  (status, fram/bak, side, kurs, CRC). Manglar INSPVAXA etter 5 s, seier han kva som må skrivast i UPrecise.
  Porten blir henta frå SNOWMAN-innstillingane, eller gitt som `SJEKK-IMU.bat COM3`.
- **Kvifor:** Data Stream i UPrecise går for fort til å lese om INSPVAXA kjem.
- **Test:** mot simulatoren med og utan `--ins`: rett helling (fram/bak +14°) og rett melding når INSPVAXA manglar.
  Teljinga av RTCM-rammer gav om lag 4,8 i sekundet på opptaket frå UM981 19.11 (venta 4 MSM + baner).

### PC-prototype v1.6.119 – «Mottakaren sender helling»
- **Endra:** Innst. › Kalibrering › Helling skriv «Mottakaren sender helling: …» / «Mottakaren har ikkje sendt
  hellingsmåling» i staden for «Antenna …». På UM981 sit IMU-en på kortet, ikkje i antenna. Når ingen helling er
  komen, står det òg at UM981 treng `INSPVAXA 1`.
- **Kvifor:** eigaren spurde om IMU-en sit i kortet eller i antenna – teksten var misvisande.

### PC-prototype v1.6.118 – hellinga på førarskjermen
- **Nytt:** eige felt nede til venstre (over FART): «HELLING · IMU / REKNA / ANTENNE / AV», fram/bak og side i heile
  grader (+ = fronten opp, + = høgre side ned) og ein liten maskinfigur sett bakfrå som hallar med sidehellinga mot ei
  vatnrett strek. Feltet blir verande når «Tal» er skjult. Ingen fargeåtvaring (avgjerd).
- **Nytt:** Innst. › Kalibrering › Helling › «Vis hellinga på førarskjermen» (på som standard, lagra i UI-oppsettet).
- **Kvifor:** eigaren ønskte hellinga vist med tal og figur – kontroll av IMU-en og forteikna, og forklaring på
  hellingsrettinga av snødjupna.
- **Avgjerd:** eigaren valde «tal + liten figur» og **ingen åtvaring** for stor sidehelling.
- **Test:** simulator `--terreng --helling --ins` mot SNOWMAN i Chromium (1280 × 800 og 390 × 800): feltet viser
  «HELLING · IMU», fram/bak og side følgjer simulatoren (t.d. +7° / +13°), figuren hallar; av/på i innstillingane
  skjuler og viser feltet. Ingen JavaScript-feil.

### PC-prototype v1.6.117 – helling frå IMU-en i UM981 (INSPVAXA), lett å slå av og på
- **Nytt:** `helling.py` les Unicore `#INSPVAXA` (UM981): roll, pitch og asimut. CRC32 blir sjekka (stadfesta mot
  eksempelet i Unicore-manualen); linjer med feil blir forkasta. Brukt berre når INS-en har retta seg inn
  (INS_HIGH_VARIANCE, INS_SOLUTION_GOOD, INS_SOLUTION_FREE, INS_ALIGNMENT_COMPLETE). Asimuten blir brukt som kurs
  berre ved INS_SOLUTION_GOOD, elles kursen frå GNSS. Forteikna i Unicore (X høgre, Y fram, Z opp; roll + = høgre side
  ned, pitch + = fronten opp) er dei same som i SNOWMAN.
- **Endra:** `snowman_pc.py` sender `#INSPVAXA`-linjer frå mottakaren til hellingsmodulen (før berre `$`-linjer).
- **Endra:** Innst. › Kalibrering › Helling har no vala «IMU på (tilrådd)», «IMU av – SNOWMAN reknar hellinga frå GPS
  og terreng» og «Av». Same innstilling som før (auto/estimat/av), berre tydelegare namn. Under valet står kjelda
  («IMU (INSPVAXA)») og status for IMU-en (t.d. «rettar seg inn – køyr litt»).
- **Nytt:** `simuler-leica.py --helling --ins` sender hellinga som INSPVAXA. `test/testimu.py` (CRC, INS-status,
  forteikn, IMU av, gammal måling).
- **Retta (dokumentasjon):** UM981 skal monterast med **Y**-aksen framover (ikkje X). `INSPVAXA 1` er lagt til i
  oppsettet for UM981 (`docs/GNSS-OPPSETT-UM981-UM980.*`).
- **Kvifor:** eigaren vil ha IMU-en i bruk og kunne slå han av, slik at SNOWMAN sin eigen korreksjon blir brukt.
- **Test:** `testimu.py` ALT OK. Simulator med `--terreng --helling --ins` mot SNOWMAN: kjelde «IMU», fram/bak og
  side følgjer simulatoren (14° i bakken); «IMU av» via `/api/calibration` gav «utrekna (GNSS)», «IMU på» tilbake til
  «IMU». `testautoport`, `testsnoklynge`: ALT OK.

### PC-prototype v1.6.116 – FIX held seg når éin satellitt mistar fasen
- **Bakgrunn:** første køyretur med UM981-02 (rover) mot TH-basen, 19.11. FIX kom og gjekk: 23 skifte mellom FIX og
  FLOAT på 7 min, FIX berre 32 % av tida, sjølv med 17 satellittar heile vegen. Opptaket viste at kvar gong éin
  satellitt fekk fasebrot (tre, låg vinkel – t.d. GPS 20 i 15 s, GLONASS 37 i 45 s), tok RTKLIB med det nye, ukjende
  heiltalet i FIX-testen. Ratio fall under 3, og heile løysinga gjekk tilbake til FLOAT.
- **Endra:** `rtkmotor.py` – `MIN_LOCK = 5` (`opt.minlock`): ein satellitt må ha halde fasen i 5 epokar på rad før
  heiltalet hans er med i FIX-testen. Han er med i flytløysinga heile tida.
- **Test (avspeling av opptaka):**
  - Køyretur 19.11 (UM981, 7 min, ~20 km/t): FIX 142 → 399 av 441 (32 % → 90 %), 23 → 2 skifte. Der begge hadde FIX:
    same posisjon (≤ 2 mm). Sporet er jamt (største akselerasjon 1,8 m/s², som før).
  - R12i i ro 29.10: uendra, 225 av 227 FIX.
  - Verandaen 19.11 (skugge frå huset): framleis ingen FIX – rett, det var ingen gode data.
  - Prøvd og forkasta: ratio 2 (fleire FIX, men lågare tryggleik), kontinuerleg AR (14 %), GLONASS-AR av (0 %),
    høgare grense for fasebrot og kode/fase-forhold (ingen verknad), AR-elevasjonsmaske 25° (82 %).
  - `test/rtk/replay.py`: 108 av 115 (før 113) – første FIX kjem 5 s seinare etter oppstart. `testraim`, `testubx`,
    `testrekkjefolgje`, `testautoport`, `testsnoklynge`: ALT OK.
- **Avgjerd:** UM981-02 fungerer som rover med RTK i SNOWMAN (MSM4 + baner frå kortet). Oppsettet står i
  `docs/GNSS-OPPSETT-UM981-UM980.md`.

---

## 2026-11-16

### Dokumentasjon: oppsett av GNSS-korta UM981-02 (maskin) og UM980 (base)
- **Nytt:** `docs/GNSS-OPPSETT-UM981-UM980.docx` (steg-for-steg med avkryssing) og `docs/GNSS-OPPSETT-UM981-UM980.md`
  (kortversjon). Kopling, tryggleiksreglar, kommandoar i UPrecise, oppsett i SNOWMAN og SNOWMAN Base, feilsøking.
- **Kvifor:** korta er kjøpte og komne; eigaren skal setje dei opp sjølv utan feil.
- **Avgjerd:** basen får fast koordinat med **ellipsoidehøgd** og `CONFIG UNDULATION 0.0` før `MODE BASE`. Unicore les
  elles høgda som høgd over sin eigen geoide. NN2000 blir rekna i SNOWMAN som før.
- **Avgjerd:** begge korta sender RTCM MSM4 for GPS, GLONASS, Galileo og BeiDou kvart sekund og satellittbaner
  (1019/1020/1042/1046) kvart 10. sekund. Oppsettet blir gjort éin gong i UPrecise; SNOWMAN les berre.

---

## 2026-10-29

### PC-prototype v1.6.115 – ingen tappar frå gamle feilmålingar i snøflata i 3D
- **Bakgrunn:** felttest 29.10 – høge blå tappar i 3D ved huset. Snøflateminnet (`data/snoflate.json`) frå eigaren:
  1 636 ruter frå 29.10 låg jamt 0,68–1,28 m over terrenget (falsk «snø» frå feil antennehøgd, men utan tappar).
  63 ruter frå 28.10 (testar med Reach RS+ og falske FIX) hadde 1,6–59 m «snø». Grensa på 6 m frå v1.6.112 tok dei
  verste, men om lag 25 ruter på 1,6–6 m slapp gjennom, fleire i små klynger med like høge naboar.
- **Endra:** snøflata i 3D (`/api/surface/cells`) viser berre ruter som passar med naboane (innanfor 0,5 m av
  snittet av 8-naboane, minst 2 naboar, i tre rundar) og ligg i samanhengande område på minst 12 ruter. Eit ekte spor
  er fleire meter breitt og jamt; feilmålingar er ujamne og spreidde.
- **Test:** på fila til eigaren blir alle 63 rutene frå 28.10 fjerna; 1 080 av 1 636 frå 29.10 blir viste (resten var
  spreidde punkt frå køyring i 22–32 km/t, som 3D-visinga òg fjerna før). `test/testsnoklynge.py`: ekte spor 320/320,
  ujamn feilklynge og lita klynge fjerna. testsnoflate.py OK, simulatoren OK.
- Rutene blir ikkje sletta frå minnet – berre ikkje viste i 3D. Tøm minnet etter testar med falsk snø.

### PC-prototype v1.6.114 – feilsøkaren viser ikkje gammal FIX og snødjupne
- **Retta:** felttest 29.10 – RTK-feilsøkaren viste «status RTK FIX» og snødjupne 0,828 m tre minutt etter at
  Bluetooth-sambandet fall ut. Førarskjermen og HUD-en viste rett «INGEN DATA», men feilsøkaren brukte siste status.
  No gjeld same grense som førarskjermen (5 s utan posisjon): «NO DATA (siste: RTK FIX for 3 min sidan)», og
  snødjupna blir ikkje vist.

### PC-prototype v1.6.113 – RAIM i RTK-motoren og automatisk portval for Bluetooth
- **Bakgrunn (felttest 29.10, R12i over Bluetooth mot TH):**
  - RTK-motoren gav ingen løysing i lange periodar: «point pos error (chi-square error nv=16 vv=130.0 cs=26.1)». Den
    enkle posisjonen, som er første steg i RTK, feila kontrollen fordi éin satellitt hadde stor feil (truleg ein
    framrekna GLONASS-bane), og heile epoka vart forkasta. Opptaket 21.31 hadde 357 epokar, alle utan løysing.
  - Windows laga nye utgåande Bluetooth-portar etter brot og ny paring (COM9 → COM8 → COM4, og COM4 forsvann og kom
    att). SNOWMAN lytta på ein port som ikkje lenger var mottakaren, og porten vart opna på nytt over 100 gonger.
- **Nytt:**
  - RAIM-FDE i RTKLIB (`posopt[4]`): éin satellitt med stor feil blir kasta ut i staden for heile epoka.
    Test (`test/rtk/testraim.py`): éin satellitt +60 m i 40 epokar gir 0/40 løysingar utan RAIM og 40/40 FIX med.
  - Automatisk portval: finst ikkje vald port, eller har det ikkje kome data på to vakthund-periodar (ca. 30 s),
    lyttar SNOWMAN kort på dei andre Bluetooth-portane og byter til den som sender – rådata (RTCM) først når RTK blir
    rekna i SNOWMAN, elles NMEA. Berre lesing. Byte blir lagra, skrive i feltloggen og vist i RTK-feilsøkaren.
    Kabel/USB, simulator og `"auto_port": false` blir ikkje rørte. Test: `test/testautoport.py`.
- Testa: replay (113/115 FIX), testubx, testrekkjefolgje, testraim, testautoport og simulatoren (RTK FIX).
- **Stadfesta på opptaket frå felt 29.10** (21:31–21:35, R12i i ro, 231 epokar): utan RAIM 0 løysingar, med RAIM
  231 løysingar, av dei 225 FIX innanfor ±1 cm sidevegs og ±1,4 cm i høgd (median ratio 855).

### Retta: SNOWMAN Base v1.1.1 – oppdatering feila med sertifikatfeil på Windows
- **Feil (funne av eigaren):** «Oppdater» på kontorsida gav `CERTIFICATE_VERIFY_FAILED: Missing Authority Key
  Identifier`. Python 3.13 krev strengare sertifikat, og eit antivirus, ein brannmur eller ein proxy som les HTTPS,
  set inn rotsertifikat som ikkje oppfyller kravet – sjølv om nettlesaren godtek GitHub.
- **Retting:** Base brukar no sertifikatlageret i Windows via truststore (MIT, `base/v1.0/vendor/truststore`), same
  løysing som SNOWMAN snødjupne har brukt sidan Vêr (`pc/v1.6/nett.py`). Gjeld oppdatering, satellittbaner og AI.
  Utan truststore blir berre den strenge tilleggsregelen slått av. Sertifikatkontrollen blir aldri slått av.
  Feilmeldingane er no på norsk (`base/v1.0/nett.py`).
- **Merk:** Base 1.0.0/1.1.0 kan ikkje oppdatere seg sjølv på slike PC-ar. Last ned SNOWMAN-Base.zip i nettlesaren
  éin gong og pakk ut over den gamle mappa (`data` blir ikkje rørt).

### SNOWMAN Base v1.1.0 – mountpoint manuelt på kontorsida
- **Bakgrunn:** eigaren må kunne leggje inn mountpoint manuelt. Før kunne det berre gjerast med kommando.
- **Nytt:** fana «Mountpoints» på kontorsida. Lag, endre og slett mountpoints med kjelder i prioritert rekkjefølgje:
  relé frå annan caster (NTRIP – same felt som i SNOWMAN: caster, port, brukarnamn, passord, mountpoint), mottakar
  på USB/COM (med «Finn portar»), opplasting (passord vist éin gong), TCP-port inn og mottakar på nettet.
  «Hent mountpoints frå casteren» viser lista, men mountpointet kan òg skrivast sjølv.
- **Teke i bruk med éin gong:** Base byggjer berre det endra mountpointet på nytt; maskiner som er kopla til, blir
  kopla frå og koplar seg til på nytt. Ingen omstart.
- **Tryggleik:** passord og hash blir aldri sende til kontorsida. Kvar kjelde har fast id, så tomt passordfelt ved
  endring beheld det lagra passordet. Kontroll av alt som blir skrive inn (namn, adresser, portar, ikkje portane
  Base sjølv brukar). Avspeling av fil kan berre setjast opp frå kommandolinja.
- **API (kontornøkkel):** `GET /api/v1/mountpoints`, `POST /api/v1/mountpoint`, `POST /api/v1/mountpoint/fjern`,
  `POST /api/v1/kjeldetabell`, `GET /api/v1/serieportar`. API-versjonen er uendra (berre tillegg).
- **Testa:** 7 nye testar (30 i alt), mellom anna at NTRIP-klienten i SNOWMAN snødjupne (`pc/v1.6`) får
  korreksjonar frå eit relé lagt inn på kontorsida. Kontorsida er klikka gjennom i nettlesar.

### Retta: SNOWMAN Base startar med feilmeldingar på Windows («'d' is not recognized …»)
- **Feil (funne av eigaren):** `START-SNOWMAN-BASE.bat` hadde Linux-linjeskift (LF). Då les cmd.exe fila feil og
  prøver å køyre bitar av linjene som kommandoar. Base starta likevel, men med mange feilmeldingar. I tillegg
  stod «'py' is not recognized» når Python-startaren `py` manglar, sjølv om `python` fanst.
- **Retting:** fila har no Windows-linjeskift (CRLF). Ny `.gitattributes` gjer at alle `.bat`-filer alltid får CRLF
  (og `.sh` alltid LF). Startfila finn sjølv `py` eller `python` utan feilmelding, og seier tydeleg frå om Python
  manglar. `verktoy/lag-pakkar.py` stoppar om ei `.bat`-fil manglar CRLF, så feilen ikkje kan kome med i nedlastinga.

### Avgjerd og analyse: SNOWMAN snødjupne utan Base, reservecaster og byte av base (berre dokumentasjon)
- **Avgjerd (eigaren):** SNOWMAN snødjupne skal ikkje vere avhengig av SNOWMAN Base. Base er ei valfri tilknyting –
  ein NTRIP-caster blant fleire. Ført inn som regel i CLAUDE.md.
- **Analyse i VEGEN-VIDARE kap. 19:** kontroll av `pc/v1.6` (ingen avhengnad i dag), reglar for kontordel og deling,
  svakheit funnen (RTK blir ikkje nullstilt når basen blir bytt → mogleg falsk FIX), og konsekvensar av ein
  reservecaster i SNOWMAN.
- **Ingen kodeendring.** Eigaren vil gjere SNOWMAN Base ferdig først.

### To separate nedlastingar: SNOWMAN snødjupne og SNOWMAN Base
- **Bakgrunn:** eigaren meinte det kan bli forvirrande at begge programma kjem i same nedlasting.
- **Avgjerd:** begge programma blir verande i same repo (felles testing av samspelet), men kvar får si eiga nedlasting.
- **Nytt:** `verktoy/lag-pakkar.py` lagar `SNOWMAN-snodjupne.zip` (innhaldet i `pc/`, berre versjonsmapper som kan
  køyrast) og `SNOWMAN-Base.zip` (innhaldet i `base/`). `.github/workflows/pakkar.yml` lagar dei ved kvar push til main
  og legg dei på utgivinga «siste». Testa: utpakka Base startar, og oppdateringa i begge programma skriv berre til si
  eiga mappe i den nye mappestrukturen.
- **README:** ny boks «Last ned» øvst – kva som skal på tråkkemaskina og kva som skal på anlegget.
- **Base LES-MEG:** Windows- og NAS-installasjon frå `SNOWMAN-Base.zip`.
- **Kontordelen (eigaren):** skal liggje i SNOWMAN Base og sende ut kartgrenser, hindringar og alle innstillingar til
  maskinene, felles eller per maskin. Ført inn i VEGEN-VIDARE kap. 16 og 18.

### Dokumentasjon – SNOWMAN Base på NAS
- **Bakgrunn:** eigaren bad om at NAS står som eige val i dokumentasjonen til SNOWMAN Base.
- **Nytt i `base/v1.0/LES-MEG.md`:** kapitlet «SNOWMAN Base på NAS» – krav, kvifor mottakaren helst bør stå på ein
  Raspberry Pi ved antenna og sende inn til NAS-en (Synology DSM 7 har avgrensa støtte for USB-seriell), installasjon
  på Synology (Container Manager) og QNAP (Container Station), tilgang utanfrå med dynamisk DNS og port 2101 (som
  Norman sin base på gpsbase.dyndns.org) eller Tailscale, kopi og oppdatering.

### SNOWMAN Base v1.0 – eigen base, NTRIP-caster og anleggsserver (`base/v1.0/`)
- **Avgjerd (eigaren):** SNOWMAN skal ha eigen base som køyrer på PC, server, NAS eller Linux, med alle funksjonane
  SNOWMAN snødjupne treng, kontordelen på same maskin, enkel oppdatering, omsyn til samspelet med SNOWMAN snødjupne,
  og forslag til forbetringar i programma med innebygd AI. Ført inn som VEGEN-VIDARE kap. 18.
- **Nytt:**
  - NTRIP-caster (NTRIP 1 og 2) med innlogging, kjeldetabell og GGA frå maskinene.
  - Kjelder: USB/seriell, TCP, TCP-tenar, NTRIP-opplasting, relé (TH/CPOS) og avspeling. Reserve i prioritert
    rekkjefølgje og tillegg med satellittbaner.
  - Kontroll av baseposisjonen mot innmålt punkt (berre for eigen base, ikkje reserven), rådatalogg, BRDC-banefil.
  - API v1: hjarteslag, delte målingar (siste 12 t, berre FIX frå kalibrerte maskiner), anleggspakke med versjonar og
    tilbakerulling, forslag frå maskinene.
  - Statusside og kontorside med kart, anleggspakke, forslag, forbetringar, AI og oppdatering.
  - Forbetringsmotor (reglar, alltid på) og AI (av som standard; lokal Ollama eller Claude med eigen nøkkel, berre
    anonymisert samandrag, førehandsvising). Eksport som Markdown-oppgåveliste.
  - Oppdatering som i SNOWMAN snødjupne (git eller zip, `data/` blir aldri rørt), dagleg sjekk.
  - Installasjon: systemteneste (Linux/Raspberry Pi), Docker (NAS) og .bat (Windows).
- **Samspel:** `/api/v1/info` viser API-versjon og minste SNOWMAN-versjon (`SNOWMAN_MIN`). 23 testar, mellom anna mot
  NTRIP-klienten i `pc/v1.6` (NTRIP 1, 2 og auto, kjeldetabell, feil passord, ukjent mountpoint, GGA). Regel i
  CLAUDE.md: endringar i casteren eller API-et skal testast mot `pc/v1.6`.
- **Ingen endring i SNOWMAN snødjupne.**

### PC-prototype v1.6.112 – ingen høge «tappar» i 3D-terrenget

- **Retta:** Høge spisse tappar i 3D-terrenget (sett på ekte data 28.10, «SNØFLATE 66 m²»). Kvar tapp var ei einsleg
  rute i snøflateminnet med feil overflate, t.d. målt før geoide/kalibrering var på plass eller under eit FLOAT-hopp.
  Snøflata i 3D løfta det eine punktet, og det vart ei kjegle.
- **Endra:** Snøflateminnet lagrar og brukar berre rimelege snølag: overflate − glatta terreng mellom −1,5 og 6 m.
  Gamle feilmålingar i `data/snoflate.json` blir hoppa over (også i estimatet framfor maskina).
- **Endra:** 3D-visinga fjernar lagra punkt med færre enn 2 snønaboar, og punkt som skil seg meir enn 0,5 m frå
  snittet av naboane. Snødjupne under −0,5 m eller over 6 m blir aldri lagd på som snøflate.
- **Test:** 15 ruter lagde 30–40 m for høgt og 15 ruter 1,2 m for høgt i testdata – ingen tappar i 3D.

## 2026-10-28

### PC-prototype v1.6.111 – fargar mot måldjupne i trasé, endring sidan førre preparering i 3D

- **Nytt (eigaren):** Fargar mot måldjupna. Inne i ein trasé med måldjupne blir sporet farga mot målet:
  mørk raud = meir enn 2 × toleranse under, oransje = under, grøn = på mål (± toleranse), lyseblå = over,
  blå = meir enn 2 × toleranse over. Toleransen er den same som i Målprofil (standard 0,10 m).
  Teiknforklaringa byter til «Mot mål x,xx m · trasénamn» når maskina køyrer inn i traseen, og tilbake når ho køyrer ut.
  Lagra snøflate i 3D blir farga mot målet til traseen ruta ligg i. Innst. › Kart: «FARGAR MOT MÅLDJUPNE I TRASÉ».
- **Nytt:** Snøflate-fargar i 3D: «SNØDJUPNE» eller «ENDRING SIDAN FØRRE PREP.». Endringa er overflata no minus
  overflata ved førre preparering (snøflateminnet): raudt = skore ned, blått = fylt på, grått = ± 5 cm,
  kvitt = første køyring. Fargane blir oppdaterte kvart 8. sekund medan ein køyrer.
- **Endra:** `GET /api/surface/cells` gir òg førre overflate per rute.
- **Avgjerd:** Måldjupna blir lagd inn per trasé (feltet «Måldjupne snø» når traseen blir teikna eller endra),
  ikkje som ei felles innstilling for heile anlegget.

### PC-prototype v1.6.110 – snøflate i 3D, full fresbreidd i snøflateminnet, høgare fargestolpar

- **Nytt (eigaren):** Snøflate i 3D. Der maskina har køyrt, blir snøoverflata vist som eiga høgd oppå barmarka
  (barmark + målt snødjupne midt under maskina, lagd med sidehellinga til det glatta terrenget over fresbreidda).
  Groper og bekkefar som er fylte blir jamne i biletet, og kanten av sporet blir ein synleg vegg som viser kor tjukt
  laget er. Maskina står no på snøen, ikkje på barmarka. Lagra overflate frå tidlegare køyring blir henta frå
  snøflateminnet når utsnittet blir lasta (ny `GET /api/surface/cells`). Innst. › Kart: «SNØFLATE I 3D: PÅ/AV».
  Infolinja i 3D viser «SNØFLATE n m²», merka DEMO/SIMULERT når det gjeld.
- **Endra:** Snøflateminnet lagrar heile fresbreidda (ruter kvar meter på tvers), ikkje berre ruta under antenna.
  Utan kurs (maskina står) blir berre midtruta lagra. Dette gjer òg estimatet framfor maskina betre.
- **Endra (eigaren):** Fargestolpane i teiknforklaringa er høgare og breiare (20 × 32 px), lettare å sjå.
- **Kvifor:** Før vart snødjupna berre måla som farge på barmarka, så ein såg ikkje at terrenget var utjamna etter
  trakking (analyse 28.10). Neste steg: endring sidan førre preparering og høgdeoverdriving (v1.6.111).

### PC-prototype v1.6.109 – teiknforklaring i topplinja, snødjupna står fast

- **Endra (eigaren):** Teiknforklaringa for snødjupne er flytta frå kartet (oppe til venstre) til topplinja over
  kartet, til høgre for SNØDJUPNE (MIDT). Ho står på éi rad og bryt til to rader på smalare skjermar.
  Under 700 px breidd blir ho skjult. Demo er framleis merka i tittelen.
- **Endra (eigaren):** Teksten under snødjupna (t.d. «Terreng: dtm1_… · 1 m», mål, status) står no inne i feltet,
  ikkje under det oppå kartet. Er han for lang, blir han kutta med «…».
- **Endra (eigaren):** Knappen «Snødjupne» skjuler ikkje lenger SNØDJUPNE (MIDT). Han slår berre av fargane på
  kartet og teiknforklaringa.
- **Avgjerd:** SNØDJUPNE (MIDT) skal alltid vere synleg i førarvisinga.

### PC-prototype v1.6.108 – knapperada hoppa opp midt på skjermen

- **Retta:** Når ein trykte på kartet i førarvisinga (og horisont), kunne heile flata rulle om lag 130–170 px opp:
  knapperada kom midt på skjermen, kartet heldt fram under, og teiknforklaringa vart kutta øvst (sett på Windows 10, 28.10).
- **Kvifor:** Kartet er større enn skjermen i 3D-visingane. Når kartet fekk fokus ved trykk, rulla nettlesaren
  `#app` for å vise det, sjølv med `overflow: hidden`. Stadfesta i Chromium: fokus på kartet gav `scrollTop` 133.
- **Endra:** `html`, `body` og `#app` har no `overflow: clip` (kan ikkje rullast i det heile), og ein vakt set
  rullinga tilbake til 0 om noko likevel rullar. Ingen endring i grensesnittet elles.

### PC-prototype v1.6.107 – fix-and-hold og 3 FIX på rad (første ekte FIX med Trimble R12i)
- **Bakgrunn (felttest 28.10 kl. 22–23, lånt Trimble R12i):** R12i i basemodus sende RTCM 3 legacy (1004/1012) over
  Bluetooth, og SNOWMAN rekna RTK mot TH. Etter at R12i vart flytta til open himmel, kom **dei første ekte RTK FIX
  rekna i SNOWMAN**, alle innanfor 1–2 cm av kvarandre. Men FIX fall ofte tilbake til FLOAT (51 % FIX i ro).
  - «3.3 (MSM)» på R12i gir MSM3 (1073/1083/…), som RTKLIB ikkje støttar. «3 (legacy)» fungerer.
  - Med delvis skjerma sikt hadde R12i fasebrot kvart sekund på R04, R11, R20 og G20.
- **Endra:** fix-and-hold (RTKLIB modear 3). Validert FIX blir halden fast som tilleggsmåling.
- **Nytt:** FIX blir først meldt etter 3 FIX på rad frå RTKLIB (`FIX_RUN`). Før det blir epoka meldt som FLOAT. Talet
  står i `fix_wait`.
- **Avgjerd:** «minste låstid» (minlock 5/10) gav fleire FIX (63–95 %), men òg **falske FIX på 33–79 cm** like etter at
  antenna stod i ro. Den blir ikkje teken i bruk.
- **Resultat på opptaket med R12i (i ro, 197 epokar):**
  - v1.6.106: 51 % FIX, éin FIX 7,7 cm feil
  - fix-and-hold: 69 % FIX, same avviket
  - fix-and-hold og 3 på rad (v1.6.107): **61 % FIX, største avvik 2,3 cm, ingen over 5 cm**
- **Testa:** `replay.py` 113/115 FIX (dei to første fell bort med kravet om 3 på rad), `testrekkjefolgje.py` ALT OK,
  `testubx.py` ALT OK, `rtksjekk.py` OK. Reach RS+-opptaket (15 min): framleis 0 FIX og ingen falske.

### PC-prototype v1.6.106 – GLONASS: banene blir rekna fram i tid, og autokalibrering mellom mottakarmerke
- **Bakgrunn:** opptaket frå 28.10 kl. 19:43 (Reach RS+, 5 min) og banefila frå SNOWMAN-PC-en vart spela av med
  `spel_opptak.py`.
  1. **GLONASS-baner:** BKG oppdaterte fila ofte (sist 19:40), men dei nyaste GLONASS-banene i ho var frå 18:15 UTC, altså
     35–60 min gamle. RTKLIB godtek berre ±30 min, så GLONASS fall ut («GLONASS 0/6»).
  2. **Falske FIX:** med GLONASS-heiltal av (glomodear 0) var GLONASS-fasen likevel med i flytløysinga, med ein ukjend
     skilnad mellom Trimble (TH) og u-blox (Reach) på 6–19 cm i dobbeldifferansane («large residual» kvar epoke).
     Opptaket gav 26 RTK FIX, og **alle 26 var 1–2 m feil**. Det er farleg: ein falsk FIX gir feil snødjupn.
- **Nytt:** `extend_glonass` reknar den nyaste GLONASS-banen for kvar satellitt fram til +15, 30 … 90 min (integrert
  med RTKLIB `geph2pos`, ny posisjon, fart og klokke). Målt mot ekte baner i fila: banefeil 1–3 m etter 30 min, 2–12 m
  etter 60 min og 8–38 m etter 90 min. I RTK blir feilen om lag banefeil × basestand / 20 000 km: under 1 mm ved 0,5 km
  og om lag 1 cm ved 5 km. Klokkefeilen fell bort i dobbeldifferansen. Framrekna baner tek plassen til baner som er
  meir enn 2 t eldre enn den nyaste. Kontroll: posisjon frå framrekna bane mot direkte integrasjon gir 2 mm avvik.
  Feilsøkaren viser kor mange baner som er rekna fram.
- **Endra:** GLONASS-heiltal med autokalibrering (glomodear 2). RTKLIB estimerer skilnaden mellom mottakarmerka.
- **Resultat på opptaket (300 epokar):**
  - v1.6.104: 0 FIX, 60 FLOAT, 240 INGA
  - v1.6.105 (SNR-maske): 26 FIX (alle falske), 274 FLOAT, 0 INGA
  - v1.6.106: 0 FIX, 300 FLOAT, 0 INGA, og ingen falske FIX
  - Med ratio-grense 2 i staden for 3 kom 13 FIX innanfor 0,6 cm av kvarandre, så rett FIX ser ut til å kome med
    lengre tid. Grensa blir verande 3 for tryggleik.
- **Lærdom:** ein L1-mottakar (Reach RS+) med 4–6 sterke GPS-satellittar treng lang tid til sikker FIX. Ein
  L1/L2-mottakar (Zenith35, ZED-F9P) er vegen til rask og sikker FIX i maskina.
- **Testa:** `replay.py` 115/115 FIX, `testrekkjefolgje.py` ALT OK, `testubx.py` ALT OK, `rtksjekk.py` OK, og
  felt-opptaket som over.

### PC-prototype v1.6.105 – SNR-maske 35 dBHz for roveren
- **Bakgrunn (opptak 28.10 kl. 19:43, Reach RS+ over Bluetooth, 1 Hz, 4 min):** 279 av 336 epokar gav ingen løysing,
  og feilmeldinga var «large residual (sat=29-31 L1 v=14.990)». Analyse av opptaket per satellitt:
  - Sterke satellittar (37–51 dBHz) hadde kode minus fase med spreiing 0,2 m og samanhengande fase.
  - Svake satellittar (G04, G11, G26, G31, R01, R02, R11: 24–29 dBHz) hadde 2–6 m kodestøy, fase berre i delar av
    tida og hopp på 10–60 syklusar. Dei kom med i utrekninga (elevasjonsmaske 15°) og øydela heile løysinga.
- **Endra:** RTK-motoren brukar ei SNR-maske på 35 dBHz for roveren (L1, alle elevasjonar), same som Emlid tilrår.
  Masken blir berre slått på når mottakaren rapporterer SNR. Elles (SNR 0) ville RTKLIB kaste alle satellittar.
- **Funne òg:** banefila hos BKG vart endra 19:40, altså oftare enn kvar time. Likevel viste feilsøkaren «GLONASS 0/6»
  kl. 19:47. Det blir undersøkt med banefila frå felt.
- **Testa:** RTKLIB-testdata utan SNR: uendra (`replay.py` 115/115 FIX, `testrekkjefolgje.py` ALT OK). Same data med
  SNR 40 dBHz: 114 FIX (maska aktiv, ingen satellittar fell bort). Med SNR 25 dBHz: 0 løysingar (alle under maska).
- **Ikkje testa:** opptaket frå felt gjennom motoren. Det krev banefila frå SNOWMAN-PC-en (data/brdc).

### PC-prototype v1.6.104 – opptak av rådata til feilsøking
- **Bakgrunn (felttest 28.10, Reach RS+ over Bluetooth, 1 Hz):** banene er i orden (GPS 9/9, GLONASS 6/6), og
  SNOWMAN har rekna 14 RTK FIX. Men ratio ligg mest på 1–2, og om lag kvar andre epoke gir «INGA» utan feilmelding frå
  RTKLIB. I RTKLIB skjer det når færre enn 4 satellittar er gyldige på L1 etter filteret (`sol.ns < 4`), typisk når
  fasen blir nullstilt (fasebrot/låsetid) for mange satellittar. Det kan ikkje avgjerast utan dataa.
- **Nytt:** opptak av rådata. `POST /api/opptak {"sek": 300}` lagrar alt frå mottakaren og casteren, med tid, i
  `data/opptak/opptak-….bin` (10–3600 s). `GET /api/opptak` viser status, og `GET /api/opptak.zip` gir opptaket og
  `status.json` (versjon, motor, RTCM, banefil, oppsett utan passord og brukarnamn).
- **Nytt:** `test/rtk/spel_opptak.py` spelar av eit opptak gjennom RTK-motoren i same rekkjefølgje som i felt.
  `--detalj` viser kvar epoke.
- **Testa:** heile SNOWMAN med falsk mottakar (usortert 1002) og falsk caster: opptak i 40 s (120 mottakar- og 113
  basebitar), nedlasting av zip-fila (inga passord eller brukarnamn i status.json), og avspeling med
  `spel_opptak.py`: 107 RTK FIX av 120.

### PC-prototype v1.6.103 – feilmeldinga frå RTK-motoren er no den nyaste
- **Bakgrunn (felttest 28.10):** feilsøkaren viste «point pos err» frå 18:09 (GPS-tid) over 20 minutt seinare, då
  banene var i orden att (GPS 9/9, GLONASS 6/6). Første RTK FIX rekna i SNOWMAN frå Emlid RS+: 12 epokar.
- **Retta:** feilbufferen i RTKLIB vart aldri nullstilt. Han vart full, og SNOWMAN las dei eldste meldingane. I tillegg
  gir `errbuf[i]` i pyrtklib heile strengen frå posisjon i, ikkje eitt teikn, så meldinga vart kutta («no common
  satell», «point pos err»). No blir bufferen nullstilt før kvar utrekning, og heile meldinga for epoka blir lesen.
- **Testa:** utan base og banar viser meldinga tida til siste epoke (00:59:30) og ikkje første (00:01:00), og ho er
  heil («point pos error (lack of valid sats ns=5)»). `replay.py` 115/115 FIX, `testrekkjefolgje.py` ALT OK.

### PC-prototype v1.6.102 – banefila blir sjekka kvart 2. min når GLONASS-banene er gamle
- **Bakgrunn (felttest 28.10, Reach RS+):** etter omstart med ny banefil viste feilsøkaren «GLONASS 5/5» og 11
  satellittar i løysinga. 17 minutt seinare var det «GLONASS 0/6» og berre 7 GPS att, og FLOAT med ratio 1,0–1,2.
  Mistanken frå v1.6.101 er stadfesta: banene går ut på dato. v1.6.101 sjekka berre kvar time om dei var gamle, så
  «kvart 10. min» slo ikkje inn.
- **Endra:** SNOWMAN sjekkar kvart minutt om felles GPS- eller GLONASS-satellittar manglar gyldig bane. I så fall spør
  han BKG kvart 2. minutt om fila er endra (HEAD: Last-Modified og storleik), og lastar ho berre ned når ho er ny. Det
  brukar lite mobildata. Elles: kvar time som før.
- **Nytt:** feilsøkaren viser når fila hos BKG sist vart endra, og når SNOWMAN sist sjekka. Det viser kor ofte
  kjelda faktisk blir oppdatert.
- **Retta (test):** `testrekkjefolgje.py` flyttar fasen nær kodeavstanden før 1002-kodinga. RTKLIB sin 1002-kodar flaut
  over med RINEX-testdataa og gav berre FLOAT. No: 114/120 RTK FIX med berre L1 (GPS), både usortert og sortert. Same
  resultat som 1077 med berre L1. Motoren kan altså gi FIX med L1-mottakar.
- **Råd frå felttesten:** set Reach til 1 Hz, så rover- og baseepokane kjem frå same sekund (TH sender 1 Hz). Varig
  løysing for banene: TH sender 1019/1020.
- **Testa:** fetch_brdc mot ein lokal falsk tenar: første henting lastar ned, uendra fil blir ikkje lasta ned att, ny
  fil hos kjelda blir lasta ned, og cache innanfor max_age blir brukt. `replay.py` 115/115 FIX, `testrekkjefolgje.py`
  ALT OK, `rtksjekk.py` OK. SNOWMAN startar og motoren blir «klar».

### PC-prototype v1.6.101 – feilsøkaren viser felles satellittar og gamle baner
- **Bakgrunn (felttest 28.10, Emlid Reach RS+ over Bluetooth, fri sikt):** RTK rekna i SNOWMAN stod i FLOAT med berre
  6 satellittar i over 20 minutt. Mot TH (GPS + GLONASS) skulle det vore 10–16. Mistanke: GLONASS blir ikkje brukt.
  Verken TH eller Reach sender baner (1019/1020), så banene kjem frå BRDC-fila. GLONASS-baner gjeld berre ±30 min i
  RTKLIB (GPS ±2 t), og fila vart berre henta kvar time.
- **Nytt:** motoren reknar kvart 5. s ut kor mange satellittar kvart system har hos roveren, hos basen, felles, og
  felles med gyldig bane (same grenser som RTKLIB). Feilsøkaren viser det i det nye steget «Felles satellittar i
  utrekninga», t.d. «GPS 8/8 · GLONASS 0/6», og seier ifrå når felles satellittar manglar gyldig bane.
- **Endra:** manglar felles GPS- eller GLONASS-satellittar gyldig bane, blir BRDC-fila henta kvart 10. min i staden for
  kvar time.
- **Ikkje løyst endå:** om BKG oppdaterer fila oftare enn kvar time. Varig løysing er baner i ein straum (1019/1020
  frå mottakar eller base, eller eit eige banemountpoint).
- **Testa:** `_satdiag` mot GLONASS-banefila i RTKLIB-testdataa (`brdc0910.09g`): same tid gir 2/2, to døgn seinare
  0/2. Heile SNOWMAN med falsk mottakar (usortert 1002, utan NMEA): steget viser «8 brukbare · GPS 8/8» og RTK FLOAT.
  `replay.py` 115/115 FIX og `rtksjekk.py` sin sjølvtest (ny: GLONASS 0/6) OK.

### PC-prototype v1.6.100 – RTK-motoren sorterer observasjonane (Emlid Reach RS+)
- **Bakgrunn (felttest 27.–28.10, Emlid Reach RS+):** Reach i basemodus sende rådata (1002 + 1010 + 1006, i tillegg
  1107/1117/1127) over USB. SNOWMAN tok imot både rådata (674 epokar) og basedata frå TH (135 epokar), men motoren
  rekna ingen løysing i det heile. RTKLIB sa «no common satellite».
- **Retta:** RTKLIB (rtkpos/selsat) krev at rover- og baseobservasjonane kvar for seg er sorterte etter
  satellittnummer. Avkodaren legg satellittane inn i den rekkjefølgja meldingane kjem. Sender mottakaren fleire
  meldingar per epoke, blir lista usortert, og felles satellittar blir ikkje funne. Motoren sorterer no begge listene
  før kvar utrekning. Med éi melding per epoke (1004/1012, 1077, UBX RAWX) har det gått bra før, difor har feilen
  ikkje vist seg.
- **Nytt (feilsøkaren):**
  - Når rådata og basedata kjem fram, men motoren ikkje reknar noko, viser steget «RTK FIX» feilmeldinga frå RTKLIB
    (t.d. «no common satellite», «point pos error») med råd. Før stod det berre «Status NO DATA».
  - Sender mottakaren berre rådata (ingen GGA) i «I SNOWMAN», er GGA-steget «ventar» i staden for feil: posisjonen
    kjem frå motoren. Mange mottakarar ber berre éin straum på Bluetooth (Reach RS+ gjer det).
  - Råd-teksten nemner 1002/1010 (berre L1, t.d. Emlid RS+) og at posisjonsutgangen kan slåast av.
- **Lærdom frå felttesten (Emlid Reach RS+, berre L1):**
  - Bluetooth på RS+ ber berre éin utgåande straum. Med både NMEA og RTCM ut kom berre NMEA fram.
  - USB krev Zadig-driveren USB Serial (CDC) på Windows. Vel berre eininga «Reach+» i Zadig. Bytte av driver på
    PC-en si eiga Bluetooth/Wi-Fi-brikke slo ut Wi-Fi og Bluetooth (retta med `pnputil /delete-driver` og omstart).
  - Med «I mottakaren – han hentar korreksjonane sjølv» og NTRIP i Reach (over Wi-Fi) fekk SNOWMAN RTK FLOAT over USB.
    Det krev internett i mottakaren og er ikkje vegen vidare.
  - Reach si basestasjonsutgang må aldri stå på NTRIP mot casteren: då prøver han å sende inn på mountpointen til
    basen (TH).
- **Testa:**
  - `test/rtk/testrekkjefolgje.py` (ny): roveren som 1002 i to meldingar per epoke (høge satellittnummer først) gir
    nøyaktig same resultat som sortert (115/120 FLOAT, L1 åleine mot desse testdataa). Utan rettinga: 6 FIX/108 FLOAT
    og anna resultat enn sortert.
  - Heile SNOWMAN: falsk mottakar over TCP med usortert 1002 og **utan NMEA**, og falsk caster: «RTK FLOAT» rekna i
    SNOWMAN (115 epokar).
  - `replay.py` (1077): 115/115 FIX som før. `testubx.py`: ALT OK. `rtksjekk.py` sin sjølvtest (ny: felttilstanden
    28.10.): OK.
- **Ikkje testa:** ekte Reach RS+ med rettinga (blir gjort i felt), FIX med L1-mottakar.

## 2026-10-22

### PC-prototype v1.6.99 – RTK-motoren les u-blox UBX (RXM-RAWX og RXM-SFRBX)
- **Bakgrunn:** roveren i planen for eigen base er ein ZED-F9P. Som rover sender han rådata som UBX RXM-RAWX og banene
  som RXM-SFRBX. Motoren las berre RTCM 3. Eigaren sette fire krav før UBX kunne reknast som ferdig:
  1. Demuxen skal tole ufullstendige rammer over fleire USB-lesingar utan å miste synkroniseringa.
  2. `raw_t` og `rtcm_t` skal gi observasjonar og baner som motoren kan bruke.
  3. Rådata frå rover og base skal tidsjusterast rett.
  4. SFRBX-banene skal faktisk kome inn i den felles nav-strukturen.
- **Nytt:** demuxen kjenner att UBX-rammer (B5 62, lengd, Fletcher-kontrollsum) i tillegg til RTCM 3 (CRC-24Q). Tekst
  (NMEA) går vidare som før.
  - Ei ramme som ikkje er heil, ventar i bufferen til neste lesing.
  - Ein rammestart med feil kontrollsum blir rekna som tekst éin byte om gongen, så neste ekte ramme blir funnen utan
    at noko går tapt.
  - Lengste UBX-ramme er 8 192 byte. Lengre «lengd» blir rekna som falsk rammestart.
- **Nytt:** UBX-rammene går til ein eigen `raw_t`-avkodar (RTKLIB `input_ubx`). RAWX-epokar går inn i same utrekning
  som RTCM-epokar. Banene frå SFRBX (og frå 1019/1020 frå roveren) blir kopierte til den felles nav-strukturen:
  GPS/Galileo/BeiDou i `eph`, Galileo F/NAV i andre halvdel og GLONASS i `geph`.
- **Retta (funne under testen):** GPS-banene har veke modulo 1024, både i SFRBX og i RTCM 1019. RTKLIB vel veka ut
  frå PC-klokka og justerer 1019 i tillegg ± 1 veke mot referansetida. Med feil klokke (eller gamle opptak) fekk
  banene 1023–1024 veker feil, og det vart ingen løysing.
  - Den eksisterande RTCM-testen skjulte dette ved å filtrere bort 1019.
  - Ein bane med toe meir enn ei halv veke frå GNSS-tida blir no flytta heile veker til rett periode. Det gjeld baner
    frå base, rover og SFRBX, og òg baner som kom før tida var kjend.
- **Nytt:** RAWX har full GPS-veke. Avvik PC-klokka meir enn 60 s frå GPS-tida, blir RTKLIB si klokke (`timeset`) og
  referansetida til basestraumen (RTCM har berre tid i veka) retta etter mottakaren. Feilsøkaren åtvarar då om at
  PC-klokka er feil.
- **Nytt:** alderen på basedataa (tid rover − tid base) blir vist (`tdiff`). Basedata eldre enn 30 s blir ikkje
  brukte (same grense som RTKLIB). Er avviket over ein time, seier feilsøkaren at klokka eller veka er feil.
- **Endra:** hjelpetekstane i feilsøkaren, i `rtk_hint` og på NTRIP-sida nemner UBX RAWX/SFRBX og innstillinga av
  ZED-F9P. Innstillinga gjerast éin gong i u-center og blir lagra i mottakaren, sidan SNOWMAN ikkje sender kommandoar.
- **Testa** (`test/rtk/testubx.py`, `lagubx.py`, `e2e_ubx.py`). Testdataa er RTKLIB 0759/3040 med roveren koda som
  RAWX og banene som GPS LNAV-underrammer i SFRBX. Kodinga er kontrollert med RTKLIB `decode_frame`.
  1. **Demux:** 324/324 rammer, NMEA heil og tom buffer, med bitar på 1 byte, tilfeldige 1–700 byte, 64 byte og alt i
     éin. Straumen starta midt i ei ramme og hadde ei øydelagd ramme.
  2. **UBX mot RTCM:** RTCM-rover 115/115 FIX og UBX-rover 115/115 FIX. Største posisjonsavvik i dei 115 felles
     epokane var 1 mm.
  3. **Tid:**
     - Same epoke gir alder 0. Løysingstida er roverepoka.
     - Base éi epoke seint gir alder 30 s, og eldre data blir ikkje brukte.
     - Med PC-klokka 21 år frå dataa og utan `ref_time` blir klokka retta, og resultatet er 113/113 FIX.
  4. **SFRBX → nav:** utan 1019 frå basen og utan BRDC-fil kom 28/28 baner fram, og dei var like RINEX felt for felt.
     113/113 FIX. Baner som kom før første RAWX, fekk veka retta (28) og gav 113/113 FIX.
  - **Heile SNOWMAN:** falsk F9P over TCP i USB-bitar og falsk caster utan 1019 gav «RTK FIX», rekna i SNOWMAN frå
    UBX RAWX. Feilsøkaren åtvara om PC-klokka.
  - `replay.py` (RTCM) gav som før 115/115 FIX. Simulatoren gav RTK FIX. Ingen JS-feil på NTRIP-sida, i feilsøkaren
    eller på førarskjermen.
- **Ikkje testa:**
  - ekte ZED-F9P
  - Galileo, BeiDou og GLONASS frå SFRBX (testdataa har berre GPS)
  - rover på 5–10 Hz mot base på 1 Hz (testdataa har 30 s mellom epokane)
- **Avgrensing:** med RTCM-rover og feil PC-klokke finst det ingen full GPS-veke å rette etter. Då må klokka på PC-en
  vere rett, og feilsøkaren seier ifrå.

### Dokumentasjon – lisens: tre opne avgjerder lagra til seinare
- **Avgjerd (eigaren):** lisensspørsmåla blir vurderte seinare. VEGEN-VIDARE kap. 17 er merkt «utsett», og dei tre
  opne punkta (lisensmodell, lisensteneste, når repoet blir privat) står som tabell med status «ventar på eigaren».

### Dokumentasjon – kontor og maskin, og lisens per maskin (ingen kode)
- **Avgjerd (eigaren):** SNOWMAN skal skilje mellom kontor og maskin. Kontoret legg inn og plottar detaljar i kart og
  3D, og publiserer oppdateringar ut til maskinparken. Ført inn som VEGEN-VIDARE kap. 16 og i vegplanen (v1.7–v1.9).
- **Analyse (ikkje bestemt):** korleis hindre at éin lisens blir brukt på fleire maskiner – VEGEN-VIDARE kap. 17.
  Tiltak i lag: aktivering med signert lisensfil bunden til maskin-ID, offline-frist, lisensplassar på serveren,
  GNSS-boksen som nøkkel, lisens-ID i alle data, avtale og pris. Merknad: repoet er offentleg og bør gjerast privat,
  og kundane bør få bygd versjon, før sal. Tryggleiksfunksjonar blir aldri låste av lisensen.

### Dokumentasjon – varsling av feilkodar frå CAN (ingen kode)
- **Bakgrunn:** eigaren spurde om SNOWMAN kan varsle om feilkodar når han seinare blir kopla til CAN-bussen.
- **Avgjerd (eigaren):** feilkodar og varsling skal med i CAN-planen og i vegplanen.
- **Nytt i `docs/PB600-CAN.md`:** kap. 8b – aktive feilkodar (J1939 DM1: SPN/FMI/OC og lampestatus), eigne
  grenseverdiar (kjølevatn, oljetrykk, drivstoff, AdBlue, partikkelfilter), servicepåminning frå driftstimar, kvar
  varsla havnar (skjerm/HUD, feltlogg, rapport, driftsleiar), og avgrensingar: lagra feil (DM2) kan ikkje hentast fordi
  SNOWMAN aldri sender; PistenBully sine eigne kodar og Cummins-tekstar må skaffast. Opne punkt 16–18.
- **Endra i `docs/VEGEN-VIDARE.md`:** kap. 12 har fått avsnitt om feilkodar og varsling; vegplanen nemner feilkodar
  under CAN-bus.

## 2026-10-11

### PC-prototype v1.6.98 – HUD: tydelegare varsel om hindringar på frontruta
- **Bakgrunn:** eigaren spurde om varsel om objekt som er lagde inn, kjem på HUD-en, og om skrift og fargar passar til
  refleks frå mobil på frontruta.
  - Varselet fanst: hindringar i køyrebana blir varsla frå 10 m før skjeret, og blinkar under 3 m. Forbodne område blir
    òg varsla.
  - Gjennomgang på mobil i liggjande format viste tre feil.
- **Retta:**
  1. Varselet var raudt, same farge som snødjupna når ho er «UNDER MÅL». Dei var lette å forveksle, og raudt er den
     svakaste fargen i refleksen.
  2. Lange namn vart kutta i kanten, så avstanden (eller «STOPP!») kunne forsvinne.
  3. Varselet låg oppå linja «SNØDJUPNE · MÅL …».
- **Endra:**
  - Varselet står no med lys gul tekst i tjukk raud ramme på svart, som skil seg frå alt anna. Gult er den sterkaste
    fargen i refleksen. I nattmodus er teksten rav.
  - Avstanden («6 m» / «STOPP!») står alltid i full storleik. Berre namnet blir minka når det er langt.
  - Linja «SNØDJUPNE · MÅL» blir gøymd medan varselet står.
  - Minste skrift på HUD (forklaringane i sidefelta og «framfor») er auka frå 2,4–2,6 til 3 % av skjermhøgda.
- **Testa** i Chromium på mobilstorleik (844 × 390, liggjande), dag og natt: kort namn, langt namn med «STOPP!»,
  varselet fell innanfor skjermen og overlappar ikkje anna.

### PC-prototype v1.6.97 – statusteksten under snødjupna er lesbar
- **Retta:** teksten under SNØDJUPNE (t.d. «IKKJE MÅLT», «IKKJE MÅLT – KREV RTK FIX») var liten gul skrift som låg
  utanfor boksen, rett oppå det lyse kartet og snøen. Han var vanskeleg å lese (meldt av eigaren med skjermbilete).
- **Endra:** teksten står no i eit mørkt merke med gul kant, på eiga linje under talet, med 13 px skrift (10 px på
  smal skjerm). Merket ligg over kartet, og er gøymt når teksten er tom. Målt snødjupne får same merke i lys gråblå.
- **Testa** i Chromium på PC-breidd (1280 px) og mobilbreidd (420 px): merket står på eiga linje og er lesbart.

### PC-prototype v1.6.96 – mobil-GPS kan slåast av
- **Retta:** knappen «START MOBIL-GPS (TEST)» kunne berre slå mobil-GPS på. Det fanst ingen måte å slå han av
  utan å starte SNOWMAN på nytt (meldt av eigaren med skjermbilete av GNSS-panelet).
- **Endra:** knappen i GNSS-panelet og i Innst. › Kart er no ein av/på-knapp: «START MOBIL-GPS (TEST)» ↔
  «STOPP MOBIL-GPS (TEST)».
  - Når han blir slått av, sluttar SNOWMAN å følgje mobilposisjonen. Statusen går tilbake til GNSS AV / Ingen, og
    seine posisjonar frå nettlesaren blir ikkje brukte.
  - Slått av for hand blir han ikkje starta automatisk att ved «Start prep».
  - GNSS-panelet blir ikkje lenger lukka når ein trykkjer på knappen, så ein ser at statusen endrar seg.
- **Testa** i Chromium med simulert mobilposisjon: på → «MOBIL GPS / Mobil», av → «GNSS AV / Ingen», på igjen
  fungerer. Ingen JavaScript-feil.

### PC-prototype v1.6.95 – høgda alltid via geoiden, og eigen LiDAR i terrengmodellen
- **Avgjerd (eigaren):** «Det skal berre vere geoide, ikkje ellipsoide.» Og: Kartverket-modellen er ein modell –
  eigen LiDAR som ein har samla inn sjølv, må også kunne brukast i modellen.
- **Retta (alvorleg):** RTK-motoren i SNOWMAN (v1.6.91) gir ellipsoidisk høgd med geoideseparasjon 0. Med høgdevalet
  «Høgd over havet (NN2000) frå mottakaren», som var standard, vart ellipsoidehøgda tolka som NN2000. Det gir om lag
  45 m feil høgd, og det vart ikkje alltid fanga som FEIL, sidan maskina då ligg *over* terrenget.
- **Endra:** høgdevalet i Kalibrering er fjerna. SNOWMAN reknar no alltid
  NN2000 = (høgd + geoideseparasjon i GGA) − N frå Kartverket-modellen (HREF2018B) der maskina er.
  Det er rett både for RTK rekna i SNOWMAN (ellipsoidisk, separasjon 0) og for mottakarar som sender høgd over sin
  eigen geoide med separasjonen ved sida. Utanfor geoidemodellen blir snødjupna ikkje vist (GEOIDEHØGD MANGLAR).
  - Gamle oppsett (`nn2000`/`ellipsoid`) blir gjorde om til `geoide`. Kalibreringa viser ei åtvaring om å kontrollere
    høgdekorreksjonen til ho er lagra på nytt. Oppstartsblokka i feltloggen seier det same.
  - Lokale avvik mellom modellen og terrenget blir framleis tekne med høgdekorreksjonen (JUSTER HØGDEKORREKSJON mot
    kjent punkt eller eigen LiDAR).
- **Nytt:** eigen LiDAR inn i terrengbiblioteket (`punktsky.py`). Det var planlagt til v1.7 og er no flytta fram.
  - Formata er LAS (lese direkte, minnekartlagt), LAZ og XYZ/CSV/TXT. LAZ blir lese med laspy (BSD-2) + lazrs (MIT),
    som blir installerte med pip første gong ei LAZ-fil blir opna, som pyrtklib. Dei står ikkje i requirements.txt.
  - Bakkepunkt (klasse 2) blir snittet i kvar rute. Utan klassifisering blir snittet av punkta mindre enn 0,4 m over
    lågaste punkt i ruta brukt. Lågaste punkt åleine låg 10 cm for lågt i 14° bratt testterreng. Støy (klasse 7 og 18)
    blir alltid fjerna.
  - Oppløysinga blir vald etter punkttettleiken (0,25–2 m, minst ca. 2 bakkepunkt per rute, høgst 10 mill. ruter).
    Små hol blir fylte frå naborutene.
  - Koordinatsystemet blir lese frå GeoKey eller WKT i fila. Står det ikkje der, blir det lese frå filnamnet
    («_utm32», «25833» o.l.) eller ut frå posisjonen til maskina, med åtvaring. XYZ med nording først og desimalkomma
    med semikolon blir handtert.
- **Nytt:** val av høgdesystem ved import når fila ikkje seier det: **NN2000** eller **Ellipsoidiske (rå GPS-høgd,
  EUREF89)**. Ellipsoidiske høgder blir gjorde om til NN2000 med geoiden for kvar rute. Dette er vanleg for eiga
  drone- eller GNSS-skanning.
  - Gjeld alle format (også GeoTIFF og Topocad) og erstattar avkryssinga «Eg har sjekka at høgdene er NN2000».
- **Nytt:** ved analyse blir ein ny modell samanlikna med aktive barmarkslag der dei overlappar.
  - Ligg han ca. 0 m frå dei, ser høgdene ut som NN2000. Ligg han om lag geoidehøgda over (ca. 45 m), ser dei
    ellipsoidiske ut. Valet blir då føreslått, og tala blir viste.
  - Anna avvik gir åtvaring om å sjekke høgdesystem, einingar og koordinatsystem.
- **Nytt:** `simuler-leica.py --ellipsoidisk` sender som RTK-motoren (ellipsoidisk høgd, separasjon 0).
- **Nytt:** `test/lidar/testlidar.py` – syntetiske LAS/LAZ/XYZ frå testterrenget med tre, støy og ellipsoidiske
  høgder, mot fasit.
- **Testa:**
  - `testlidar.py`: alle OK.
    - LAS klassifisert: median 1,6 cm, 95 % 5 cm (tre og støy fjerna).
    - Uklassifisert: 1,3 cm.
    - Ellipsoidisk → NN2000: 1,6 cm, og samanlikninga gjetta «ellipsoidisk» (+44,77 m = geoidehøgda).
    - XYZ: 3,1 cm.
    - LAZ: 1,6 cm.
    - Snødjupne 0,805 m mot fasit 0,800 m med både ellipsoidisk høgd og NN2000 + separasjon.
  - `simuler-leica.py --terreng` mot fasit gjennom SNOWMAN-tenesta (testterreng importert via API): snittavvik
    0,000 m, maks 0,022 m. Same resultat med `--ellipsoidisk`.
  - Gamalt oppsett med `nn2000` blir `geoide` med åtvaring, og åtvaringa forsvinn når kalibreringa er lagra.
  - Førarbiletet i Chromium: ingen JavaScript-feil. LAS-analysen viser «Samanlikna med «Testterreng»: +44.77 m … →
    ser ut som ellipsoidiske høgder», og valet er sett til Ellipsoidiske.

### PC-prototype v1.6.94 – SNOWMAN sender aldri noko til mottakaren
- **Avgjerd (eigaren):** «SNOWMAN skal aldri sende noko til GPS-antenna. Berre ta imot.» Dette erstattar avgjerda i
  v1.6.93 om å behalde valet der SNOWMAN sender korreksjonane.
- **Fjerna:**
  - valet «I mottakaren – SNOWMAN sender korreksjonane»
  - all sending av RTCM til mottakaren
  - oppstartskommandoar (`initCmds`)
  - «Ikkje send desse RTCM-typane» (`rtcm_drop`)
  - teljing av byte sende til mottakaren
  - steg og råd i feilsøkaren om å sende korreksjonar

  Gamle oppsett med `rtk_mode` «mottakar» eller «mottakar_send» blir lese som «snowman».
- **Endra:** mottakarporten blir alltid opna med DTR/RTS av, utan flytkontroll, og pakka inn i `LesePort`. Den kan
  ikkje skrive. Korreksjonane frå NTRIP går berre til RTK-motoren i SNOWMAN. GGA frå mottakaren går framleis uredigert
  til casteren, men det går til casteren og ikkje til mottakaren.
- Det er to vegar att:
  1. **I SNOWMAN** (standard): rådata frå mottakaren.
  2. **Mottakaren hentar korreksjonane sjølv** (SIM/radio): SNOWMAN koplar ikkje til casteren.
- Testa (falsk mottakar som tel byte):
  - mottakaren fekk 0 byte i alle modusar, også når «mottakar_send», «mottakar», `initCmds` og `rtcm_drop` vart sende
    inn direkte
  - konfigurasjonen inneheld ikkje lenger sendefelta
  - `rtksjekk.py` sin sjølvtest er ny, utan sendesteg
  - `simuler-leica.py --anlegg` (`--simulert`) gav RTK FIX og snødjupne, og feilsøkaren var grøn
  - Playwright utan JS-feil

### PC-prototype v1.6.93 – berre lesing mot mottakaren
- **Avgjerd (eigaren):** SNOWMAN skal berre **lese** frå mottakaren, som standard. Ideen kom frå GPS-motoren
  («Snowman-GPS-motor»), som eigaren sende til analyse. Valet om at SNOWMAN sender korreksjonane, blir verande
  (eigaren: «Ja, men behald valet»).
- **Analyse av GPS-motoren:** han er ein NMEA-lesar (GGA/RMC/GSA) som berre les, og han er ikkje ein RTK-motor.
  Han blir ikkje teken inn som han er:
  - han kastar rådata
  - han kan ikkje rekne RTK
  - han overlappar med lesaren i SNOWMAN
  - han har engelske kommentarar og manglar Alpindata-hovud

  Ideen om berre lesing er teken inn. Fart og kurs frå RMC, og VDOP frå GSA, er notert som moglege forbetringar.
- **Nytt:** tre val under «Kvar blir RTK rekna?»:
  1. **I SNOWMAN** (standard, berre lesing): rådata frå mottakaren, RTK-motoren reknar.
  2. **I mottakaren – han hentar korreksjonane sjølv** (SIM/radio, berre lesing): SNOWMAN koplar ikkje til casteren,
     sidan same konto ikkje kan vere innlogga to stader.
  3. **I mottakaren – SNOWMAN sender korreksjonane:** skriv til mottakaren, som før v1.6.91. Oppsett med `rtk_mode`
     «mottakar» frå v1.6.91 blir lese som dette valet.
- **Nytt:** i berre-lesing blir porten opna med DTR/RTS av og utan flytkontroll. Han blir pakka inn i `LesePort`, som
  stoppar all skriving. Oppstartskommandoar og «ikkje send RTCM-typar» gjeld berre i val 3. Statusen viser
  «porten: BERRE LESING».
- **Nytt:** feilsøkaren og `rtk_hint` har eigne steg og råd for val 2.
- Testa (`test/rtk/lesetest.py`: falsk mottakar som tel byte og falsk caster):
  - val 1: mottakaren fekk 0 byte, sjølv med oppstartskommando lagt inn, og NTRIP var tilkopla
  - val 2: mottakaren fekk 0 byte, og SNOWMAN kopla ikkje til casteren
  - val 3: korreksjonane og kommandoen kom fram som før
  - `LesePort.write` blir stoppa
  - `simuler-leica.py --anlegg` (`--simulert`): RTK FIX, snødjupne OK, feilsøkaren grøn, Playwright utan JS-feil

## 2026-10-10

### PC-prototype v1.6.92 – driftsleiar-vising på mobil
- **Nytt:** sida `leiar.html` på `/leiar`. Eigaren bad om ein visingsapp for driftsleiar og tilsette. Ho er laga for
  mobil, med tre faner:
  - **Maskiner:** status (preparerer/står/demo/simulert), RTK-status, snødjupne no mot mål, trasé, fart,
    satellittar, prep-tid, køyrd, areal og varsel. Fleire maskiner kan leggjast til med IP-adressa. Lista blir
    hugsa på mobilen.
  - **Kart:** maskinene med retning, trasear og snødjupna som er målt i prepareringsdøgnet. Fargane er dei same som i
    rapporten. Ikkje trakka del av traseen er grå.
  - **Dagen:** prep-tid, areal, km, snødjupne (snitt og minst), drivstoff, og prosent preparert per trasé. Tidlegare
    døgn kan veljast, og PDF og CSV kan lastast ned.
- **Nytt:** `/api/leiar` (kort status) og `/api/leiar/dag` (dagsrapport med kart, mellomlagra i 20 s). Båe er berre
  lesing og inneheld aldri innstillingar, innloggingar eller rådata frå mottakaren.
- **Endra:** mobilporten 8766 («HUD på mobil») slepp no òg til driftsleiar-sida, dagsrapporten (JSON, PDF, CSV),
  Leaflet og lokale kartfliser. Alt anna er framleis stengt (403), og POST er alltid stengt.
- **Endra:** HUD-dialogen har knappen «VIS QR FOR DRIFTSLEIAR». `/api/info` og `/api/hudlan` gir `leiar_url`.
- **Endra:** førarskjermen sender posisjonen til tenesta saman med HUD-tilstanden. Då ser driftsleiaren maskina på
  kartet også i demo. Utan ferske data blir sist kjende posisjon vist, merka med tid.
- **Avgjerd:** visinga brukar same lokale nett som HUD på mobil, og treng ingen sky. Tilgang heimanfrå krev deling via
  internett og kjem saman med deling mellom maskiner (v1.8). Det står på sida.
- **Avgjerd:** bygd i v1.6 (same grunn som v1.6.91: data, `.venv` og autostart høyrer til versjonsmappa).
- **Testa:**
  - `simuler-leica.py` med oppdikta økter og trasear frå `lag-eksempel.py`, flytta til i dag. Alle tre fanene er
    sjekka på 390 px mobilbreidd med Playwright, utan JS-feil.
  - Ei maskin som ikkje svarar, blir vist som «INGEN KONTAKT» og kan fjernast.
  - `/api/config` og `/api/status` gir 403 på port 8766.
  - QR-knappen i HUD-dialogen byter mellom HUD- og driftsleiar-adressa.
- **Ikkje testa:** ekte mobil og fleire ekte maskiner i same nett.

## 2026-10-09

### PC-prototype v1.6.91 – RTK-motor i SNOWMAN (RTKLIB)
- **Nytt:** `rtkmotor.py`. SNOWMAN reknar RTK sjølv, etter eigaren si avgjerd: «RTK og NTRIP skal kun vere i
  SNOWMAN – Zenith skal ikkje bruke korreksjonsdata».
  - Basen kjem frå NTRIP-klienten i SNOWMAN. Rådata (RTCM 3 MSM eller 1004/1012) kjem frå mottakaren på same port
    som NMEA.
  - Ein demux skil RTCM-rammer (CRC-kontroll) frå NMEA-teksten.
  - RTKLIB `rtkpos` reknar løysinga: kinematisk, L1+L2, GPS/GLONASS/Galileo/BeiDou, 15° maske, kontinuerleg AR,
    GLONASS-AR av.
  - Løysinga blir ei GGA (4 = FIX, 5 = FLOAT, ellipsoidisk høgd med geoideseparasjon 0) som går same veg som før:
    snødjupne, kart og logg.
- **Nytt:** innstillinga «Kvar blir RTK rekna?» på NTRIP-sida.
  - **Standard: I SNOWMAN** (eigaren si avgjerd).
  - Då blir ingenting sendt til mottakaren, og **GGA frå mottakaren går uredigert til casteren** (`rx_gga`).
  - «I mottakaren» finst framleis som val.
- **Nytt:** satellittbaner blir tekne frå rover- og basestraumen (1019/1020/1042/1046). Som reserve hentar SNOWMAN
  banefil frå IGS/BKG (`fetch_brdc`). Døgnfilene kjem først etter midnatt, så baner frå mottakaren er best.
- **Nytt:** feilsøkaren har eigne steg i SNOWMAN-modus:
  - RTK-motoren
  - rådata frå mottakaren
  - basedata og baseposisjon
  - satellittbaner

  `rtk_hint` og NTRIP-statusen viser motoren.
- **Tredjepart:** pyrtklib 0.2.7 (IPNL-POLYU, MIT) med RTKLIB (T. Takasu, BSD-2). Pakken blir installert automatisk
  med pip første gong RTK i SNOWMAN er på, sidan oppdateringa ikkje køyrer pip og Windows-filene er 8 MB per
  Python-versjon. Han er ikkje i `requirements.txt`, slik at installasjonen ikkje stoppar om ein versjon manglar
  (finst for Python 3.10–3.13 på Windows).
- **Avgjerd:** bygd i v1.6, ikkje i ei ny v1.7-mappe. Kvar versjonsmappe har eigen `data` og `.venv`, og autostart
  peikar på v1.6. Ei ny mappe no ville gitt «ikkje installert», tomme innstillingar og terrengmodellar, og autostart
  til gammal versjon. Versjonsbytet treng ein eigen flyttejobb.
- **Krav:** mottakaren må sende rådata. GGA åleine kan ikkje gi RTK. Zenith35 Pro viser berre NMEA i oppsettet. I
  «RTK Base» sender han eigne rådata på External (kabel) – det må testast.
- **Testa** (testskript i `pc/v1.6/test/rtk/`):
  - RTKLIB-testdata 0759/3040 (3,3 km): 115/120 FIX direkte, og 115/115 FIX gjennom motoren med RTCM 1077 og
    NMEA-støy. Spreiing 4,5 mm sidevegs og 10 mm i høgd.
  - Heile vegen gjennom SNOWMAN med falsk caster og mottakar over TCP: RTK FIX «rekna i SNOWMAN», 0 byte til
    mottakaren, og casteren fekk GGA-linja frå mottakaren uendra.
  - `simuler-leica.py --anlegg` gir RTK FIX og snødjupne som før, og feilsøkaren er grøn med `--simulert`.
  - Playwright utan JS-feil.
- **Ikkje testa:** ekte mottakar med rådata, og banehenting frå BKG (nettet er stengt her).

### Avgjerd – RTK og NTRIP berre i SNOWMAN (ingen kodeendring)
- **Avgjerd (eigaren):** mottakaren (Zenith) skal ikkje rekne RTK. RTK og NTRIP skal berre vere i SNOWMAN.
- **Konsekvens:** mottakaren må sende rådata (RTCM 3 MSM eller 1004/1012), ikkje berre GGA. Spor:
  - Zenith i «RTK Base» over kabel (External)
  - alternativt u-blox ZED-F9P

  Sjå docs/VEGEN-VIDARE.md kap. 15.

### PC-prototype v1.6.90 – feilsøkaren kjenner att «kommandoport»
- **Funn (RTK-feilsøkaren på Surface):** Zenith35 Pro svarte `@GNSS,V@,ERROR`. Saman med DN, LANTENNA og
  ADVNULLANTENNA viser det eit mønster: mottakaren tolkar alle bitar av korreksjonsdataa som kommandoar. Bluetooth-porten
  er kommandoporten hans, og korreksjonane når aldri RTK-delen («Datalink Status: Disconnected»). Teorien frå v1.6.88
  om antennenamnet var difor truleg feil.
- **Endra:** feilsøkaren og `rtk_hint` kjenner att svar på forma `@…,<ord>,ERROR`. Dei seier rett ut at porten er
  kommandoporten, og tilrår GSM/GPRS i mottakaren eller kabel (External). Hjelpeteksten på NTRIP-sida er retta.
- **Avgjerd:** feltet «Ikkje send desse RTCM-typane» blir verande, som generelt verktøy.
- Testa med sjølvtesten (`@GNSS,V@,ERROR` med 1008/1033 haldne tilbake gir framleis «accept», med råd om
  kommandoport), og med `simuler-leica.py --anlegg` (alle steg grøne) utan JS-feil.

### PC-prototype v1.6.89 – RTK-feilsøkar
- **Nytt:** sida «🔍 Feilsøk RTK» (`/feilsok`, ny modul `rtksjekk.py`). Eigaren ønskte eit program som sjekkar alle
  stega for å få RTK. Sida går gjennom heile kjeda og blir oppdatert kvart 2. sekund:
  1. mottakarport vald og open
  2. posisjon (GGA) kjem inn
  3. satellittar og sikt
  4. mottakaren er rover (ikkje base)
  5. internett og caster (live DNS- og TCP-test)
  6. innlogging og mountpoint
  7. korreksjonar frå basen
  8. basen sender observasjonar og posisjon
  9. avstand til basen
  10. korreksjonar sende til mottakaren
  11. mottakaren godtek dei (`@GNSS,…ERROR`)
  12. mottakaren brukar dei (korreksjonsalder og base-ID, SBAS)
  13. RTK FIX
  14. snødjupne

  Det første steget som feilar, er merkt «HER STOPPAR DET», med konkret råd.
- **Nytt:** «KOPIER RAPPORT» gir heile resultatet som tekst, utan passord og brukarnamn, klar til å limast inn i ei
  melding i staden for skjermbilete.
- **Nytt:** knappen «🔍 FEILSØK RTK» i GNSS-panelet og på NTRIP-sida.
- **Avgjerd:** mottakaren kan òg hente korreksjonane sjølv (GSM/SIM eller radio). Har mottakaren FIX utan caster i
  SNOWMAN, er det godkjent, og stega for korreksjonar via SNOWMAN blir hoppa over.
- Testa:
  - sjølvtest (`python3 rtksjekk.py`) med felttilstanden frå 9.10. (stoppar på «godtek korreksjonane»), FIX,
    `FileNotFoundError`, MANUELL, DNS-feil, SBAS og korreksjonar direkte til mottakaren
  - Playwright utan og med `simuler-leica.py --anlegg` (alle steg grøne), utan JS-feil
  - skjermbilete i `docs/prototypar/feilsok/`

### Avgjerd – RTK i SNOWMAN (ingen kodeendring)
- **Avgjerd:** eigaren vil at SNOWMAN skal rekne RTK sjølv, og at det skal vere mottakaruavhengig (rådata som RTCM 3
  MSM). Planen er RTKLIB demo5 (BSD-2) i `pc/v1.7`, med «RTK i mottakaren» som val.
- Arbeidet ventar til Zenith35 Pro fungerer med dagens løysing. Sjå docs/VEGEN-VIDARE.md kap. 15.

### PC-prototype v1.6.88 – hald tilbake antennemeldingar som mottakaren ikkje godtek
- **Funn:** Zenith35 Pro svarte `@GNSS,ADVNULLANTENNA,ERROR` på korreksjonane. «ADVNULLANTENNA» er antennenamnet til
  basen i RTCM 1008/1033. Det tyder at mottakaren faktisk les korreksjonane frå SNOWMAN over Bluetooth, men ikkje
  godtek antennenamnet. Det tidlegare «LANTENNA» var same feilen, avkorta. Konklusjonen i v1.6.87, at Zenith-en ikkje
  tek imot korreksjonar over Bluetooth, er difor truleg feil.
- **Nytt:** feltet «Ikkje send desse RTCM-typane til mottakaren» på NTRIP-sida (`rtcm_drop`, t.d. «1008,1033»).
  Rammene blir haldne tilbake i `RtcmMonitor.feed(drop=…)`. Statusen viser kva som er halde tilbake.
  Korreksjonane (1004/1012, 1006, 1230) blir sende som før.
- **Nytt:** `rtk_hint` kjenner att `…ANTENNA,ERROR` og føreslår «1008,1033».
- **Endra:** hjelpeteksten om Zenith35 Pro er oppdatert.
- **Avgjerd:** feltet er tomt som standard. Andre mottakarar treng antenneinformasjonen.
- Testa:
  - einingstest: 1008/1033 blir haldne tilbake, 1004/1006/1012 går vidare
  - feltet blir lagra og lese inn att
  - `simuler-leica.py --anlegg` gav RTK FIX
  - Playwright utan JS-feil

### PC-prototype v1.6.87 – funn frå felttest: Zenith35 Pro og korreksjonar over Bluetooth
- **Funn (felttest 9.10.2026, Surface + GeoMax Zenith35 Pro):**
  - Posisjon (GGA) kjem stabilt over Bluetooth (utgåande COM4), opp til 26 satellittar.
  - Korreksjonane frå casteren er feilfrie (basen TH, RTCM 3, GPS+GLONASS), og SNOWMAN sender dei som reine RTCM-rammer.
  - Zenith-en brukar dei likevel ikkje. Han står i GPS/SBAS, Status Info viser «Datalink Status: Disconnected» med
    «Datalink: Bluetooth», og mottakaren svarar `@GNSS,…,ERROR` på korreksjonsdataa.
  - Den innkommande porten (COM3) blir ikkje brukt av mottakaren.
  - Landnova X på Mesa2 gav RTK FIX med same base, men mot ein Xsite ROVER V2, ikkje mot Zenith-en.
- **Avgjerd:** for Zenith35 Pro tilrår SNOWMAN no RTK Data Source = GSM/GPRS (SIM-kort og NTRIP-oppsett i mottakaren)
  eller External (kabel). SNOWMAN les då berre posisjonen. Working Mode skal vere RTK Rover, aldri RTK Base på maskina.
  Kjem det fram ein GeoMax-kommando som opnar Bluetooth-datalinken, kan han leggjast i «Oppstartskommandoar».
- **Endra:** hjelpeteksten på NTRIP-sida og diagnosen (`rtk_hint`) seier dette, i staden for at Zenith-en «treng
  ingen kommandoar».
- Testa med `simuler-leica.py --anlegg` (RTK FIX, inga åtvaring). Playwright gav ingen JS-feil.

### PC-prototype v1.6.86 – retting: SNOWMAN koplar til mottakaren på nytt av seg sjølv
- **Retta (feil i SNOWMAN):** Etter at Zenith35 Pro vart starta på nytt, kom det aldri posisjon igjen. Det stod
  «NO DATA, SAT 0» og «Write timeout» heilt til SNOWMAN sjølv vart starta på nytt. Årsaka: når mottakaren startar på
  nytt, døyr Bluetooth-sambandet utan at Windows lukkar porten. SNOWMAN las difor ingenting frå ein «open» port i det
  uendelege. NTRIP-delen var i orden, men fekk ikkje skrive korreksjonane til den døde porten.
- **Nytt:** vakthund på mottakarporten. Kjem det ingen data på 15 s, blir porten lukka og opna på nytt. Mottakarar
  sender minst éin gong i sekundet, så 15 s stille tyder at sambandet er dødt. Er mottakaren framleis av, prøver
  SNOWMAN igjen kvart 2. sekund med forklaringa frå v1.6.81.
- **Nytt:** tre feil på rad når NTRIP skriv korreksjonar til mottakaren, opnar òg porten på nytt.
- **Retta:** «LAGRE / KOPLE TIL» koplar no alltid til mottakaren på nytt. Før skjedde det berre når port, baud eller
  oppstartskommandoar var endra.
- **Nytt:** statusen på NTRIP-sida viser kor mange gonger porten er opna på nytt, og når det skjedde sist.
- Testa med `simuler-leica.py --anlegg`:
  - simulatoren fryst i 19 s: porten vart opna på nytt etter 15 s, og RTK FIX kom tilbake då data kom att
  - «LAGRE / KOPLE TIL» med same port koplar til på nytt
  - Playwright gav ingen JS-feil

### PC-prototype v1.6.85 – forklaring for MANUELL og nøytrale namn
- **Bakgrunn:** Etter omstart av Zenith35 Pro viste SNOWMAN «MANUELL» (GGA-kvalitet 7). Diagnosen sa då at mottakaren
  «får korreksjonar men brukar dei ikkje». Det var misvisande, for kvalitet 7 er ein fast eller innlagd posisjon og
  ikkje ei måling.
- **Nytt:** `rtk_hint` har eiga forklaring for MANUELL. Ho ber føraren sjekke at Working Mode = RTK Rover (ikkje Base
  eller Static), og at RTK Data Source er den vegen korreksjonane kjem: Bluetooth frå SNOWMAN, eller GSM/GPRS med
  eige SIM-kort og NTRIP-oppsett i mottakaren.
- **Endra:** «Leica/GNSS» i fix-boksen og i meldingane er bytt til «GNSS» eller «GNSS + NTRIP», fordi SNOWMAN er
  leverandøruavhengig.
- Testa med `simuler-leica.py --anlegg` (RTK FIX, inga åtvaring). Playwright gav ingen JS-feil.

### PC-prototype v1.6.84 – skarpare diagnose: mottakaren les ikkje korreksjonane
- **Bakgrunn:** Med v1.6.83 kom berre reine RTCM-rammer fram til Zenith35 Pro. Teksten frå casteren (`Ntrip-Version`,
  `Server: NTRIP Caster 1.0`, `Date`, `Content-Type`) vart halden tilbake. Mottakaren stod likevel i SBAS, med
  base-ID 0121 (EGNOS).
- **Nytt:** `rtk_hint` kjenner att ein base-ID mellom 120 og 158, som er ein SBAS-satellitt. Då seier SNOWMAN rett ut
  at mottakaren ikkje les korreksjonane i det heile, og at feilen ligg i korreksjonsinngangen på mottakaren, ikkje i
  sikta. Ein mottakar som les RTCM frå basen, brukar basen (DGPS/FLOAT) sjølv med dårleg sikt.
- **Nytt:** «Svar frå mottakar» viser kor gammalt svaret er. Eit gammalt `@GNSS,…,ERROR` blir ikkje lenger forveksla
  med eit nytt.
- Testa med `simuler-leica.py --anlegg` (RTK FIX, inga åtvaring) og `rtk_hint` med base-ID 0121 og 0000.

### PC-prototype v1.6.83 – berre reine RTCM-rammer til mottakaren
- **Bakgrunn:** I felttest (basen var 0,82 km unna, korreksjonane gyldige) stod Zenith35 Pro framleis i SBAS. GGA viste
  base-ID 0121, som er EGNOS-satellitten, ikkje basen. Mottakaren svarte `@GNSS,DN,ERROR`. SNOWMAN sende rådataa frå
  casteren uendra vidare, og då kom òg 110 byte som ikkje var RTCM. Det kan vere tekstlinjer etter «ICY 200 OK»
  (t.d. `Server:` og `Date:`). Mottakaren tolka dette som kommandoar.
- **Endra:** `RtcmMonitor.feed()` returnerer no berre heile RTCM 3-rammer med rett CRC. Det er berre desse som blir
  sende til mottakaren. Tekst, øydelagde rammer og andre byte blir haldne tilbake.
- **Nytt:** NTRIP-sida viser tekst frå casteren som ikkje blir send vidare («Tekst frå casteren: …»), til diagnose.
- **Avgjerd:** mottakaren skal aldri få anna enn kontrollerte korreksjonar frå SNOWMAN. Ei øydelagd ramme er verre
  enn ei som manglar.
- Det er ikkje stadfesta at dette åleine gir RTK FIX. Antenna låg inne i bilen, og innstillinga for
  korreksjonsinngang i mottakaren er ikkje kontrollert.
- Testa:
  - einingstest av filteret med casterhovud, øydelagd ramme og oppdelte bitar (berre gyldige rammer går vidare)
  - `simuler-leica.py --anlegg` (RTK FIX som før)
  - Playwright utan JS-feil

### PC-prototype v1.6.82 – kvifor manglar RTK FIX? Diagnose av heile kjeda
- **Bakgrunn:** Etter at Bluetooth fungerte, viste Zenith35 Pro «SBAS» (GGA-kvalitet 9) med 10 satellittar. NTRIP var
  tilkopla med gyldige RTCM-korreksjonar, men det kom ingen snødjupne, sidan snødjupne krev RTK FIX. Sjølve
  avgrensinga er rett og blir ikkje endra: utan RTK FIX blir det ingen snødjupne.
- **Nytt:** `rtk_hint()` vurderer heile kjeda når det ikkje er RTK FIX. Vurderinga blir vist i GNSS-panelet og på
  NTRIP-sida, og skil mellom:
  - mottakaren er ikkje tilkopla
  - ingen NTRIP
  - korreksjonane er ikkje i orden
  - korreksjonane blir ikkje sende vidare til mottakaren
  - mottakaren får korreksjonar men brukar dei ikkje (antenna utan fri sikt, eller feil innstilling i mottakaren)
  - RTK FLOAT: vent med fri sikt
- **Nytt:** NTRIP-sida viser byte sende til mottakaren. Ho viser òg om mottakaren sjølv brukar korreksjonar
  (korreksjonsalder og base-ID frå GGA-felt 13–14, som SNOWMAN alt las). SBAS kan òg fylle feltet, og då står det.
- **Endra:** Kjelde i GNSS-panelet viser «GNSS + NTRIP» i staden for «Leica + CPOS». SNOWMAN er leverandøruavhengig,
  og korreksjonane kan kome frå andre enn CPOS.
- Testa med `simuler-leica.py --anlegg` (RTK FIX, ingen åtvaring) og `rtk_hint` mot tilstandane over. Playwright
  gav ingen JS-feil.

### PC-prototype v1.6.81 – forklaring når mottakarporten ikkje opnar
- **Bakgrunn:** På Surface med GeoMax Zenith35 Pro over Bluetooth fekk SNOWMAN berre feilen
  `could not open port 'COM4': FileNotFoundError(2, 'Systemet finner ikke angitt fil.')`. Porten (UTGÅANDE COM4)
  var likevel rett. Med ein Bluetooth-port tyder feilen at Windows ikkje får samband med mottakaren.
- **Nytt:** `serial_explain()` legg ei forklaring på norsk til feilen, med kva føraren kan gjere. Forklaringa er
  vist både under «Feil» og i Innst. › GNSS. Ho dekkjer:
  - Windows får ikkje opna porten: mottakaren er av eller langt unna, er kopla til ei anna eining (han tek berre éi
    Bluetooth-tilkopling om gongen), eller må parast på nytt
  - porten er oppteken av eit anna program
  - tidsavbrot på Bluetooth (feil 121)
  - feil på nettverksport (socket)
- **Endra:** same mottakarfeil blir no skriven i feltloggen berre når han endrar seg, eller kvart 5. minutt. Før
  vart han skriven kvart 2. sekund, sidan SNOWMAN prøver å kople til igjen så ofte.
- Testa med `simuler-leica.py --anlegg` (RTK FIX som før) og forklaringane mot feiltekstane frå Windows.

### PC-prototype v1.6.80 – Vêr: vel stad sjølv
- **Nytt:** knappen «📍» i hovudet på Vêr opnar eit stadpanel. Eigaren ønskte å kunne velje staden vêret gjeld for.
  Desse vala finst:
  - **Maskina (automatisk)** – som før: GNSS, så sist kjende posisjon, så midten av terrengmodellen.
  - **Lagra stader** – dei siste 20 vala, nyaste først. Kvar stad kan fjernast med ✕.
  - **Terrengmodellar** – midten av kvart aktive barmark-lag i biblioteket.
  - **Søk i stadnamn** – Sentralt stadnamnregister hos Kartverket (CC BY 4.0, kjelda er vist). Søket krev nett. Utan
    nett får føraren forklaring på norsk og blir vist vidare til vala under.
  - **Midten av kartet** og **koordinatar** («62.28, 6.60» eller «62,28; 6,60», valfritt «, 900» for moh.). Begge
    fungerer utan nett.
- Den valde staden blir hugsa i `data/ver-stad.json` (høyrer til anlegget, ikkje i git) til føraren vel «Maskina»
  igjen. Han gjeld varselet og «Målt no». Hovudet viser «📍 namn», og «ved maskina» blir «ved staden».
- **Avgjerd:** høgda for ein vald stad kjem frå terrengmodellen når staden ligg inne i han. Elles kjem ho frå den som
  er oppgitt, eller frå høgdemodellen til MET. GNSS-høgda til maskina blir aldri brukt for ein stad ein annan plass.
- **Avgjerd:** snøkartet og AI følgjer framleis alltid terrengmodellen og maskina (jf. avgjerda om at terrengmodellen
  er knytt til alle funksjonane i Vêr). Stadvalet gjeld berre varselet og stasjonsmålingane.
- **Retta:** stadfunksjonen frå v1.6.78 heitte `where()`, same namn som hjelpefunksjonen som skriv fil og linje i
  feilloggen, og skugga han. Feilloggen ville då ha fått rot i staden for kodestad. Han heiter no `stad()`.
- Testa i isolert kopi utan GNSS og med `simuler-leica.py --anlegg`:
  - alle vala, lagring, sletting, ugyldig innhald og attende til automatisk
  - Playwright utan JS-feil
- Ikkje testa mot ekte teneste: stadnamnsøket er testa mot eit lokalt testsvar i Kartverket-formatet, fordi nettet
  er stengt her.

### PC-prototype v1.6.79 – retting: sertifikatfeil mot MET på Windows
- **Retta:** «Test samband» på Surface viste `CERTIFICATE_VERIFY_FAILED: unable to get local issuer certificate`
  mot både api.met.no og frost.met.no. DNS var OK, det var ingen proxy, og klokka var rett. Årsaka er at Python på
  Windows berre ser rotsertifikata som alt ligg i Windows-lageret. Windows hentar manglande rotsertifikat først når
  ein nettlesar treng dei. Difor kan Edge opne sida medan SNOWMAN blir avvist.
- **Nytt:** `nett.context()` og `nett.urlopen()`. Alle HTTPS-kall (MET-varsel, Frost, «Test samband» og nedlasting
  av oppdatering i `start_snowman.py`) lèt no Windows sjølv kontrollere sertifikatet, same som nettlesaren. Dette
  skjer via biblioteket truststore. Testen viser kva sertifikatlager som er i bruk.
- **Avgjerd:** Sertifikatkontrollen blir aldri slått av. Vi brukar sertifikatlageret i systemet i staden for å
  leggje ved ein eigen sertifikatbunt, slik at det òg fungerer bak brannmurar og antivirus som har eigne sertifikat.
- **Tredjepart:** truststore 0.10.1 (MIT, Seth Michael Larson), lagt urørt i `vendor/truststore/` med lisensen i
  `vendor/TRUSTSTORE-LICENSE`. Han ligg i mappa sjølv, for oppdateringa køyrer ikkje `pip` på nytt. Han krev
  Python 3.10 eller nyare, same krav som installasjonen. Manglar han, blir standard Python brukt som før.
- Testa i isolert kopi med `simuler-leica.py --anlegg`. TLS mot pypi.org fungerer gjennom den nye konteksten.
  Windows-lageret kan ikkje testast her og må stadfestast på Surface.

### PC-prototype v1.6.78 – retting: Vêr hentar data sjølv utan GNSS, og test av samband
- **Retta:** Vêr-knappen opna overlayet, men henta ingen data på Surface. Den sannsynlege årsaka var at GNSS var av:
  `/api/weather` svarte «Ingen posisjon frå GNSS endå» og spurde aldri MET. No blir staden vald i denne rekkjefølgja
  (ny funksjon `where()` i `snowman_pc.py`): oppgitt stad → GNSS → sist kjende posisjon (`data/sist-posisjon.json`, lagra
  kvart 5. min når GNSS er på) → midten av terrengmodellen. Det same gjeld stasjonsmålingar, snøkart og AI.
  Vêr-hovudet viser kvar staden kjem frå når GNSS er av.
- **Nytt:** `nett.py` forklarar nettverksfeil på norsk (ikkje nett/DNS, sertifikat/klokke, proxy/brannmur, avvist av
  tenesta, tidsavbrot). Feilmeldingane frå MET-varsel og Frost brukar denne forklaringa.
- **Nytt:** knappen «🔌 Test samband» i Vêr når det ikkje er kontakt. Han testar api.met.no og frost.met.no
  (`/api/nettest`) og viser resultat, DNS, proxy og stad. Er alt OK, blir vêret henta på nytt.
- **Avgjerd:** Vêr skal fungere utan GNSS. Terrengmodellen er god nok som stad for varsel og stasjonar.
- Testa i isolert kopi utan GNSS (midten av terrengmodellen), med `simuler-leica.py --anlegg` (GNSS) og etter at
  simulatoren vart stoppa (sist kjende posisjon). Ekte kall mot MET kan ikkje testast her (nettet er stengt), men
  feilforklaringa og knappen er testa mot den stengde proxyen.

### PC-prototype v1.6.77 – retting: maskina står der ho er når kartet er flytt
- **Retta:** når føraren hadde flytt kartet («Følg maskina» synest), stod maskinteikninga fast midt på skjermen medan
  sporet gjekk vidare. Teikninga ligg utanpå kartet og var alltid midtstilt. No blir ho plassert der maskina faktisk
  er på kartet når kartet ikkje følgjer maskina, også når kartet er rotert. Når kartet følgjer maskina, står ho midt
  på som før. Gjeld kartvisinga ovanfrå (førar- og horisontvisinga følgjer alltid maskina).
- **Kvifor:** eigaren melde frå med skjermbilete (v1.6.75): maskina stod på same stad medan sporet flytta seg.
- **Testa:** demo, kartet dradd bort: maskina følgjer enden av sporet i tre bilete på rad, både med nord opp og med
  kartet snudd 35°. Ingen JavaScript-feil.

### PC-prototype v1.6.76 – rettingar: Tal og 3D/frontrute utan GNSS
- **Retta:** **Tal** (fart, kurs, spor, areal, tid) forsvann i førar-/horisontvisinga og når 3D-terreng eller
  frontrute fall tilbake til horisont (t.d. utan GNSS): det vippa kartet vart teikna over boksane. Tal (og AI-lag,
  mikrofon og snakkeboble) har no eige teiknelag, slik verktøylinja har. Feilen fanst også i v1.6.67.
- **Retta:** **3D-terreng og frontrute utan GNSS** viste berre eit tomt rutenett/himmel, fordi 3D-visinga treng ein
  posisjon. No blir midten av den gjeldande terrengmodellen vist (utan maskin), merkt «INGEN GNSS – VISER MIDTEN AV
  TERRENGMODELLEN». Kartet blir også flytt dit éin gong ved oppstart når GNSS manglar, så **Demo** køyrer på
  terrengmodellen (før: der kartet tilfeldigvis stod, ofte utanfor modellen – då mangla terrenget i 3D).
  Nytt endepunkt `/api/terrain/centre`.
- **Kvifor:** eigaren melde frå med skjermbilete frå maskin-PC-en: 3D-modell og frontrute mangla, og Tal mangla.
- **Testa:** utan GNSS (ingen mottakar): kart, horisont, 3D-terreng og frontrute – terrengmodellen synest og Tal
  synest; Demo i 3D køyrer på terrengmodellen. Med `simuler-leica.py --anlegg`: 3D og frontrute som før, samanlikna
  med v1.6.67. Ingen JavaScript-feil.

### PC-prototype v1.6.75 – AI: opningstider, tale med føraren, læringslogg og nye funn
- **Nytt:** **opningstider** (`opningstid.py`, AI › Opningstider): standard laurdag og søndag 10–16, kveldskøyring
  tysdag, onsdag og fredag 18–21, og 10–16 i juleferie (21.12–1.1), vinterferie (veke 8 og 9), påskeferie og på
  heilagdagar (norsk kalender, rekna ut lokalt med påskeformelen). 24. og 25.12 stengt, sesong 1.12–30.4. Alt kan
  endrast: vekeplan, ferietider, veker, sesong, stengde datoar og **manuelle unntak per dato**. Visast som 14-dagars
  oversikt. Tidspunkt-rådet reknar no mot neste opning.
- **Nytt:** **tale** (av/på i AI-overlayet, standard AV): AI-en seier korte varsel medan maskina køyrer (for lite snø,
  hol like ved, snøfall/sterk vind innan ein time), og føraren kan spørje med 🎤 «Spør AI» (snø som manglar,
  tidspunkt, vêr, hol, kvalitet, snøflytting, opningstid, snødjupne). Opplesing utan nett; talegjenkjenning krev
  oftast nett, elles skrivefelt.
- **Nytt:** **lokal læringslogg** og **nye funn** (seksjon 6): kva som går igjen (hol, underskot same stad), kva
  modellen bommar på, kva førarane meiner om råda (👍/👎 på kvart råd), og kva dei spør om som AI-en ikkje forstår.
- **Nytt:** **opplæringspakke** (anonymisert zip) for ein framtidig sentral SNOWMAN-AI. Ingenting blir sendt;
  «Del sentralt» er AV og ikkje bygd.
- **Endra:** standard opningstid i tidspunkt-rådet er kl. 10 (før: 9) når det ikkje finst opning i kalenderen.
- **Avgjerd (eigaren):** standard opningstider som over; kveldskøyring varierer og må kunne endrast manuelt.
  Tale skal ha av/på. Kvar SNOWMAN-installasjon lærer først lokalt; ein sentral AI-motor kjem når prosjektet er
  modent (VEGEN-VIDARE kap. 14 punkt 6).
- **Avgjerd:** vinterferie standard veke 8 og 9, fordi fylke og kommunar har ulike veker (Vestland har begge) og
  anlegga får gjester frå begge – sjekk skoleruta lokalt. Skolerutene blir ikkje henta automatisk (formata
  varierer mellom fylka).
- **Testa:** `python3 opningstid.py` (helg, kveld, vinterferie veke 8/9, skjærtorsdag, julaftan, utanfor sesong),
  `python3 ai.py`, og i isolert kopi med demo og TEST-data: redigering og lagring av unntak, 👍, åtte
  talespørsmål (sju forstått), mikrofon og snakkeboble, opplæringspakke utan posisjonar/namn/tekst.
  Ingen JavaScript-feil. Skjermbilete 7–10 i `docs/prototypar/ai/`. Norsk stemme og talegjenkjenning må testast
  på maskin-PC-en (testmaskina har ingen stemmer og ikkje nett).

### PC-prototype v1.6.74 – AI-knapp: lokal AI med fem preparéringsråd
- **Nytt:** knappen **«✦ AI»** i verktøylinja (etter Vêr) opnar eit overlay med fem råd: **5 snøproduksjon** (øvst),
  **1 tidspunkt å preparere**, **2 snøflytting med skjeret**, **3 hol i spora** og **4 kvalitetsscore per trasé**.
  Kvart råd har «Vis» (flyttar kartet dit) og «Vis på kartet».
- **Nytt:** råda blir **lag på hovudkartet** som blir verande når overlayet er lukka: område med for lite snø er
  **raudt skravert** (tre nivå) med etikett «❄ MANGLAR x cm · y m³ snø · næraste kanon/hydrant» og stipla linje
  til han; snøflytting som gul pil «SKYV x m³»; hol som oransje ring; kvalitet som «xx %» ved traseen. Etikettane
  står alltid rett opp når kartet roterer. Laga blir slått av med knappane nede til venstre.
- **Nytt:** alt anna går vidare i bakgrunnen (testa: sporet voks medan AI var ope). Vêr og AI deler plass – det
  eine lukkar det andre. Nye råd kvar 10. min så lenge overlayet eller eit AI-lag er på.
- **Nytt:** `ai.py` – lokal, lærande modell på PC-en (ikkje språkmodell, ingen skyteneste). **Områdeprofil blir laga
  automatisk** når SNOWMAN er på ein ny stad (> 5 km frå kjende), og lærer vindrose og nattetemperatur. Saman med
  nedbørsfaktoren og læringa i snøkartet blir alt tilpassa staden etter GPS – utan oppsett per anlegg.
  Nytt endepunkt `/api/ai`. Spesifikasjon i `docs/AI.md`.
- **Nytt:** innstillingar `aiOpen` (opningstid, standard 9) og `aiGunRate` (m³ snø per time per kanon, standard 25 –
  grovt anslag) i førarskjerm-innstillingane, loggførte ved endring.
- **Endra:** snøkartet kan halde inntil tre utrekningar samstundes (snøkart og AI kan ha ulike utsnitt).
- **Endra:** verktøylinja: knappane er litt smalare (70 px) og rada blir aldri kutta i kantane.
- **Avgjerd (eigaren):** ein lokal AI i SNOWMAN skal lære området han er i, og alt skal tilpassast automatisk når
  SNOWMAN blir selt til andre delar av Noreg.
- **Kvifor:** eigaren ville teste AI i SNOWMAN med eigen knapp, dei fem råda, og særleg sjå område med for lite snø
  mot oppgitt måldjupne på ein måte føraren forstår.
- **Testa:** `python3 ai.py` (tidspunkt etter snøfall, flytting nedover, hol, kvalitet), og i isolert kopi med
  DTM1-utsnitt, `simuler-leica.py --anlegg`, TEST-målingar, to TEST-trasear (mål 0,8 og 1,0 m), ei TEST-økt med hol,
  snøkanon og hydrant, demo-vêr – og utan trasear. Ingen JavaScript-feil. Skjermbilete i `docs/prototypar/ai/`.
  Kanon-kapasiteten og scorane er ikkje kalibrerte mot verkelegheita.

### PC-prototype v1.6.73 – Snøkart steg 3–4: totaldjupne, vêr bakover, treffsikkerheit og læring
- **Nytt (steg 3):** setjing av laus snø, smelting av både ny og eldre snø (graddøgn og regn), og **totaldjupne** =
  sist målt med RTK (snøflate-minnet, fylt mellom spor innan 12 m) + modellendringa sidan. Bleikare farge jo eldre
  målinga er. Same fargeintervall som målt snødjupne, men skravert og merkt ESTIMAT.
- **Nytt (steg 4):** **vêr bakover 72 t frå MET Frost** (temperatur og vind frå stasjonen nærast i høgd, nedbør frå
  næraste stasjon, omrekna til høgda) – så endringa sidan sist målt kan reknast. **Tidsglidar:** «No (sidan sist
  målt)», +6, +12, +24, +48 t. Nye visingar: «Total djupne», «Endring», «Utan vind», «Vindeffekt» og «Lært».
- **Nytt:** **treffsikkerheit mot RTK** – ruter køyrde to gonger blir samanlikna med modellen (snittfeil, skeivheit),
  og ein **nedbørsfaktor** blir rekna ut. «Juster etter RTK: På/Av».
- **Nytt:** **SNOWMAN lærer kvar det kjem meir eller mindre snø** enn modellen ventar, i faste 10 × 10 m-ruter over
  sesongen (data/snokart-laering.json, ikkje i git). Visinga «Lært» viser mønsteret, «Bruk lært: På/Av» brukar det.
  **Snøproduksjon blir halden utanfor:** ruter innan 60 m frå snøkanon eller hydrant (anleggsobjekt, stipla sirkel
  i kartet) og hendingar som ser ut som produksjon eller skjerarbeid blir ikkje lærte.
- **Endra:** snø som blir flytt av vinden blir **pakka** – tettleiken på fokksnø følgjer vindstyrken (200–400 kg/m³),
  og eldre, tettare laus snø krev meir vind før han flyttar seg.
- **Avgjerd:** kalibreringa samanliknar med snø pakka under beltet (450 kg/m³), fordi maskina måler overflata ho
  står på. Læringa viser mønsteret (delt på medianen); nivået blir teke av nedbørsfaktoren.
- **Kvifor:** eigaren bad om steg 3 og 4, og påpeika at flytt snø blir meir kompakt og at SNOWMAN bør lære kvar det
  kjem mest snø – med atterhald om snøproduksjon.
- **Testa:** `python3 snokart.py` (vind, setjing 14,8 → 13,1 cm på 24 t, smelting, kalibrering ×1,3, læring aust/vest),
  `testsnoflate.py`, og i ein isolert kopi med DTM1-utsnitt, `simuler-leica.py --anlegg`, oppdikta TEST-målingar
  (to besøk, 101 645 ruter) og TEST-læring, demo-vêr bakover og framover, og utan vêrhistorikk. Treffsikkerheit i
  testen ±0,9 cm, faktor ×1,2. Ingen JavaScript-feil. Skjermbilete i `docs/prototypar/snokart/`. Frost-historikken
  er testa med demo og ved feil, ikkje mot ekte Frost (ikkje nåbar frå testmaskina).

### PC-prototype v1.6.72 – Snøkart: estimert snøendring i terrengmodellen (Vêr › Snøkart, steg 1–2)
- **Nytt:** knappen **«🗺 Snøkart (estimat)»** i Vêr opnar eit nytt overlay over Vêr med eit kart over estimert
  snøendring i den gjeldande terrengmodellen: periode 6 / 12 / 24 / 48 t frå varselet, visingane «Med vind»,
  «Utan vind» og «Berre vindeffekt», område ±300 / ±600 / ±1200 m og «Laus snø frå før» 0–20 cm. Trykk i kartet for
  å lese av ein stad. Sidepanel med periode, nedbør, snitt nysnø med og utan vind, vind (himmelretning), del av
  arealet som blir blåst bort / fylt på, og fargeskala. Maskina, nordpil, vindpil og målestokk står i kartet.
- **Nytt:** ✕ i snøkartet går tilbake til Vêr. Vêr-knappen i verktøylinja lukkar begge. Alt anna går vidare under
  (testa: sporet voks frå 44 til 94 punkt medan snøkartet var ope).
- **Nytt:** `snokart.py` – steg 1: nysnø frå nedbør, høgd og våttemperatur (−0,65 °C og +7 % nedbør per 100 m,
  nysnøtettleik etter temperatur og vind, smelting av snøen i perioden). Steg 2: vindflytting med lé-tal (Winstral Sx)
  frå terrengmodellen for 16 vindretningar, vind over terskel, transport medvinds og avsetjing i le – massen blir
  halden. Nytt endepunkt `/api/snowmap`. Detaljar i TERRAIN-ENGINE kap. 6c.
- **Nytt:** Vêr viser kvar høgda kjem frå («høgd frå terrengmodell «…»»).
- **Avgjerd (eigaren):** **den gjeldande terrengmodellen i SNOWMAN blir alltid brukt i alle funksjonane i Vêr**
  (varsel-høgd, «ved maskina» for stasjonane, snøkartet). Står maskina utanfor, blir snøkartet lagt midt på det
  høgast prioriterte aktive laget.
- **Avgjerd:** snøkartet har eigne fargar (blå for snøendring, oransje ↔ blå for vindeffekt), skravur,
  «ESTIMAT»-vassmerke og banner – så det aldri kan forvekslast med målt snødjupne.
- **Endra:** demo-varselet har fått ei snøbye med vestaversvind dei første timane, så snøkartet har noko å vise i demo.
- **Kvifor:** eigaren ville ha eit estimert snøkart som tek omsyn til vindretning, vindstyrke og nedbør.
- **Testa:** `python3 snokart.py` (kunstig rygg: vestavind blæs ryggen rein og fyller austsida), og i ein isolert kopi
  med eit ekte DTM1-utsnitt (Kartverket, ca. 870–1040 moh.) og `simuler-leica.py --anlegg`. Retta under testinga:
  for sterk erosjon på jamne lo-bakkar (no relativt lé-tal) og opphoping ved kanten av terrengmodellen. Ingen
  JavaScript-feil. Skjermbilete i `docs/prototypar/snokart/`. Parametrane er ikkje kalibrerte mot målingar enno.

### PC-prototype v1.6.71 – Vêr: vind som himmelretning, «kl.» på klokkeslett
- **Endra:** vindretning blir vist som **himmelretning** (nord, nordaust, aust, søraust, sør, sørvest, vest, nordvest –
  der vinden kjem frå) med ei **pil** som viser kvar vinden blæs, i staden for grader. Gjeld vindboksen, «Målt no» og
  avlesinga i grafen.
- **Endra:** klokkeslett står med **«kl.»**: tidsaksen i 48-timarsgrafen (kl. 06, kl. 12, kl. 18, og «Lau kl. 00» ved
  midnatt), produksjonsvindauge, «vindauge no / neste vindauge» og avlesinga. Vindauge over midnatt får begge dagane,
  t.d. «Fre kl. 18 – Lau kl. 09» (før: «Fre 18–09»).
- **Kvifor:** eigaren: grader er vanskeleg å tolke for ein maskinførar, og grafen mangla klokkeslett.
- **Testa:** med `simuler-leica.py` (isolert kopi) og demo (varierande vindretning). Ingen JavaScript-feil.

### PC-prototype v1.6.70 – «MÅLT NO» i Vêr: målingar frå næraste vêrstasjonar (MET Frost)
- **Nytt:** `frost.py` hentar siste målingar frå dei næraste stasjonane (Frost «nearest» frå GPS-posisjonen, maks 3 med
  ferske data): temperatur, vind og kast, luftfukt, nedbør siste time og snødjupne der stasjonen måler det. Nytt
  endepunkt `/api/weather/obs`.
- **Nytt:** vêr-overlayet har fått delen **«MÅLT NO – NÆRASTE STASJONAR»** med namn, høgd, avstand, målingar og alder.
  Temperaturen blir også omrekna til høgda til maskina (0,65 °C/100 m, merkt som anslag), og våttemperatur blir rekna ut
  der stasjonen måler luftfukt. Målingane blir viste også når varselet manglar.
- **Nytt:** offline først – stasjonslista blir lagra i 7 dagar og siste målingar i `data/frost-cache.json`, vist med
  merknad når nettet manglar. Nye målingar blir henta høgst kvar 10. min.
- **Nytt:** `snowman-config.local.json` kan ha `frost_client_id` (eige anlegg sin ID) og `frost_stations`
  (fast liste, t.d. `SN60190,SN60225`). Tomt = innebygd ID og næraste stasjonar.
- **Avgjerd (eigaren):** SNOWMAN sin Frost **klient-ID ligg i koden** (`frost.py`). Eigaren: «Det er ingen fare med det» –
  ID-en gir berre tilgang til opne data. **Client secret blir ikkje brukt og ligg ikkje i repoet.** Andre anlegg bør få
  eigen ID seinare, så ikkje alle deler éin.
- **Kvifor:** eigaren registrerte ein Frost-ID og ville ha han brukt i SNOWMAN.
- **Testa:** mot ei lokal testteneste som svarar som Frost (stasjonsoppslag, siste målingar, færre element ved feil 400,
  lagring og offline), i demo og med `simuler-leica.py`. Frost er ikkje nåbar frå testmaskina, så første test mot ekte
  Frost blir på maskin-PC-en. Ingen JavaScript-feil.

### PC-prototype v1.6.69 – vêrsymbol i vêr-overlayet
- **Nytt:** vêrsymbola til MET (same `symbol_code` som i varselet) blir viste kvar 3. time over 48-timarsgrafen, i
  boksen «Luft · fukt» for timen no, ved kvar dag i «Dag for dag» og i avlesinga når ein trykkjer i grafen – med nynorsk
  tekst frå `legend.csv` (t.d. «Klårvêr», «Kraftig snø»). Demo-data har fått passande symbol.
- **Nytt:** symbola ligg i `vendor/vaersymbol/` (83 SVG, uendra) og blir levert av SNOWMAN-tenesta, så dei verkar utan
  nett. Kjelde og lisens står i `vendor/vaersymbol/LES-MEG.txt` og `LICENSE`. Kreditering i overlayet og i Om-feltet.
- **Avgjerd (lisens sjekka):** `github.com/metno/weathericons` er **MIT-lisensiert (Copyright (c) 2015-2017 Yr)**, ikkje
  CC BY – CC BY 4.0 gjeld vêrdataa frå api.met.no. MIT tillèt bruk i proprietær programvare når lisensteksten følgjer
  med. Namnet og merket Yr blir ikkje brukt som merke i SNOWMAN, berre i den påkravde opphavsmerknaden.
- **Kvifor:** eigaren ville ha vêrsymbola inn i overlayet.
- **Testa:** med `simuler-leica.py` (isolert kopi) og demo: symbol blir viste, `/vendor/vaersymbol/…` slepp berre gjennom
  gyldige filnamn (stigar som `..` gir 404). Ingen JavaScript-feil. Nye skjermbilete i `docs/prototypar/ver/`.

### Dokumentasjon – målestasjonar nær Fjellsætra (VEGEN-VIDARE kap. 13)
- **Nytt:** Roaldshornet (ca. 1050 moh., temperatur og vind), Fv60 Strandafjellet (504 moh., temperatur, nedbør, vind)
  og Fv650 Liabygda er dei næraste stasjonane yr viser. Truleg MET-id SN60190 og SN60225 – må stadfestast i Frost.
- **Avgjerd:** github.com/metno har ingen eigne vêrdata eller offisiell Python-klient; SNOWMAN brukar eigen klient
  (`ver.py`). YR-merket blir ikkje brukt. MET sine vêrsymbol (`weathericons`) kan vurderast etter lisenssjekk.
- **Kvifor:** eigaren bad om å finne informasjon på github.com/metno.

### PC-prototype v1.6.68 – Vêr og snøproduksjon (Vêr-knappen, prototype)
- **Nytt:** knappen **«❄ Vêr»** i verktøylinja (etter HUD) opnar eit **overlay** over kartet med varsel for staden og
  høgda til maskina: snøproduksjon no (GODT / MARGINALT / FOR MYKJE VIND / IKKJE MOGLEG), våttemperatur, luft og fukt,
  vind, **produksjonsvindauge** (samanhengande timar, minst 2 t), graf for dei neste 48 timane (våttemperatur og
  lufttemperatur med grenselinjer, bakgrunn etter status, eigen liten nedbørsgraf) og **dag for dag**-oversikt.
  Trykk eller dra i grafen for å lese av kvar time. Trykk **Vêr** igjen (eller ✕) for å lukke.
- **Nytt:** overlayet stoppar ingenting – GNSS, måling, spor, økt og verktøylinja går vidare under (testa: sporet voks
  frå 36 til 65 punkt medan overlayet var ope, og Zoom ut fungerte). DEMO-/TEST-merket blir flytt så det alltid synest.
- **Nytt:** `ver.py` hentar **MET Norway Locationforecast 2.0** (gratis, CC BY 4.0) via SNOWMAN-tenesta
  (`/api/weather`), reknar ut **våttemperatur etter Stull (2011)** og klassifiserer kvar time. MET sine vilkår blir følgde:
  eigen User-Agent, maks 4 desimalar, nytt oppslag først når «Expires» er passert, og If-Modified-Since.
- **Nytt:** **offline først** – siste varsel blir lagra i `data/ver-cache.json` og vist med alder når nettet manglar.
  Utan lagra varsel står det tydeleg at SNOWMAN ikkje får kontakt med api.met.no; resten av SNOWMAN er urørt.
- **Nytt:** grensene kan stillast inn nedst i overlayet (standard godt ≤ −5 °C, marginalt ≤ −2 °C våttemperatur,
  maks vind 12 m/s). Lagra i førarskjerm-innstillingane (`wxGood`, `wxMarg`, `wxWind`) og loggførte ved endring.
- **Nytt:** i **Demo** blir oppdikta vêrdata viste, merkte «DEMO – OPPDIKTA VÊRDATA, IKKJE VARSEL». Dei blir aldri
  lagra som ekte varsel.
- **Avgjerd:** prototypen brukar berre Locationforecast (ingen registrering eller nøklar). Observasjonar frå
  stasjonar (Frost, Strandafjellet), vegvêr frå Statens vegvesen, webkamera og snøanslag med vind er neste steg
  (VEGEN-VIDARE kap. 13).
- **Kvifor:** eigaren ville ha forhold for snøproduksjon i SNOWMAN, som eit overlay som kan opnast og lukkast med éin
  knapp utan at noko anna stoppar.
- **Testa:** med `simuler-leica.py` (isolert kopi), demo og utan nett (MET ikkje nåbar frå testmaskina), og mot ein lokal
  testteneste som svarar som MET: rett tolking, mellomlagring til «Expires», If-Modified-Since, og lagra varsel når nettet
  forsvinn. Ingen JavaScript-feil. Skjermbilete i `docs/prototypar/ver/`.

## 2026-10-08

### Dokumentasjon – eksempel på alle rapportane (`docs/eksempel-rapportar/`)
- **Nytt:** eksempel på dagsrapport som PDF med trasear og utan trasear, CSV til Excel og ein feltlogg (zip),
  med `README.md` som forklarer kvar fil og kvar ein finn ho i SNOWMAN. Alle er laga med oppdikta eller simulerte data
  og tydeleg merkte («EKSEMPEL – oppdikta data, ikkje ekte målingar» øvst og nedst i PDF-ane; feltloggen er frå
  simulatoren og merkt simulert).
- **Nytt:** `pc/v1.6/lag-eksempel.py` lagar eksempelrapportane på nytt i ei eiga mappe (data/ til SNOWMAN blir ikkje
  rørt). `pdfrapport.build` har fått valfri merknad (`note`) for slike eksempel.
- **Kvifor:** eigaren ville sjå eksempel på alle rapportane ein kan ta ut av SNOWMAN.

### PC-prototype v1.6.67 – snødjupne i farger på karta i rapporten, «Tal» først i knapperekkja
- **Nytt:** karta i rapporten (i SNOWMAN og i PDF-en) er farga etter **målt snødjupne** i fresbreidda – same fargar og
  intervall som på kartet (Innst. › Snøintervall) – med **fargeskala** under kartet. Trakka utan måling er lyseblått,
  ikkje trakka del av ein trasé er grått. Siste køyring gjeld der spor overlappar. Finst det berre simulert snø, står
  det «SIMULERT SNØ (TEST) – ikkje ekte måling».
- **Endra:** knappen **«⏱ Tal»** står no lengst til venstre, før «Snødjupne».
- **Kvifor:** eigaren: utan fargeskala er det vanskeleg å vite djupna på snøen i rapporten.
- **Testa:** rapport og PDF med og utan testtrasé (simulert snø, 1199 målte ruter, snitt 0,78 m), fargeskala under
  kvart kart. Ingen JavaScript-feil.

### PC-prototype v1.6.66 – rapporten som PDF (kart, trasear, økter, drivstoff)
- **Nytt:** knappen **⬇ RAPPORT SOM PDF** i Innst. › Rapport (ved sida av ⬇ CSV / EXCEL). PDF-en (A4) har samandrag,
  trasear med tid i traseen, kart per trasé (trakka grønt, ikkje trakka grått, berre TEST oransje, målestokk og nord) –
  eller kart over heile området om ingen trasear er lagde inn – økter og drivstoff. TEST/demo er merka i oransje.
  Skriven med eigen kode (`pdfrapport.py`, berre numpy), så det fungerer offline utan nye pakkar.
- **Nytt:** automatisk lagring skriv no både CSV og PDF til mappa (t.d. OneDrive).
- **Retta:** kartet over trakka område vart nesten tomt når det var køyrt på stader langt frå kvarandre (t.d.
  Fjellsætra og Sykkylven sentrum). No blir det delt i opptil 4 kart («Område 1 av 2»), kvart skore til det som er
  køyrt – både i SNOWMAN og i PDF-en.
- **Kvifor:** eigaren ville kunne laste ned kart, drivstoff og økter som PDF, i tillegg til CSV.
- **Testa:** PDF frå testdata (1 side; med testtrasé 2 sider), med drivstoff og økter (testdata), nedlasting frå
  knappen, automatisk lagring (CSV + PDF), deling av område (to område langt frå kvarandre → to kart). Ingen
  JavaScript-feil.

### PC-prototype v1.6.65 – breiare innstillingar ved å dra, og knapp for å skjule fart/kurs/spor/areal/tid
- **Nytt:** eit blått handtak på venstre kant av innstillingane. Hald og dra mot venstre, så blir panelet så breitt
  som der du slepp – høgst 50 % av skjermen. Dra heilt tilbake for fast plass (vanleg breidd). Kvar gong
  innstillingane blir opna, startar dei med vanleg breidd igjen. Fungerer med mus og finger.
- **Nytt:** knappen **«⏱ Tal»** nede slår av og på boksane FART, KURS, SPOR, AREAL og TID nede til venstre
  (trasé-ruta blir ståande når ein er i ein trasé). Valet blir hugsa.
- **Kvifor:** eigaren ville kunne gjere innstillingane breiare ved behov og ha meir kart synleg.
- **Testa:** 390 px → dra til x = 700 gir 668 px, dra langt til venstre stoppar på 684 px (50 % av 1368),
  dra tilbake gir vanleg breidd, lukk og opne gir vanleg breidd. «Tal» skjuler og viser boksane. Ingen JavaScript-feil.

### PC-prototype v1.6.64 – loggen hoppar ikkje til toppen medan ein les
- **Retta:** feltlogg-lista (Innst. › System) vart teikna på nytt kvart 2. sekund, så hendingsboksen hoppa tilbake
  til toppen medan ein las. No blir ingenting teikna på nytt om innhaldet er likt, og rulleposisjonen i boksen blir
  halden når nye linjer kjem. Står ein heilt nedst, følgjer boksen med nye linjer.
- **Retta:** hendingane i loggen som pågår blir no henta på nytt kvart 2. sekund, så nye feilmeldingar kjem fram
  medan boksen er open (før var lista frosen frå då ein opna ho).
- **Retta (same feil andre stader):** Kontroll-panelet (status, kontrollmålingar, kontrollpunkt) vart òg teikna på
  nytt kvart 2. sekund – no berre når noko er endra, og markørane på kartet blir ikkje teikna på nytt utan grunn.
  Då blir heller ikkje knappar bytte ut midt i eit trykk på berøringsskjermen. Andre panel har ikkje slik oppdatering.
- **Kvifor:** eigaren fekk ikkje lese feilmeldingane i loggen fordi teksten hoppa til toppen.
- **Testa:** hendingsboksen midt i (pos. 200) held seg etter 7 s og nye linjer kjem til (58 → 61); nedst følgjer
  boksen nye linjer (61 → 64). Ingen JavaScript-feil.

### Nytt app-ikon for SNOWMAN (skrivebord, oppgåvelinje og nettlesarfane)
- **Nytt:** moderne ikon med SNOWMAN-fjelltoppane (snøline, same form som logoen) som går ned i ei snøflate, og den
  nye tråkkemaskina sett ovanfrå (skjer med venger, belte, raudt førarhus, fres og gul finisher) med preparert spor
  bak. Dei små storleikane (16–32 px) er forenkla, så ikonet er tydeleg på skrivebordet.
- **Nytt:** `ikon/lag-ikon.py` lagar alle ikonfilene og logoen frå éi kjelde (`snowman.svg`, `snowman-enkel.svg`,
  `snowman-logo.svg`, `snowman.ico`, `snowman-256/512.png`, `vendor/snowman-icon.png`). `docs/LOGO.md` har filer,
  fargar og skrift, så ikon og logo kan følgje med vidare i utviklinga.
- **Merk:** Windows kan vise det gamle ikonet på snarvegen til ikon-mellomlageret blir oppdatert (omstart, eller køyr
  INSTALLER-WINDOWS.bat på nytt for å lage snarvegen på nytt).
- **Kvifor:** eigaren ønskte eit meir moderne ikon med den nye maskina og logoen med snø i fjella.

### PC-prototype v1.6.63 – skjermtastaturet kjem att etter bruk av ekte tastatur
- **Retta:** etter eit trykk på ein ekte tast (Surface-tastaturet) kom ikkje skjermtastaturet opp att når ein trykte
  på skjermen – det var sperra i 10 minutt. No opnar **kvart trykk med fingeren** i eit skrivefelt tastaturet igjen,
  også i feltet som alt har fokus. Ekte tastetrykk skjuler det framleis. Museklikk opnar det ikkje (AUTO).
- **Kvifor:** tastaturet til Surface kan vere kopla til og frå; då må skjermtastaturet kome att.
- **Testa:** trykk → synleg, ekte tast → skjult, trykk i same felt → synleg, ekte tast + trykk i anna felt → synleg,
  museklikk → ikkje synleg. Ingen JavaScript-feil.

### PC-prototype v1.6.62 – snu kartet med to fingrar, tastatur på skjermen, passord berre som stjerner
- **Nytt:** **vri med to fingrar** for å snu kartet (2D og førar-/horisontvising); knip zoomar som før. Rotasjonen
  startar først etter 12° vriing, så kartet ikkje snur seg når ein berre zoomar. **Under prep** går kartet tilbake til
  køyreretninga 12 s etter siste vriing («Kartet følgjer køyreretninga igjen»); utan prep blir det ståande til FØLG.
- **Retta:** å dra på eit snudd kart flytta kartet i feil retning (Leaflet reknar i skjermretning, kartet er rotert
  og skalert med CSS). No går kartet same vegen som fingeren (testa: 200 px til høgre → 201 px til høgre ved 45°).
- **Nytt:** **tastatur på skjermen** (`tastatur.js`, brukt i førarskjermen og på NTRIP-sida): norsk med æøå for
  tekst, talpanel for tal (komma blir punktum), eige siffer-panel for PIN. Kjem opp når ein trykkjer i eit skrivefelt
  med fingeren (AUTO), forsvinn ved ekte tastetrykk. Legg seg på motsett side av feltet, viser feltnamn og det som er
  skrive (prikkar for passord), er halvgjennomsiktig og kan dragast. Windows sitt eige tastatur blir halde unna.
  Innstilling i Innst. › System: AUTO / ALLTID / AV.
- **Endra:** PIN-spørsmåla for kioskmodus brukte nettlesaren sin `prompt()`, som ikkje kan brukast utan tastatur.
  No er det ein eigen boks med siffer-panel.
- **Endra (NTRIP-sida):** passordet er skjult medan ein skriv; **VIS PASSORD** viser det berre før ein har lagra.
  Etter LAGRE står det berre `********` – passordet er hugsa i SNOWMAN, men blir aldri sendt tilbake til skjermen.
  Trykkjer ein i feltet, kan ein skrive eit nytt; lèt ein det stå tomt, gjeld det gamle. Tenesta ignorerer felt som
  berre er stjerner.
- **Avgjerd:** eige tastatur i SNOWMAN i staden for Windows sitt berøringstastatur (fungerer i kioskmodus, dekkjer
  ikkje feltet, store tastar for hanskar, utan nett). Rotasjon også under prep med automatisk retur (val B).
- **Testa:** Chromium med simulert touch: vriing (8° = ingen rotasjon, 60° → 45° etter terskel), retur etter 12 s
  under prep, dra på snudd kart, talpanel (1,25 → måldjupne 1.25 lagra), tekst «Pb600 æøå» (tastaturet dekkjer ikkje
  feltet), ekte tast skjuler tastaturet, PIN-boks (1234), NTRIP-passord (skjult → VIS → lagra som stjerner).
  Ingen JavaScript-feil. Lokale testinnstillingar er sette tilbake.
- **Kvifor:** PC-en i maskina har berre berøringsskjerm; eigaren ville snu kartet med fingrane og kunne skrive inn
  verdiar utan tastatur, og at passordet berre skal synast som stjerner etter lagring.

### PC-prototype v1.6.61 – SNOWMAN-logoen slik eigaren har han
- **Endra:** logoen i toppfeltet er no eigaren sin: kvite fjelltoppar over «SNOWMAN» (rett, feit skrift) og
  «by Alpindata» i lyseblått under, teikna som SVG (skarp i alle storleikar). App-ikonet frå v1.6.60 er teke ut av
  toppfeltet igjen. Versjonen står etter «by Alpindata». Logoen er 72 px høg som før og blir mindre på smal skjerm.
- **Kvifor:** eigaren viste logoen slik han skal vere, og bad om å justere storleiken om han tok for mykje plass.

### PC-prototype v1.6.60 – SNOWMAN-logoen i toppen og meir luft til snødjupna
- **Endra:** toppfeltet på førarskjermen viser SNOWMAN-ikonet (tråkkemaskina framfor fjella, same som app-ikonet i
  `ikon/`) til venstre for «SNOWMAN by Alpindata», og det er meir luft (30 px) mellom namnet og snødjupneboksen.
  På smal skjerm blir ikonet mindre.
- **Kvifor:** eigaren ønskte meir luft mellom SNOWMAN og snødjupna, og logoen inn i toppen.
- **Testa:** nettlesar i 1368, 1920 og 680 px breidd.

### PC-prototype v1.6.59 – timeval for tidlegare flate, kart og tid per trasé i rapporten, sidetal på HUD
- **Nytt:** knappen «≋ Flate» nedst opnar ein meny: **AV · 3 · 5 · 10 · 15 · 24 · 48 · 72 t** – kor gammal flata som
  blir brukt til estimatet framfor maskina kan vere. Knappen viser valet («Flate 24 t»). Same val i Innst. › Kart.
  Standard er 24 t (før: fast 72 t). Valet kan endrast før og under «Start prep»; sporet du køyrer no er òg med.
- **Nytt (rapport):** ny kolonne **Tid** per trasé (tid med maskina inne i traseen, utan transport over 40 km/t og
  hopp i sporet), også i CSV-fila. Ny boks **«Kart per trasé»** med kart over kvar det er trakka (grønt), ikkje trakka
  (grått) og berre TEST (oransje), med målestokk og nord opp. Er ingen trasear lagde inn, viser **«Kart – trakka
  område»** heile området som er køyrt i prepareringsdøgnet (i fresbreidda; berre test blir vist oransje og merka TEST).
- **Nytt (HUD):** hovudtalet er framleis dagens målte snødjupne. På sidene:
  - venstre: **OVERFLATE SIDAN SIST ±x cm** (målt overflate no mot førre preparering same stad – nysnø, setning,
    snø flytt av skjeret), med alderen på førre preparering;
  - høgre: **SIST MÅLT HER ≈x m** (estimat, stipla ramme) når den direkte målinga manglar, t.d. utan RTK FIX;
  - nede: estimatet framfor maskina blir no vist også før «Start prep» når det kjem frå tidlegare flate.
- **Endra:** snøflateminnet hugsar overflata frå førre besøk i kvar rute (over 2 t mellomrom = ny preparering).
- **Avgjerd:** «soner» i rapporten = trasear lagde inn på kartet. Innkøyring i forbodne område blir ikkje vist i
  rapporten (eigaren). Ordet er «spor», ikkje «lane».
- **Testa:** `testsnoflate.py` (OK), einingstest av førre besøk (+12 cm etter 20 t) og «sist målt her» (0,80 m, 20 t);
  simulert GNSS over testterrenget: menyen (3 t → AV → 24 t under prep), estimat på HUD etter prep, rapport med og
  utan testtrasé, HUD-sidetala med testdata. Ingen JavaScript-feil. Testlag, testtrasé og testminne er sletta.
- **Kvifor:** eigaren ønskte timeval for estimatet, kart over kvar det er trakka per trasé i rapporten, og estimert
  snødjupne frå førre preparering på HUD-en – med dagens målte snødjupne som hovudtal.

### PC-prototype v1.6.58 – estimat framfor maskina frå tidlegare trakka overflate (snøflateminne)
- **Nytt:** SNOWMAN hugsar snøoverflata der maskina har køyrt (`snoflate.py`, `data/snoflate.json`, ruter på 1 × 1 m,
  7 døgn). Ved neste preparering blir snødjupna framfor maskina estimert frå denne overflata: overflata følgjer den
  store forma på bakken, men bekkar, groper og kular frå terrengmodellen blir rekna med under ei planert flate.
  Eit gjenfylt bekkefar blir då estimert djupt sjølv om ein berre har køyrt på kvar side av det.
- **Nytt:** knappen **«≋ Tidl. flate»** nedst slår dette av og på (også i Innst. › Kart, med status, forklaring og
  «Gløym tidlegare overflate» t.d. etter mykje nysnø). Av = som før: estimatet byggjer berre på målingane i økta.
- **Nytt:** estimatboksen viser «FRAMFOR · ESTIMERT · TIDL. FLATE» og alderen på flata («flate 18 t gammal»), også på
  HUD-en. Det er alltid merka som estimat. Berre flate under 72 t blir brukt. Demo brukar det ikkje; simulert
  mottakar lagrar og brukar berre test-flate (blandar aldri test og ekte).
- **Avgjerd (modell):** `djupne = r(x) + Tg(x) − terreng(x)`, der `Tg` er glatta terreng (±6 m) og `r = overflate − Tg`
  for kvar lagra måling. Direkte interpolasjon av overflata vart prøvd først og forkasta: i 14° helling gav ho opptil
  0,7 m feil framfor maskina.
- **Testa:** `testsnoflate.py` (syntetisk bakke med bekkefar og kul): planert overflate – snittavvik 0,5 cm, midt i
  bekken 1,91 m mot fasit 1,92 m (gamle metoden 1,25 m). Ikkje planert snø (snøen følgjer terrenget) – den nye metoden
  bommar med opptil 0,65 m, den gamle treffer; difor av/på-knappen. Simulert GNSS over testterrenget
  (`simuler-leica.py --terreng`, `--simulert`): minnet blir fylt, estimatet kjem på 0,07 s, knappen byter mellom
  metodane, ingen JavaScript-feil. Testlag og testminne er sletta etterpå.
- **Kvifor:** eigaren påpeikte at terrenget ser annleis ut etter planering (slettare, bekkar og kular forsvinn) og
  ville teste i v1.6 korleis SNOWMAN skal tolke overflata, med ein knapp for å slå det av og på.

### PC-prototype v1.6.57 – all tekst synest i vallistene i Rapport og Historikk
- **Retta:** tekstane i vallistene vart kutta. Rapport: feltet heiter no «Prepareringsdøgn (12–12)», og lista viser
  berre datoen («08.10.2026») i staden for «08.10.2026 kl. 12 – neste dag kl. 12». Historikk: «Vel økt (dato, starttid
  og type)» står over ei vallist i full breidde, med tekst som «08.10.2026 kl. 17:20 – KØYRING» (24-timars klokke).
  Trakka område: «Periode» står over ei vallist i full breidde, og første valet heiter «Prepareringsdøgn (12–12)».
- **Kvifor:** eigaren såg at ikkje all tekst synest i rubrikkane, og ønskte «Prepareringsdøgn (12-12)».
- **Testa:** nettlesar med lagra økter – Rapport og Historikk, all tekst synest. Ingen JavaScript-feil.

### PC-prototype v1.6.56 – Målprofil forklart, Avslutt sist, eigen knapp for kontroll på barmark
- **Endra:** Innst. › Målprofil har ei kort forklaring øvst («✓ PÅ MÅL», raudt under, blått over), tydelege namn på
  felta (Måldjupne, Toleranse ±, Demo-snødjupne – «berre for DEMO-knappen, aldri ei ekte måling») og ein boks
  «ℹ Kvar målprofilen blir brukt» (HUD-en alltid; førarskjermen i trasé; traseen si eiga måldjupne gjeld føre).
  Demo-snødjupna blir vist med to desimalar.
- **Endra:** «⏻ AVSLUTT SNOWMAN» er flytt frå overskrifta til sist i knapperekkja, etter System.
- **Nytt:** Innst. › Kontroll har knappen **KONTROLL PÅ BARMARK (0 m SNØ)**. Han lagrar ei kontrollmåling med 0 m snø
  (etter stadfesting) og merknaden «Barmark». «Kjend snødjupne her» heiter no «Snødjupne målt med snøsonde rett under
  antenna (m)», og knappen LAGRE MED SNØSONDE. Ei kort forklaring øvst seier kva ein gjer på barmark og på snø.
- **Kvifor:** eigaren syntest Målprofil ikkje var forklart, at «Kjend snødjupne» var uklart, og ønskte Avslutt sist og
  ein eigen knapp for kontroll på barmark.
- **Testa:** nettlesar – begge panela, og at barmark-knappen sender 0 m med merknad og snøsonde-knappen sender den
  innskrivne djupna. Ingen JavaScript-feil.

### PC-prototype v1.6.55 – same tråkkemaskin i 3D-terreng og frontrute
- **Endra:** 3D-modellen av maskina har same utsjånad og mål som 2D-teikninga frå v1.6.54: belte med slitebane og
  runde endar, raudt karosseri, førarhus med frontrute, sidevindauge, tak og varsellys, motorlokk med rister, fresbom,
  raud fres, gul finisher og gule sideflapsar, og grått skjer med venger, ribber og skyvearmar. GPS-antenna (grøn) og
  eventuell antenne 2 (blå) står på taket.
- **Endra:** modellen står no med **GPS-antenna i posisjonen** (etter «Antenne framfor midten av beltet» og «til sida»),
  slik som på kartet. Før stod han med eit fast punkt i posisjonen.
- **Endra:** i frontrutevisinga er skjeret grått som på maskina (før gult). Det er framleis halvgjennomsiktig, så
  snøfargane framfor skjeret synest gjennom plata. Berre skjeret og skyvearmane er synlege der, som før.
- **Kvifor:** eigaren ønskte same tydelege maskin i 3D-modellen og frontruta som i 2D.
- **Testa:** simulert GNSS over testterrenget (`simuler-leica.py --terreng`, testlag lagt inn og sletta etterpå):
  3D-terreng bak maskina og frontrute. Ingen JavaScript-feil.

### PC-prototype v1.6.54 – tydeleg tråkkemaskin på kartet, i Maskin og i Kalibrering
- **Endra:** maskinteikninga på kartet er ny og tydelegare (ovanfrå, front opp): frontskjer med venger, belte med
  slitebane, raudt førarhus med frontrute og tak, motorlokk, fresbom, fres og gul finisher. Ho er teikna i meter etter
  maskinmåla (frontskjer, maskinbreidde og fres), så breiddene stemmer med kartet. Målpilene (t.d. «5,5 m») ligg i
  teikninga. Teikninga er meir dekkjande enn før (92 % mot 58 %), og ho er aldri mindre enn 90 px.
- **Endra:** **GPS-antenna står no midt i posisjonen** på kartet, og maskina blir teikna rundt ho etter «Antenne framfor
  midten av beltet» og «til sida». Før stod midten av teikninga i posisjonen.
- **Nytt:** Innst. › Maskin viser maskina med mål (Frontskjer, Maskin, Fres). Teikninga følgjer med medan ein skriv, og
  viser full breidde eller innkøyrd etter ARBEIDSSTILLING.
- **Nytt:** Innst. › Kalibrering viser maskina med GPS-antenna (grøn) og eventuelt antenne 2 (blå), og eit kryss for
  midten av beltet (nullpunktet). Nytt val «Tal på GPS-antenner» (1 eller 2) med plassering av antenne 2.
- **Avgjerd:** antenne 2 er førebels **berre til informasjon** (teikninga). SNOWMAN brukar framleis éin posisjon frå
  mottakaren. Lengdene i teikninga er skjematiske (PB600-klasse); berre breiddene er eigarens mål.
- **Kvifor:** eigaren ønskte maskina tydeleg som på førebiletet hans, med måla synlege i innstillingane og plasseringa
  av GPS-antenna(ne) synleg under kalibrering.
- **Testa:** simulert GNSS (`simuler-leica.py --terreng`): kart ved zoom 19/20, 3D-vising, Maskin- og Kalibrering-panelet
  med 1 og 2 antenner. Ingen JavaScript-feil.

### Dokumentasjon – PB600-sporet lagra i vegplanen
- **Nytt:** `docs/VEGEN-VIDARE.md` kap. 12 samlar CAN/J1939-sporet for PB600: kvar vi står, kva data som truleg finst
  utan ekstra sensorar, neste steg for eigaren og plan for `maskindata`-modulen. Vegplan-lina «Seinare – CAN-bus»
  peikar no hit. Detaljane står framleis i `docs/PB600-CAN.md`.
- **Avgjerd:** sporet er ikkje plassert i nokon versjon enno – det ventar på generasjon, chassisnummer og Planbuch.
- **Kvifor:** eigaren bad om at sporet blir lagra i dokumentasjonen.

### Dokumentasjon – PB600: maskina er truleg frå ca. 2020
- **Endra:** `docs/PB600-CAN.md` fekk kap. 1b. Eigaren meiner maskina er frå rundt 2020. Den nye PB600 med
  **Cummins X12 / Stage V** og iTerminal kom i oktober 2018, så maskina er truleg av den generasjonen og ikkje
  OM 460-generasjonen som instruksjonsboka i kap. 2 gjeld. Nytt open punkt 0: stadfest generasjonen (motor, skjerm,
  typeskilt).
- **Kvifor:** generasjonen avgjer kva Planbuch, motorstyring og J1939-meldingar som gjeld.

### Dokumentasjon – forundersøking PB600 SCR CAN/J1939 (ingen kode)
- **Nytt:** `docs/PB600-CAN.md` – kva som er kjent om maskindata frå PistenBully 600 SCR (ca. 2012–2018): motor
  (OM 460 LA Tier 4i), CAN-overvaking og lengdemåling i fresedjupn- og løftesylinder (frå eldre instruksjonsbok),
  standard J1939-meldingar som truleg kan brukast, metode for å finne proprietære signal, val av USB-CAN-adapter,
  tryggleiksreglar og plan for ein `maskindata`-modul. Eigaren si liste med 15 punkt står som open-punkt-tabell.
- **Avgjerd:** alt blir merkt **[D]** dokumentert / **[S]** standard J1939 / **[O]** må observerast / **[H]** hypotese /
  **[E]** eigaren sine funn. Pinout, CAN-ID-ar og signal blir aldri gjetta.
- **Avgjerd:** SNOWMAN skal berre lytte på CAN (lyttemodus, ingen sendekode). Tilrådd adapter: PEAK PCAN-USB
  opto-decoupled (IPEH-002022). Kvaser Leaf Light HS v2 er utelukka (manglar lyttemodus); ELM327 blir ikkje brukt.
- **Avgjerd:** ingen programmering før Planbuch/diagnosekontakt for rett chassisnummer er funne.
- **Kvifor:** eigaren vil ha maskindata (fres, drivstoff, motor) inn i SNOWMAN utan ekstra sensorar, og første
  prioritet var å finne rett dokumentasjon.

## 2026-10-07

### PC-prototype v1.6.53 – Rapport, Drivstoff, Kontroll og Historikk tek mindre plass
- **Endra:** same prinsipp som feltlogg-lista (v1.6.51) i resten av innstillingane – lister og lange forklaringar ligg i
  samanfaldbare boksar med ei kort samandragslinje, og blir opna ved behov (opne/lukka blir hugsa medan SNOWMAN er open):
  - **Rapport:** «Samla» står framme; **Trasear** (tal · snitt % preparert), **Økter** (tal · tid · daa) og **Drivstoff**
    (tal fyllingar · liter) er samanfalda. **Automatisk lagring** er ein boks med status i overskrifta («PÅ · sist …»),
    og dei to forklaringane er samla i «ℹ Om rapporten og automatisk lagring».
  - **Drivstoff:** «Fyllingar (N)» med éi linje per fylling (`07.10 21:30 · 180 l · 16,7 l/t · 0,85 l/daa · ✕`);
    forklaringa i «ℹ Slik blir forbruket rekna».
  - **Kontroll:** «Kontrollmålingar (N)» og «Kontrollpunkt (N)» med éi linje kvar (avvik i farge, ✕ slett, ⌖ vis på kart);
    skjemaet for nytt kontrollpunkt ligg i «＋ Legg til kontrollpunkt»; forklaringa i «ℹ Slik gjer du ei kontrollmåling».
  - **Historikk:** økta på to linjer, knappane SPEL AV / SAMLA / STOPP og VIS TRAKKA OMRÅDE / SKJUL side om side,
    forklaringa i «ℹ Om trakka område».
- **Kvifor:** eigaren ønskte at rapportar og lister ikkje skal ta for stor plass. Panela er no 40–55 % lågare
  (Rapport 1068 → 453 px, Drivstoff 817 → 467, Kontroll 979 → 439, Historikk 776 → 482 med testdata).
- **Testa:** testdata (3 økter, 3 fyllingar) – alle fire panela før/etter i nettlesar, ingen JavaScript-feil.

### PC-prototype v1.6.52 – meir i feltloggen for feilsøking
- **Nytt (1) – snødjupnestatus:** kvar gong statusen endrar seg (t.d. «OK → NEGATIVE – sjekk høgdesystem», «OK →
  Utanfor terrengmodell») blir det skrive i loggen med høgd, overflate, terrenghøgd, råverdi og terrenglag i augneblinken.
  Statusar som tyder på feil oppsett blir merkte FEIL.
- **Nytt (2) – korreksjonane i mottakaren:** CSV-fila har tre nye kolonnar: `korr_alder_s` og `base_id` frå GGA (viser om
  mottakaren faktisk brukar korreksjonane, og frå kva base) og `ntrip` (tilkopla 1/0).
- **Nytt (3) – endra innstillingar:** «Innstilling endra (kalibrering): antZ 2.8 → 10.0», tilsvarande for NTRIP/mottakar
  og førarskjermen (breidder, mål, visingar, 3D-detalj …). **Passord og brukarnamn blir aldri skrivne** – berre «endra».
- **Nytt (4) – programfeil:** JavaScript-feil i førarskjermen (med fil, linje og dei første linjene av kallstakken, maks
  10 per minutt) og ubehandla feil i trådane i tenesta, med kvar i koden feilen oppstod.
- **Nytt (5) – handlingar:** Start/Stopp prep (med distanse og tid), Demo starta/stoppa, Reset spor (knappen),
  kontrollmåling med avvik, justert høgdekorreksjon, drivstoff registrert, og når skjermkortvernet set ned 3D-detaljen.
- **Nytt (6) – oppstartsblokk** når loggen startar: versjon, operativsystem, Python, heile kalibreringa, helling,
  mottakarport, NTRIP-oppsett **utan passord**, aktive terrenglag med oppløysing, maskin- og fresbreidder, og skjerm/
  skjermkort/nettlesar frå førarskjermen.
- **Avgjerd (eigaren):** punkt 7–10 vart arkiverte til seinare (sjå under).
- **Arkivert til seinare (ikkje laga):**
  7. Terreng: maskina køyrer inn i/ut av eit terrenglag, eller byter lag.
  8. Nett: internett borte/tilbake, feil ved eksport av rapportar.
  9. Klokke: skilnad mellom PC-klokka og GNSS-tida (feil klokke gir feil prepareringsdøgn).
  10. Yting kvart minutt: minne og CPU i tenesta, biletfart i 3D, ledig diskplass.
  Òg ført opp som «kan vente»: HUD tilkopla/fråkopla, batteri/straum på Surface-en.
- **Testa:** simulator med testterreng: oppstartsblokka, antZ 2,8 → 10 → 2,8 gav NEGATIVE og tilbake til OK med tal,
  NTRIP-endring utan passord i loggen (sjekka at passordet ikkje finst i nokon loggfil), Start/Stopp prep frå skjermen,
  JavaScript-feil og ubehandla feil kom i loggen, CSV med korreksjonsalder 1.0 og base 0001.

### PC-prototype v1.6.51 – feltloggane: kompakt liste, feil og hendingar
- **Endra – lista i Innst. › System › Feltlogg** tek mykje mindre plass:
  - **Samanfalda (B):** éi linje «Loggar: N stk · X MB · ⚠ N feil ▸ Vis» til ho blir opna.
  - **Per dag (C):** «07.10.2026 · 3 loggar · 12 MB · ⚠ 3» – nyaste dagen open, dei tre siste dagane synlege, «Vis alle»
    for resten, og **⬇ dag** lastar ned alle loggane frå dagen i éi zip.
  - **Éi tynn linje per logg (A):** `21:30–22:05 · 35 min · 1,2 MB · 97 % FIX · ⚠ 3 · Hendingar · ⬇`.
  - **Nesten tomme loggar (D)** (under 10 kB, t.d. oppstart utan mottakar) blir skjulte og sletta etter 7 dagar –
    men aldri om dei har feil.
- **Nytt – Hendingar:** knappen viser hendingar og feil i loggen rett i SNOWMAN (feil i raudt), utan å laste ned.
- **Nytt – fleire hendingar i loggen:** endring i fix-type (t.d. «RTK FIX → RTK FLOAT», feil når FIX blir mista),
  «Mottakaren har slutta å sende posisjon» og «Posisjon er tilbake», NMEA med feil sjekksum (maks éi linje per minutt),
  GGA som ikkje kunne tolkast. Feil blir merkte «FEIL:» og talde (NTRIP-feil, mottakarfeil, avviste endringar m.m.).
- **Nytt – samandrag per logg** (`.json` ved sida av loggen, òg med i zip-fila): start, slutt, linjer, posisjonar,
  hendingar, feil og del av tida med kvar fix-type.
- **Testa:** falsk mottakar (FIX → FLOAT → FIX, feil sjekksum, 6,5 s utan GGA): alle hendingane kom i loggen med rett
  merking; gammal tom logg sletta, ny tom skjult; dag-zip; lista i nettlesar (lukka/open, hendingar) utan JavaScript-feil.

### Dokumentasjon – førarinnlogging, personvern, oppsummering og loggliste ført inn i vegplanen
- **Nytt:** `docs/VEGEN-VIDARE.md` kap. 10: førarinnlogging (namneknappar, førar-PIN 1234 som må endrast første gong,
  roller førar/administrator), førar knytt til økter/loggar/rapportar, personvern (arbeidsmiljølova kap. 9, slettefrist,
  modus utan namn), oppsummering av preparering med kart og PDF (drivstoff tydeleg merka estimert), og kompakt
  feltlogg-liste (A–D).
- **Avgjerd (eigaren):** blir lagt i ein seinare versjon, mest aktuelt v1.9.1 eller v2.0.1 – ikkje no. Førarar kan både
  leggje seg til sjølv på startskjermen og bli lagde til av administrator.
- **Avgjerd/tilråding:** administrator-PIN blir ikkje skriven i koden eller dokumentasjonen (repoet er offentleg); han
  blir laga ved første oppstart på kvar maskin.

### PC-prototype v1.6.50 – «Framfor · estimert» på HUD
- **Nytt:** HUD-en viser no snødjupna framfor maskina (6–30 m) saman med målt snødjupne: «FRAMFOR · ESTIMERT ≈0,51 m,
  minst 0,47 m» i stipla gul ramme nedst, mellom fart og kurs. I demo står det «(DEMO)». Same estimat som på
  førarskjermen; blir berre vist når maskina preparerer (eller demo går) og det finst målingar i nærleiken, og forsvinn
  når «Snødjupne framfor» er slått av.
- **Avgjerd:** estimatet er tydeleg mindre enn den målte snødjupna og alltid merka ESTIMERT med ≈ og stipla ramme, så det
  aldri kan forvekslast med måling (CLAUDE.md).
- **Testa:** demo i 25 s: HUD fekk estimatet (≈1,00 m, minst 0,91) og viste det merka; borte etter stopp; ingen
  JavaScript-feil. Skjermbilete av HUD (spegla) kontrollert.

### PC-prototype v1.6.49 – låst kart (nord opp) øydela 3D og frontrute
- **Retta:** Når kartet vart låst (kompasset «LÅST» / Kartretning nord opp) i 3D-terreng eller frontrute, vart 2D-kartet
  og 2D-sporet teikna **oppå** 3D-biletet: grøne strekar/felt framfor maskina i 3D, og i frontrute kunne heile
  biletet bli eit flatt 2D-kart der maskina ikkje synest. Årsak: låst kart har `transform: none`, og då mista
  kartflata sitt eige teiknelag, så kartlaga til Leaflet (z-index 200–700) kom over 3D-flata. Kartflata har no alltid
  eige teiknelag (`isolation: isolate`). Feilen har truleg vore der sidan 3D kom; han synte seg no med detaljflata.
- **Testa:** demo på testterreng, 3D og frontrute med låst kart før/etter (skjermbilete): ingen 2D-lag over 3D etter
  rettinga. Kart- og førarvising med låst kart som før. Ingen JavaScript-feil.

### PC-prototype v1.6.48 – sju feil i GNSS/NTRIP-delen retta (frå kodegjennomgang)
Eigaren fekk ein kodegjennomgang av `snowman_pc.py`, `ntripklient.py` og `rtcm.py` i ei anna Claude-økt. Alle sju
funna vart kontrollerte mot koden, stadfesta og retta her. Ingen endring i førargrensesnittet.
- **Retta (1) – HUD viste gamle GNSS-data som ferske:** alderen vart rekna frå siste oppdatering av *noko* i statusen
  (også NTRIP kvart sekund). Sluttar mottakaren å sende medan Bluetooth-porten står open, viste HUD «RTK FIX» og siste
  snødjupne utan stans. No blir alderen rekna frå siste tolka GGA (`gga_time`); etter 5 s går HUD bort frå GNSS med
  årsaka «Mottakaren har slutta å sende posisjon». Førarskjermen tømmer òg snødjupna («GNSS HAR STOPPA»), og NTRIP-sida
  viser «INGEN NY POSISJON PÅ N s».
- **Retta (2) – NMEA-sjekksum:** linjer med feil sjekksum blir forkasta før dei går inn i snødjupna eller blir sende til
  casteren, og blir talde på NTRIP-sida. **Avgjerd:** linjer *utan* sjekksum blir godtekne (nokre eldre mottakarar sender
  ingen) men talde, så SNOWMAN ikkje sluttar å verke med slike mottakarar.
- **Retta (3) – skriving til mottakaren kunne henge NTRIP:** `write_timeout=1` på porten, eigen feilhandtering for
  skrivinga, og feilen blir meld som mottakarfeil («Serial: …») utan at NTRIP-sambandet blir rive ned.
- **Retta (4) – «Serial: TILKOPLA» vart ståande** etter at porten var lukka eller sett til tom.
- **Retta (5) – falske FEIL i RTCM-vurderinga:** «Ventar på posisjonen til basen» dei første 30 s før 1005/1006 (FEIL
  først etter det), og byte blir talde per oppkopling, så «ikkje RTCM 3» ikkje blinkar etter kvar ny oppkopling.
  (Feilane kom med v1.6.39.)
- **Retta (6) – NTRIP Auto:** prøver no NTRIP 2 også når casteren tek imot sambandet men aldri svarar på NTRIP 1, og
  lukkar sambandet ved feil.
- **Retta (8) – tryggleik:** endringar (POST) blir berre godtekne frå SNOWMAN sine eigne sider (127.0.0.1/localhost på
  same port). Før kunne ei anna nettside i nettlesaren på PC-en byte caster medan passordet stod lagra, slik at
  innlogginga vart send til ein annan server. Avviste forsøk blir loggførte.
- **Testa:** einingstestar (sjekksum rett/feil/utan, RTCM-vurdering før/etter 1005 og etter nullstilling); falsk caster
  og falsk mottakar: feil NMEA forkasta, ingen FEIL over fleire ned-/oppkoplingar, HUD går frå GNSS 6 s etter at GGA
  stoppar og tilbake når ho kjem att, mottakar som ikkje les → «Serial: … Write timeout» medan NTRIP held fram,
  POST frå framand side 403 / frå SNOWMAN 200, tom port → AV, stille NTRIP 1 → tilkopla med NTRIP 2 etter 11 s;
  førarskjerm og NTRIP-side lagrar som før (både 127.0.0.1 og localhost); `simuler-leica.py --terreng` mot fasit med
  alle tre høgdeval (snitt innan ±1 cm).

### PC-prototype v1.6.47 – simulatoren viser snødjupne også med Kartverket-geoiden
- **Retta:** Testmodus (oppstartsval 3, simulert mottakar) viste ikkje snødjupne, berre «FEIL – SJEKK HØGDESYSTEM/
  KALIBRERING». Simulatoren sende NN2000-høgd med fast geoidehøgd 40,0 m. Med høgdevalet «Rå GPS-høgd → Kartverket-modellen»
  (som er rett for Zenith-en og var lagra frå feltprøva) vart høgda då ca. 5 m for låg, og SNOWMAN meinte maskina stod
  under terrenget. No sender simulatoren geoidehøgda frå Kartverket-modellen der maskina er, som ein ekte mottakar.
- **Kvifor:** testmodus skal fungere med same kalibrering som feltoppsettet, så ein slepp å endre innstillingar for å teste.
- **Testa:** `simuler-leica.py --terreng` mot fasit med alle tre høgdevala: NN2000 −0,2 cm, Kartverket-modellen +0,1 cm,
  fast tal (44,77) −1,0 cm i snitt (maks 3 cm).

### PC-prototype v1.6.46 – automatisk vern for svake skjermkort i 3D
- **Nytt:** Dei første 10 sekunda i 3D/frontrute (etter 2 s oppvarming) måler SNOWMAN tida per bilete. Klarer skjermkortet
  under ca. 15 bilete i sekundet, blir **3D-detalj nær maskina sett eitt steg ned** (HØG → NORMAL → AV), og føraren får
  melding: «3D-detalj sett ned til … – skjermkortet klarte berre ca. N bilete i sekundet. Kan endrast i Innst. › Kart.»
  Etter nedtrapping blir det målt på nytt, til farta held eller detaljen er AV.
- **Avgjerd:** vernet går berre ned, aldri opp. Vel føraren nivå sjølv med knappen, gjeld valet resten av økta (ingen
  automatikk overstyrer føraren). Held farta, blir det ikkje målt meir den økta.
- **Avgjerd (eigaren):** full skjermkorttest per maskin blir lagd i v1.9/v2.0 saman med installasjonsrettleiinga
  (docs/VEGEN-VIDARE.md kap. 9).
- **Testa:** treg programvare-GPU (ca. 1 bilete/s): NORMAL → AV med melding etter ca. 14 s; når føraren har valt sjølv,
  blir nivået verande. Ingen JavaScript-feil.

### PC-prototype v1.6.45 – skarpare spor og terreng i 3D og frontrute
- **Endra (steg 1):** teksturane i 3D blir filtrerte med det høgaste skjermkortet klarer (anisotropi, vanlegvis 16 i staden
  for 4), så spor og kurver held seg skarpe når ein ser langs bakken. «Snødjupne framfor»-estimatet blir teikna i full
  oppløysing (25 cm i staden for 50 cm) – **skraveringa er uendra**, så estimatet ser framleis aldri ut som måling.
- **Nytt (steg 2):** eiga **detaljflate ±40 m rundt maskina** med skarp tekstur (12 eller 16 pikslar per meter mot 4 elles):
  sporkantar og høgdekurver framfor skjeret er knivskarpe i 3D og frontrute. Flata følgjer maskina og blir teikna på nytt
  kvar ca. 14 m (ca. 5 ms). Teksturen blir sendt til skjermkortet maks 5 gonger i sekundet.
- **Nytt:** knapp i Innst. › Kart: **3D-DETALJ NÆR MASKINA: HØG / NORMAL / AV** (standard NORMAL). Blir 3D tregt på
  maskina, vel NORMAL eller AV.
- **Avgjerd (eigaren):** steg 1 + 2 med moglegheit for å justere/slå av. Testa i testkopi først (bilete før/etter vist og
  godkjent).
- **Testa:** simulert GNSS (`simuler-leica.py --terreng`) med testterreng, prep i gang, 3D og frontrute, alle tre nivå
  vekselvis utan JavaScript-feil; skjermbilete samanlikna. Biletfrekvens på Surface-en er ikkje målt (testmaskina har
  ikkje skjermkort).

### Dokumentasjon – 3D-test lagra som mogleg framtidig versjon (ingen endring i SNOWMAN)
- **Nytt:** `docs/VEGEN-VIDARE.md` kap. 8 med testresultat for trakka område i 3D, bakgrunnskart drapert på 3D-terrenget
  og større 3D-område. Prototypen er lagra i `docs/prototypar/3d-trakka-og-kart.py` (blir ikkje brukt av SNOWMAN).
- **Avgjerd (eigaren):** test først, så spørsmål – og etter testen: *ikkje gjer endringar no*, ta vare på det som mogleg
  framtidig versjon. PC-versjonen er framleis v1.6.44.

### PC-prototype v1.6.44 – fartsgrensa for preparering er 40 km/t
- **Endra:** Grensa for kva som blir rekna som transport, er heva frå 25 til **40 km/t** (trakka område, prosent per trasé,
  areal og prep-tid i rapporten, og avspeling i fresbreidd).
- **Avgjerd (eigaren):** Ei trakkemaskin kan av og til gå fort, så 25 km/t kunne ta bort ekte preparering. 40 km/t held
  framleis bilkøyring (som feltprøva 2026-10-06, 50–60 km/t) utanfor.
- **Testa:** syntetiske økter – biltur i 54 km/t er framleis ikkje med, arealet er uendra.

### PC-prototype v1.6.43 – trakka område i Historikk, avspeling i fresbreidd, transport blir ikkje preparert areal
- **Nytt – TRAKKA OMRÅDE (Innst. › Historikk):** vel periode (dette prepareringsdøgnet, siste 24 t, 3, 7 eller 30 døgn,
  eller alt) og trykk VIS TRAKKA OMRÅDE. Alt som er køyrt blir vist som flate i **den fresbreidda kvar økt vart køyrd med**,
  farga etter kor lenge sidan det sist vart køyrt (under 6 t, 6–24 t, 1–3 døgn, eldre), med forklaring. Under står trakka
  areal i daa (overlapp tel éin gong), tal på økter og tidsrommet. Demo/test er berre med når ein kryssar av for det, og blir
  då merka TEST. Rekna ut i SNOWMAN-tenesta som eitt bilete, så kartet ikkje blir tregt sjølv med mange økter.
- **Nytt – VIS VALD ØKT SAMLA:** heile den valde økta på ein gong, i fresbreidd.
- **Endra – avspeling:** sporet blir teikna i fresbreidda (meter, følgjer zoomen), ikkje som ei tynn strek. Overlapp blir
  ikkje mørkare. Transport og hopp i sporet blir vist som tynn stipla linje. Avspelinga startar nær nok til å sjå breidda.
- **Endra – transport:** strekningar køyrde fortare enn 25 km/t blir ikkje rekna som preparert – verken i trakka område,
  prosent preparert per trasé eller areal og prep-tid i rapporten. Køyrde km tek framleis med alt.
  (Avgjerd frå feltprøva 2026-10-06, der ein biltur gav 93,9 daa «preparert».)
- **Testa:** syntetiske økter (fire økter med ulik alder og breidd, ei med 1,8 km biltur): areal innanfor 4 % av fasit,
  biltur ikkje med, rett tal på økter per periode, demo berre med når valt; Historikk-fana i nettlesar utan JavaScript-feil,
  skjermbilete av trakka område og avspeling i fresbreidd kontrollert.

### PC-prototype v1.6.42 – NTRIP-sida viser at det er lagra
- **Endra:** Når ein trykkjer LAGRE / KOPLE TIL, skiftar knappen til «LAGRAR …» og så grøn «✓ LAGRA», og under knappen
  står «✓ Lagra kl. 11:38. Koplar til …». SNOWMAN følgjer så med på oppkoplinga i inntil 20 s og skriv anten
  «NTRIP tilkopla (NTRIP 1)» eller feilen (t.d. feil passord) i raudt. Lagring som feilar, blir vist som «LAGRING FEILA».
- **Endra:** Knappen er sperra i 2,5 s etter trykk, så fleire trykk ikkje sender fleire lagringar. Passordfeltet blir tømt
  etter lagring (passordet er lagra og står som «(uendra)»).
- **Kvifor:** Før kom det inga tilbakemelding, så det var lett å trykke fleire gonger utan å vite om det var lagra.
- **Testa:** i nettlesar mot simulert caster: tekst rett etter trykk, melding om tilkopla etter 3,5 s, ingen JavaScript-feil.

### PC-prototype v1.6.41 – NTRIP: vakthund, NTRIP 2 og liste over mountpoints
- **Nytt – vakthund:** kjem det ingen korreksjonar på 20 sekund (justerbart på NTRIP-sida, minst 5), koplar SNOWMAN opp på
  nytt av seg sjølv. Før kunne SNOWMAN vise «TILKOPLA» i det uendelege når mobilnettet hang utan at sambandet vart lukka,
  og maskina mista RTK FIX utan forklaring. Statusen viser «ingen korreksjonar på N s» medan det står på.
- **Nytt – NTRIP 2:** val av NTRIP-versjon (Auto / 1 / 2). **Auto** prøver NTRIP 1 først, akkurat som før, og NTRIP 2 berre
  når casteren avviser NTRIP 1. Feil passord og ukjent mountpoint blir ikkje prøvde på nytt med NTRIP 2. NTRIP 2-straumar
  med «chunked» overføring blir pakka ut før korreksjonane går til mottakaren. Statusen viser kva versjon som er i bruk.
- **Nytt – HENT MOUNTPOINTS:** hentar kjeldetabellen frå casteren og viser mountpoints med stad, format, satellittsystem,
  avstand frå maskina og type (enkeltbase/nettverk, «krev posisjon»). Klikk for å velje. Nærmaste base øvst.
  Brukarnamn/passord blir berre sende med til casteren dei er lagra for.
- **Endra:** NTRIP-koden er flytta til eigen modul (`ntripklient.py`). Ventetid før ny oppkopling er 10 s ved feil passord
  eller mountpoint (3 s elles), så kontoen ikkje blir sperra av mange forsøk. Caster kan no skrivast som «adresse:port».
- **Avgjerd:** NTRIP 1 er framleis standard (Auto) – gpsbase/TH og CPOS verkar som før. Kryptert samband (TLS) og
  reservecaster ventar til seriepakka (v2.0).
- **Testa:** einingstestar (chunked-utpakking med tilfeldige oppdelingar, kjeldetabell med avstand), falsk caster i tre
  modusar: NTRIP 1, berre NTRIP 2 (Auto går over til 2) og «stille» straum (vakthunden koplar opp på nytt), kjeldetabell
  over NTRIP 1 og 2, val av mountpoint på NTRIP-sida i nettlesar, og at passordet aldri blir sendt til nettlesaren.

### PC-prototype v1.6.40 – klarare tekstar i Innst. › Kalibrering
- **Endra:** Alle felt og hjelpetekstar i Kalibrering er skrivne om så det går fram kva som skal målast og kvifor:
  - «Antennehøgd: frå botnen av antennefestet ned til underkanten av belta», med hjelpetekst om å måle loddrett på flat mark og
    at antennehøgda i sjølve mottakaren (t.d. Zenith) då skal vere 0.
  - «Fast høgdeoffset» heiter no **«Høgdekorreksjon frå kontrollmåling – normalt 0»**, med forklaring på forteiknet. Same ord i
    Kontroll-fana (knappen JUSTER HØGDEKORREKSJON, stadfesting og melding), i statuslinja og i LES-MEG/FELTPROVE.
  - Høgdeval: spørsmålet «Kva høgd sender mottakaren?» med vala «Høgd over havet (NN2000) frå mottakaren»,
    «Rå GPS-høgd → Kartverket-modellen (tilrådd)» og «Rå GPS-høgd → fast tal (berre om modellen manglar)».
  - Helling: «Auto (tilrådd) – hellingsmålar i antenna om ho har», «Berre utrekna frå GPS og terreng», «Av»; «stamp/krenging»
    heiter no «fram/bak» og «side», òg i visinga av hellinga. Kortare forklaring.
  - Kalibreringsrutinen er ei nummerert liste (flat barmark → mål antennehøgd → kontrollmåling 0 på 2–3 stader → juster).
  - Ordet «referansepunkt» er bytt ut med «underkanten av belta» / «midten av beltet».
- **Endra:** Felta for antenne fram/bak og til sida er merka **«førebels berre til informasjon»** – dei blir lagra, men er
  ikkje med i utrekninga av snødjupne enno.
- **Endra:** Nedtrekksmenyane for høgd og helling går over heile breidda, så heile valet er synleg.
- **Kvifor:** Eigaren opplevde tekstane som uklare under feltprøva. Ingen utrekningar er endra.
- **Testa:** Kalibrering-fana opna i nettlesar (ingen JavaScript-feil), skjermbilete kontrollert.

### PC-prototype v1.6.39 – kontroll av RTCM-korreksjonane, og to feil i NTRIP-tilkoplinga retta
- **Nytt:** NTRIP-sida viser no om korreksjonane faktisk er gyldige: tal på gyldige RTCM 3-rammer (CRC-24Q-kontroll), CRC-feil,
  meldingstypar, kva satellittsystem basen sender, basestasjonen (ID frå 1005/1006) og **avstanden til basen**, og ei kort
  vurdering («OK: gyldige korreksjonar … ligg feilen i mottakaren», «FEIL: ikkje RTCM 3», «basen sender ikkje posisjonen sin» o.l.).
  Ei samanfatning blir skriven i feltloggen kvart minutt. Dataa til mottakaren blir ikkje endra.
- **Retta:** «SOURCETABLE 200 OK» (casteren sender kjeldetabellen fordi mountpointet ikkje finst) vart godteke som tilkopla,
  og teksten vart send vidare til mottakaren som om det var korreksjonar. No: tydeleg feilmelding om at mountpointet ikkje finst.
- **Retta:** Etter «ICY 200 OK» las SNOWMAN fram til ei tom linje. Castarar som startar RTCM med éin gong, kunne då miste opptil
  16 kB korreksjonar ved kvar tilkopling. No blir berre statuslinja (og ei eventuell tom linje) lesen.
- **Endra:** Tipset om `INTERFACEMODE` (NovAtel) på NTRIP-sida er fjerna – Zenith35 Pro brukar @GNSS-kommandoar og treng ingen
  oppstartskommandoar. Sida forklarer no innstillingane på Zenith-en i staden.
- **Kvifor:** Feltprøva 2026-10-06 gav ikkje RTK FIX sjølv om RTCM kom fram. Med kontrollen kan neste feltprøve avgjere med éin
  gong om feilen ligg i basen/mountpointet eller i mottakaren.
- **Testa:** einingstest (rammer delte over fleire pakkar, søppel, CRC-feil, 1005-posisjon → avstand), falsk caster med og utan tom
  linje etter ICY, feil mountpoint (kjeldetabell), og simulert GNSS (`simuler-leica.py --terreng`).
- **Står att:** fartsgrense for preparering (transport skal ikkje gi areal) – kjem i ein seinare versjon.

### Dokumentasjon – resultat frå første feltprøve (Zenith35 Pro, bil til Fjellsætra)
- **Nytt:** `docs/FELTPROVE.md` har fått resultatet frå feltprøva 2026-10-06: kva som fungerte (Bluetooth, NTRIP, NN2000-høgd,
  rapportar, tunnel), kvifor det ikkje vart RTK FIX (Base-modus, Extra Safe RTK, berre GPS, dårleg sikt), rette Zenith-innstillingar
  og ei sjekkliste til neste forsøk, med GSM-testen som skil mellom feil i Bluetooth-korreksjonar og feil i basen.
- **Avgjerd:** til v1.6.39 – fartsgrense (ca. 25 km/t) så transport ikkje blir rekna som preparert areal, og retta tipstekst på
  NTRIP-sida (Zenith35 Pro brukar @GNSS-kommandoar, ikkje NovAtel `INTERFACEMODE`).
- **Avgjerd:** tilrådd mottakar til seriepakka (v2.0) er u-blox ZED-F9P/X20P med to antenner; Leica/GeoMax framleis støtta.
- **Kvifor:** så resultatet og neste steg ligg klart til neste feltprøve.

## 2026-10-06

### PC-prototype v1.6.38 – oppstartskommandoar til mottakaren, og ny tilkopling når oppsettet blir endra
- **Nytt:** «Oppstartskommandoar til mottakaren» i NTRIP-oppsettet: tekstlinjer som blir sende kvar gong porten blir opna. For GeoMax Zenith35 Pro (NovAtel OEM7) kan `INTERFACEMODE THISPORT AUTO NOVATEL ON` få mottakaren til å ta imot RTCM-korreksjonane på Bluetooth-porten. Svaret frå mottakaren (t.d. «<OK») blir vist som «Svar frå mottakar» og lagra i feltloggen.
- **Retta:** Endra COM-port, baud eller oppstartskommandoar vart ikkje tekne i bruk før SNOWMAN vart starta på nytt; no blir porten opna på nytt med éin gong. Same for NTRIP: ny caster, mountpoint, brukar eller passord gir ny tilkopling.
- **Bakgrunn:** Zenith35 Pro får korreksjonane (NTRIP tilkopla, RTCM mottatt) men står på SBAS (kvalitet 9). GeoMax tek normalt berre imot korreksjonar via eige modem, UHF eller «nettverk via kontroller», så RTCM på Bluetooth må slåast på.
- **Testa:** test-mottakar over TCP: kommandoen blir send når oppsettet blir lagra, porten blir opna på nytt, svaret «<OK» blir vist.

### PC-prototype v1.6.37 – «FIX 9» blir vist som SBAS
- **Endra:** GGA-kvalitet 9 (SBAS/EGNOS – brukt av NovAtel-baserte mottakarar som GeoMax Zenith) blir vist som **SBAS**, ikkje «FIX 9». Også 3 (PPS), 7 (manuell) og 8 (simulert) har namn. Snødjupne krev framleis RTK FIX.

### PC-prototype v1.6.36 – NTRIP-oppsettet viser og tek vare på det som er lagra
- **Retta (alvorleg):** Skjemaet i LEICA / CPOS / NTRIP-OPPSETT vart aldri fylt med det som var lagra. COM-port stod alltid «COM3», og mountpoint/passord var tomme. Trykte ein LAGRE, vart den fungerande porten (COM4) og mountpointet skrivne over – og mottakaren kopla frå. No blir skjemaet fylt med det som er lagra; passordet blir aldri sendt til nettlesaren, og eit tomt passordfelt endrar ikkje passordet.
- **Nytt:** Lista over seriellportar på PC-en (USB, Bluetooth) med skildring, som forslag i COM-port-feltet, og påminning om å bruke den **utgåande** Bluetooth-porten. `GET /api/config`, `GET /api/ports`.
- **Funne av:** eigaren, som mista koplinga til Zenith35 Pro etter å ha lagra på nytt (COM3 og tomt mountpoint).
- **Testa:** skjemaet viser lagra port, caster, mountpoint og brukar; lagring endrar ingenting som ikkje er endra; passordet er uendra.

### PC-prototype v1.6.35 – retta: SNOWMAN fann ikkje att posisjonen etter tunnel
- **Retta (alvorleg):** Når mottakaren mista posisjonen (tunnel: GGA utan breidd/lengd), lagra fart/kurs-utrekninga eit tomt punkt. Alle GGA-meldingar etterpå feila då med «GGA parse: unsupported operand type(s) for -: 'float' and 'NoneType'», og SNOWMAN stod fast på NO FIX til han vart starta på nytt – sjølv om mottakaren hadde fått posisjon att. No blir tomme punkt hoppa over, og posisjonen kjem att med éin gong.
- **Funne av:** eigaren, som køyrde gjennom ein tunnel med GeoMax Zenith35 Pro via Bluetooth.
- **Testa:** GPS → tunnel (2 meldingar utan posisjon) → GPS att: gammal kode feila på kvar melding etterpå, ny kode viser posisjonen att utan feil.

### PC-prototype v1.6.34 – Kartverket sin geoidemodell for NN2000
- **Nytt:** Geoidemodellen HREF2018B (NN2000 over EUREF89) frå Kartverket ligg i `pc/v1.6/geoide/` (270 kB, frå PROJ-data). Lisens CC BY 4.0, kreditert i `geoide/LES-MEG.txt` og under Innst. «© Kartverket».
- **Nytt:** «GNSS-høgd frå mottakaren» har valet **Ellipsoidisk – Kartverket geoidemodell (tilrådd)**: NN2000-høgd = (høgd + geoidehøgd i GGA) − N frå modellen der maskina er. Rett anten mottakaren sender ellipsoidisk høgd (geoidehøgd 0) eller høgd over sin eigen geoide.
- **Nytt:** NTRIP-oppsettet viser høgda frå mottakaren, geoidehøgda i meldinga, ellipsoidisk høgd, N frå Kartverket-modellen og **NN2000-høgd** – så høgda kan kontrollerast mot kartet.
- **Retta:** Hjelpeteksten sa «geoidehøgd ca. 40 på Sunnmøre»; rett er ca. 45 m (HREF2018B: 44,8 m i Sykkylven, 45,1 m på Fjellsætra).
- **Bakgrunn:** Eigaren såg at høgda frå GeoMax Zenith35 Pro var feil (55,6 m i Sykkylven sentrum). Det passar med ellipsoidisk høgd; med modellen blir NN2000-høgda ca. 10,9 m.
- **Testa:** N = 39,1 m i Oslo (som venta), 44,76 m i Sykkylven; same NN2000-høgd med geoidehøgd 0 og med geoidehøgd i meldinga; utanfor Noreg gir «manglar geoide».

### PC-prototype v1.6.33 – NTRIP: rett User-Agent og betre feilmelding
- **Retta:** NTRIP-førespurnaden hadde User-Agent «SNOWMAN-NTRIP/1.1». NTRIP 1.0 krev at han byrjar med «NTRIP », og nokre castarar avviser elles. No: `NTRIP SNOWMAN/<versjon>`, og `Host`-felt.
- **Endra:** Mellomrom før/etter brukarnamn, passord og mountpoint blir fjerna (lett å få med ved inntasting).
- **Endra:** Feilmeldinga forklarer 401 (feil brukarnamn/passord, ingen tilgang til mountpointet eller kontoen i bruk på ei anna eining) og 404 (mountpointet finst ikkje).
- **Bakgrunn:** Eigaren fekk «HTTP/1.1 401 Unauthorized» mot gpsbase.dyndns.org:2101, mountpoint TH. Porten er rett (casteren svarte).
- **Testa:** mot ein lokal test-caster: rett førespurnad og feilmelding.

### PC-prototype v1.6.32 – tilbakeknapp på NTRIP-oppsettet, Zenith35 Pro tilkopla
- **Retta:** NTRIP/GNSS-oppsettet (Innst. › Kart › LEICA / CPOS / NTRIP-OPPSETT) hadde ingen veg tilbake i kiosk og app-vindauge. No er det knappen **← TILBAKE TIL SNOWMAN** øvst og nedst.
- **Testa av eigaren:** GeoMax Zenith35 Pro via Bluetooth (COM4) sender NMEA rett til SNOWMAN utan ekstra oppsett: «Serial: TILKOPLA COM4», GPS, 16 satellittar, HDOP 0,9, posisjon og høgd. Første ekte mottakar kopla til SNOWMAN.

### Utstyr – GeoMax Zenith35 Pro via Bluetooth
- **Fakta:** GeoMax Zenith35 Pro GSM-UHF-TAG (2018) er tilgjengeleg: smartantenne med mottakar, Bluetooth, GSM-modem, UHF og hellingsmålar (Tilt&Go).
- **Avgjerd (eigar):** Han skal koplast til SNOWMAN via Bluetooth. Det krev ingen ny kode: Bluetooth gir ein COM-port (Windows) eller `/dev/rfcomm0` (Linux), som SNOWMAN les som ein vanleg seriellport. Framgangsmåte i `docs/FELTPROVE.md`.

### Utstyr – antenna er ei Leica MNA1202 GG
- **Fakta:** Antenna som er tilgjengeleg, er Leica MNA1202 GG (art. 753221, 2007): maskinantenne til Leica MNS1200-systemet, GPS + GLONASS L1/L2, TNC-kontakt, 4,5–18 V DC. Ho er berre ei antenne utan eigen mottakar og utan hellingsmålar. Tidlegare antaking om GS07 med Lemo-kontakt var feil.
- **Avgjerd:** Det trengst ein GNSS-mottakar mellom antenna og PC-en (Leica-mottakaren som høyrde til, eller ein rimeleg RTK-mottakar med bias-tee). Hellingskorreksjonen brukar utrekna helling. Sjå `docs/FELTPROVE.md`.

### PC-prototype v1.6.31 – hellingskorreksjon (antenna står ikkje rett over beltet i bakke)
- **Nytt:** `helling.py`. Antenna sit 2,8 m over beltet; når maskina står på skrå, er ho ikkje rett over beltet. Utan korreksjon blir snødjupna for høg (4 cm ved 10°, 18 cm ved 20°, 43 cm ved 30°), og punktet blir målt opptil 1,4 m ved sida av der maskina står. SNOWMAN rettar no både høgda (h·cos θ) og punktet (flytt h·sin θ opp i bakken). Berre høgdekorreksjon utan å flytte punktet ville gjort feilen større, så begge blir alltid gjorde saman.
- **Nytt:** Kjelde for hellinga, Innst. › Kalibrering › Helling:
  - **Auto (standard):** hellingsmålaren i antenna om ho sender han (NMEA `HPR`/`PSAT,HPR`, `PASHR` eller `PTNL,AVR` – t.d. Leica GS18 T / iCON gps 70 T om dei er sette opp til det), elles utrekna. Antenna blir oppdaga av seg sjølv.
  - **Utrekna:** helling langs køyreretninga frå GNSS-høgda dei siste 4–10 m, sidehelling frå terrengmodellen der maskina står.
  - **Av:** som før.
  - «Snu forteikn» for stamp og krenging om antenna er montert annleis. Skjermen viser helling, stamp, krenging, kjelde, kor langt målepunktet er flytt og kor mykje høgda er retta.
- **Nytt:** Feltloggen (CSV) har kolonnar for hellingskjelde, helling, stamp, krenging og flytting av målepunktet.
- **Endra:** Simulatoren set antenna vinkelrett ut frå snøflata (som i ei ekte maskin på skrå), og kan sende helling som ei antenne med hellingsmålar (`--helling`, `$PASHR`). Det tynne snøfeltet har no 4 m skrå overgang i staden for loddrett kant.
- **Endra:** `docs/FELTPROVE.md`: sjekk forteikn på hellinga i bakke, og ta kontrollmålingar der det er flatt.
- **Avgjerd (eigar):** Programmet skal automatisk bruke hellingsmålaren i antenna om ho har det, og elles rekne ut hellinga sjølv.
- **Merknad:** Leica GS07 og GS16 har ikkje hellingsmålar etter det Leica oppgir; GS18 T/I og iCON gps 70 T har. Om antenna sender hellinga ut til andre program, må sjekkast i feltloggen.
- **Testa (snødjupne mot fasit):**
  - Testterreng (jamn bakke, 14°): snittfeil 9,2 cm utan korreksjon → 0,7 cm utrekna (maks 2,4 cm).
  - Familietrekk (Topocad, opptil 23°): snitt |feil| 5,4 cm (maks 33 cm) utan → 1,0 cm utrekna (maks 7 cm) → 0,7 cm med hellingsmålar i antenna (maks 2,8 cm).
  - Utan simulert tidsforskyving (rekna direkte langs heile ruta, 3 800 punkt): 7,6 cm → 0,4 cm, ingen over 10 cm.

### Plan – vegplan v1.7 til v2.0
- **Avgjerd (eigar):** v1.9 = presisjon og klar for sal (maskingeometri, lisens, driftsportal, snøvolum); v2.0 = første salsversjon. Sjå tabellen «Vegplan» i `docs/VEGEN-VIDARE.md`.

### Plan – fleire maskiner deler snødjupne
- **Avgjerd (eigar):** Maskiner med SNOWMAN skal dele målingane sine, slik at snødjupne og preparert areal frå dei siste 12 timane er kjent for alle maskinene. Det er mobildekning i heile anlegget; utan dekning blir målingane sende automatisk når dekninga kjem att.
- **Avgjerd:** Løysinga blir ein felles SNOWMAN-server for anlegget med «lagre og send vidare» (maskinene kan ikkje nå kvarandre direkte over mobilnettet). Nyaste måling gjeld, GNSS-tid på kvar måling, berre RTK FIX frå kalibrerte maskiner, aldri demo. Planlagt som v1.8, etter anleggspakka (v1.7). Sjå `docs/VEGEN-VIDARE.md` kap. 6.
- **Avgjerd (eigar):** Same server skal òg sende anleggsdata (terreng, trasear, hindringar, kontrollpunkt, kartfliser) ut til alle maskinene. Endringar blir gjorde éin stad; nytt terreng blir berre teke i bruk når prep er stoppa.
- **Avgjerd (eigar):** Vel den beste og billigaste serverløysinga når dette blir innført. Alternativ: NAS på anlegget (med Tailscale), kontor-PC eller leigd server (ca. 75–80 kr/mnd hos Hetzner, august 2026).

### PC-prototype v1.6.30 – varsel om hindringar, og rapportar lagra automatisk
- **Nytt:** **Hindringar** under Innst. › Trasear: hydrant, snøkanon, heismast, stein, kum, bygg, gjerde/stolpe eller anna, med namn, radius og merknad. Leggjast inn ved å trykke på kartet, eller «framfor skjeret» når maskina står inntil hindringa. Vist på kartet som raudt merke med symbol og ring i rett storleik.
- **Nytt:** **Varsel berre for hindringar maskina kan treffe:** når ei hindring ligg i køyrebana (breidda til frontskjeret + radius + 0,5 m), kjem eit stort raudt varsel **10 m før skjeret** når ho, med nedteljing i meter («⚠ HYDRANT 7 · 8 m» … «STOPP!»). Blinkar dei siste 3 m. Kort pip når varselet kjem og for kvar meter dei siste 5 m. Hindringar ved sida av køyrebana gir ikkje varsel.
- **Nytt:** Varselet kjem **både på førarskjermen og på HUD** (stor raud tekst, blinkar nær). Er det inga hindring, viser HUD varsel om forbode område.
- **Nytt:** **Rapportar blir lagra automatisk** til ei mappe (standard: `Dokument/SNOWMAN-rapportar`) kvart 5. minutt og med éin gong prep blir stoppa – også utan nett. Éi CSV-fil per prepareringsdøgn og maskin. Ligg mappa i OneDrive, Google Drive eller Dropbox på PC-en, lastar synkroniseringsprogrammet opp filene når PC-en har nett (wifi eller mobildata). Mappa og av/på blir valde i Innst. › Rapport, med «Lagre rapportane no».
- **Nytt:** `trasear.py` `Objekt`, `data/objekt.json`, `GET /api/objekt`, `POST /api/objekt/save`, `/delete`; `GET/POST /api/report/export`. HUD får `warn` og `warnLevel`.
- **Avgjerd (eigar):** Varsel om hindringar skal kome på både HUD og skjerm, berre for hindringar maskina er i fare for å treffe, 10 m før, med nedteljing.
- **Avgjerd:** Opplasting skjer via synkroniseringsprogrammet på PC-en (OneDrive o.l.), ikkje frå SNOWMAN sjølv. Då treng SNOWMAN ingen passord eller nett, og fungerer offline.
- **Testa:** simanlegg over Familietrekk: hindring lagt inn frå kartet, hydrant lagd 14–16 m framfor maskina gir nedteljing 8 → 5 → 1 m → STOPP!, same tekst på HUD, varselet forsvinn når hindringa er passert. Rapportmappe valt i nettlesaren: CSV-fil skriven med maskinnamn. Ingen JS-feil. (Testmaskina oppdaterer posisjonen sjeldnare enn ein ekte mottakar, så nedteljinga hoppa fleire meter om gongen i testen.)

### PC-prototype v1.6.29 – frontskjeret ser ut som eit skjer
- **Endra:** Frontskjeret i 3D-terreng og frontrute var ein kloss (eigaren: «ser ikkje ut som eit frontskjer»). No er det ei tynn, bøygd skjærplate (1,15 m høg, krummar fram i toppen) med svart kant øvst, to sidevengjer vinkla fram og to skyvearmar. Plata er halvgjennomsiktig, så føraren ser snødjupnefargane framfor skjeret gjennom ho i frontrutevisinga. Breidda følgjer framleis innstillinga for frontskjer (full / innkøyrd).
- **Testa:** simanlegg over Familietrekk, frontrute og 3D-terreng, ingen JS-feil.

### PC-prototype v1.6.28 – store terrengfiler (Kartverket DTM1) blir klipte til anlegget
- **Nytt:** GeoTIFF-filer over 40 millionar ruter (t.d. Kartverket DTM1 «som kildedata», 1,1 GB per fil) blir ikkje lesne heilt inn. SNOWMAN viser kva fila dekkjer, og føraren vel eit utsnitt (2×2, 3×3, 4×4 eller 6×6 km) rundt kartmidten i Innst. › Terreng. Berre rutene/stripene i fila som ligg i utsnittet blir pakka ut, så minnebruken held seg låg.
- **Nytt:** Utsnitt av ei stor fil blir lagt **under** dei andre laga (grunnlag), så Topocad-modellar for bakkane blir brukte først der dei finst. Ligg anlegget over to filer, blir kvar fil eit eige lag – biblioteket brukar dei saman.
- **Nytt:** Manglar fila koordinatsystem, blir det henta frå Kartverket-filnamnet (t.d. `dtm1_33_…` → EUREF89 UTM 33), med åtvaring.
- **Nytt:** `POST /api/terrain/crop` (bigToken, lat, lon, half). Store opplastingar ligg i `data/upload/stor-*` i inntil 3 timar og blir sletta ved oppstart.
- **Bakgrunn:** Eigaren har lasta ned Kartverket-bestilling 1763175: to filer, `dtm1_33_111_133.tif` og `dtm1_33_111_134.tif`, 1,1 GB kvar (+ `.tfw` og metadata).
- **Testa:** Syntetisk 7×7 km GeoTIFF (LZW, flyttal-prediktor, både ruter og striper): utsnitt på 2×2 km lese på 0,15–0,4 s, høgdene identiske med fila, rett plassering. Heile flyten i nettlesaren: stor fil → utsnitt → import nedst i biblioteket → rett høgd ved oppslag.

### PC-prototype v1.6.27 – retta frys når det berre finst forbodne område
- **Retta:** SNOWMAN fraus (ingen knappar verka, kartet vart blankt eller svart) når anlegget hadde eit forbode område men ingen trasé. Teikninga av traseane bad om ny prosent, og når det ikkje fanst nokon trasé å rekne prosent for, teikna ho kartet på nytt – som igjen bad om ny prosent, i ring. Nettlesaren gav opp med «Maximum call stack size exceeded» mange gonger i sekundet. Funne frå skjermbilete av konsollen hos eigaren.
- **Endra:** Ny prosent blir no berre henta frå den vanlege oppdateringa (kvart 8./15. sekund), aldri frå sjølve teikninga, og berre når det finst minst éin trasé.
- **Testa:** Berre eitt forbode område + demo + Innst. › Trasear + bakgrunn av/på: før rettinga fraus sida (som hos eigaren), etter rettinga ingen feil.
- **Merknad:** Retting i v1.6.26 (namn på traseane) var ikkje årsaka, men er behalden fordi ho gjer visinga lettare.

### PC-prototype v1.6.26 – retting av treg vising
- **Retta:** Eigaren melde at v1.6.25 var tydeleg tregare enn før i alle startval (1–4). Frå v1.6.23 sette førarskjermen ein CSS-variabel på heile kartet for kvar posisjon (for at trasénamna skulle stå rett opp). Då måtte nettlesaren rekne om stilen til alle element i kartet fleire gonger i sekundet. No blir berre namne-elementa snudde, og berre når kartvinkelen er endra med minst 2°.
- **Testa:** 90 s demo i nettlesar: tid til stilutrekning ned ca. 30 %. Treigleiken kunne ikkje framkallast fullt ut her (testmaskina har ikkje skjermkort), så eigaren må stadfeste på eigen PC.

## 2026-10-05

### PC-prototype v1.6.25 – uprepart areal og måldjupne per trasé
- **Nytt:** **Uprepart areal** blir vist oransje inne i kvar trasé – areal fresen ikkje har gått over i prepareringsdøgnet. Blir oppdatert kvart 8. sekund under prep (frå øktene som blir lagra kvart 5. sekund). Kan slåast av i Innst. › Trasear. I test blir demo/simulator rekna med.
- **Nytt:** **Måldjupne per trasé:** når maskina er i ein trasé med eiga måldjupne, viser snødjupnetalet øvst avviket («✓ PÅ MÅL», «▼ 0,40 UNDER MÅL», «▲ 0,50 OVER MÅL») og blir raudt under og blått over mål. Toleransen kjem frå Målprofil. HUD brukar same måldjupne og viser namnet på traseen.
- **Endra:** `GET /api/trasear/status?map=1` gir òg kart over uprepart areal (bitmap per trasé).
- **Avgjerd:** Fargane på sporet i kartet følgjer framleis forklaringa (snøintervall), så forklaringa alltid stemmer. Måldjupna blir vist i talet øvst og på HUD.
- **Testa:** simanlegg over Familietrekk med måldjupne 0,90 m: køyrt stripe blir borte frå det oransje, avvik og farge rett under/på/over mål, HUD får måldjupne og trasénamn, ingen JS-feil.

### PC-prototype v1.6.24 – drivstoff og rapport
- **Nytt:** Innst. › **Drivstoff**: registrer fylling (liter, timeteljar på motoren, merknad, «fylt heilt opp»). SNOWMAN reknar **liter per time** og **liter per daa** med full tank-metoden: literane ved ei fylling er det maskina har brukt sidan førre fulle fylling. Med timeteljar blir det rekna mot motortimar, elles mot tida med prep på (frå øktene). Ei fylling som ikkje er full blir lagt saman med neste fulle. Viser snitt for dei siste 30 dagane.
- **Nytt:** Innst. › **Rapport** for eitt prepareringsdøgn: samla tid med prep, køyrd lengd, areal køyrt, drivstoff og målt snødjupne; per trasé prosent preparert, sist preparert og snødjupne (med måldjupne); kvar økt; og fyllingane. **Last ned som CSV** (semikolon og desimalkomma, opnar rett i norsk Excel).
- **Nytt:** `drivstoff.py`, `data/drivstoff.json`, `GET /api/fuel`, `POST /api/fuel/add`, `/api/fuel/delete`, `GET /api/report?date=`, `/api/report/days`, `/api/report/csv?date=`.
- **Avgjerd:** Drivstoff blir registrert for hand no (alternativ A). Automatisk forbruk (CAN-bus, straummålar) står i `docs/VEGEN-VIDARE.md`.
- **Avgjerd:** Demo og simulator er med i rapporten, merka TEST, men ikkje i summane.
- **Testa:** To fyllingar med timeteljar over ei 1-times økt (43,9 daa) gir 29,6 l/time og 0,81 l/daa; lågare timeteljar enn førre fylling blir avvist; registrering og sletting i Innst. › Drivstoff; rapport og CSV-nedlasting i nettlesaren, ingen JS-feil.

### PC-prototype v1.6.23 – trasear (yttergrense for preparering) og forbodne område
- **Nytt:** Innst. › **Trasear**. Kvar trasé er eit omriss med namn, vanskegrad/farge (grøn, blå, raud, svart, langrenn, anna) og valfri måldjupne. **Forbodne område** (veg, bygg, bekk, parkering) blir lagra på same måte.
- **Nytt:** Tre måtar å lage omrisset på:
  - **Teikne på kartet:** trykk for kvart hjørne, dra hjørna for å flytte, trykk på eit hjørne for å fjerne det, ANGRE / FERDIG / AVBRYT.
  - **Hente frå terrengmodellen:** SNOWMAN finn yttergrensa av cellene med høgd i laget (største samanhengande område, forenkla til få hjørne). Føraren justerer før lagring. Testa på Familietrekk (Topocad): 11 hjørne, 35,2 daa, 96 % av modellen innanfor.
  - **Endre** eit lagra omriss: nye hjørne blir sette inn på næraste kant.
- **Nytt:** Prosent preparert per trasé, rekna i SNOWMAN-tenesta frå øktene: kvar strekning maskina har køyrt med prep på, med fresbreidda, blir merkt i eit rutenett (1 m) over traseen. Hopp over 30 m eller pausar over 60 s blir ikkje rekna som køyrt. Viser òg sist preparert og snitt/minste målte snødjupne i traseen.
- **Nytt:** Traseane blir viste på kartet med namn og prosent (namnet står rett opp sjølv når kartet er snudd). Øvst i tal-kolonnen til venstre står gjeldande trasé og prosent.
- **Nytt:** Varsel under preparering: **UTANFOR TRASÉ**, **KANTEN AV TRASEEN** (fresen når over kanten), og raudt blinkande **FORBODE OMRÅDE** / **NÆR FORBODE OMRÅDE**.
- **Nytt:** `trasear.py`, `data/trasear.json`, `GET /api/trasear`, `GET /api/trasear/status` (`?date=ÅÅÅÅ-MM-DD` for eit anna døgn), `POST /api/trasear/save`, `/delete`, `/from-terrain`.
- **Avgjerd:** **Prepareringsdøgnet går frå kl. 12 til kl. 12**, slik at ei natt med preparering (t.d. 17–03) blir rekna som éin dag.
- **Avgjerd:** Teikning er berre mogleg når prep er stoppa, og skjer alltid med kartet ovanfrå og nord opp (elles treffer trykka feil stad). Visinga blir sett tilbake etterpå.
- **Avgjerd:** Demo og simulator tel ikkje i prosent preparert. I test blir prosenten med demo/simulator vist med **TEST** etter.
- **Testa:** simanlegg over Familietrekk: hente omriss, flytte/legge til/angre hjørne, lagre trasé og forbode område, preparering med prosent og varsel, ingen JS-feil. Syntetisk sveip over heile traseen gir 100 %.

### PC-prototype v1.6.22 – fri vising når prepareringa er stoppa
- **Nytt:** Når prep er stoppa, kan føraren sjå på arbeidet frå ulike vinklar:
  - **3D-terreng og frontrute:** dra for å snu kameraet rundt maskina (og vippe opp/ned), rull/knip for zoom, to fingrar, høgre museknapp eller Shift + dra for å flytte.
  - **Kart, førar og horisont:** knappane ⟲ ⟳ snur kartet 15° om gongen, og kartet kan dragast utan at det hoppar tilbake til maskina.
  - **⌖ Følg maskina** (eller Sentrer) går tilbake til vanleg vising.
- **Endra:** Når prep startar, går visinga automatisk tilbake til å følgje maskina, og snu-knappane blir skjulte – føraren kan ikkje kome i fri vising ved eit uhell under køyring.
- **Testa:** Knappane er skjulte under prep og synlege etter stopp; dra og zoom i 3D gir fri kamera; Følg maskina nullstiller; ⟲ ⟳ og dra i kartvising.

### Dokumentasjon – vegen vidare
- **Nytt:** `docs/VEGEN-VIDARE.md` – moglege framtidige løysingar: maskingeometri (snødjupne ved fres og skjer ut frå antenneplassering og mål), IMU og to antenner (rygging, bratt terreng), følar for skjerhøgd, anleggspakke, opplasting av fleire terrengfiler, trasear og anleggsobjekt, fleire maskiner.
- **Avgjerd (eigar):** Maskingeometri for fres og skjer blir ikkje laga no, men står som framtidig løysing. Antenna skal sitje midt på taket mellom førar og passasjer, om ho ikkje er i vegen for vinsjen.

### PC-prototype v1.6.21 – feltlogg for prøving i maskina
- **Nytt:** `feltlogg.py` – lagrar alt mottakaren sender (alle NMEA-linjer, med PC-tid) og hendingar (mottakar/NTRIP tilkopla, feil) i `data/logg/<namn>.nmea`, og éi CSV-linje per posisjon med det SNOWMAN rekna ut: fix, satellittar, HDOP, posisjon, høgd, geoidehøgd, terrenghøgd og lag, snødjupne (rå og vist), status, fart, kurs, antennehøgd og høgdeoffset.
- **Nytt:** Innst. › System › FELTLOGG: start/stopp, «Logg alltid når SNOWMAN startar», liste over loggar med **Last ned (zip)**, og slett alle. Loggen inneheld ingen passord. Mappa blir halden under 500 MB (eldste loggar blir sletta).
- **Nytt:** `GET /api/log`, `POST /api/log` (start/stopp/slett/alltid), `GET /api/log/download?name=` (berre loggfiler kan lastast ned).
- **Nytt:** `docs/FELTPROVE.md` – sjekkliste for første prøvetur med Leica i trakkemaskina.
- **Testa:** 5 s logg med simulert mottakar: NMEA- og CSV-fil med rett innhald, nedlasting som zip, forsøk på å laste ned andre filer blir avvist.

### PC-prototype v1.6.20 – eigen logo (trakkemaskin)
- **Nytt:** SNOWMAN-ikon: raud trakkemaskin på preparert snø med fjell, i eit avrunda blått felt. Eiga teikning (`pc/v1.6/ikon/snowman.svg`), med PNG og Windows-ikon (`snowman.ico`, 16–256 px).
- **Nytt:** Ikonet blir brukt på snarvegen på skrivebordet (Windows), i autostart, i programmenyen (Linux) og som ikon for SNOWMAN-vindauget, HUD-sida og nettlesarfana.
- **Kvifor:** Eigaren ville at filene og snarvegane skal vise at dette er hans program.

### PC-prototype v1.6.19 – installasjon som Maskin-PC, autostart og oppdatering frå skjermen (kiosk, steg 3–4)
- **Nytt:** Installasjonen spør om **Kontor-PC** (du startar SNOWMAN sjølv) eller **Maskin-PC** (startar av seg sjølv i kioskmodus). Både `INSTALLER-WINDOWS.bat` og `installer-linux.sh`. Kan endrast seinare under Innst. › System.
- **Nytt:** `oppstart.py` – autostart utan administratorrettar. Windows: snarveg i Oppstart-mappa som startar utan svart vindauge (`pythonw`). Linux: merkt `exec-once`-linje i Hyprland-oppsettet (Omarchy) eller `~/.config/autostart/snowman.desktop` (GNOME, KDE, XFCE). Autostart brukar `--auto`: kiosk eller vanleg etter innstillinga.
- **Nytt:** Maskin-PC på Windows: dvale og skjermsparar blir slått av på straum (`powercfg`). I kioskmodus held SNOWMAN skjermen vaken sjølv (Wake Lock) – også på Linux.
- **Nytt:** Innst. › System: «Start SNOWMAN automatisk når PC-en startar», «Start i kioskmodus», PIN-kode, og **Hent siste versjon** med **Start SNOWMAN på nytt** – så kiosk-PC-en kan oppdaterast utan meny og terminal (`POST /api/update`, `POST /api/restart`; oppstartsprogrammet startar teneste og vindauge på nytt ved kode 3).
- **Endra:** Økta blir lagra kvart 5. sekund (før kvart 30. punkt). Innstillingane i tenesta blir skrivne trygt (mellombels fil + byte), som økter og kontrolldata alt var.
- **Retta:** Overskrifta i Innstillingar med «Avslutt SNOWMAN» skuva fanene saman.
- **Testa (Linux):** installasjon som Maskin-PC med og utan Hyprland-oppsett, autostart av/på, oppdatering og omstart frå skjermen. Windows-delen (snarveg, pythonw, powercfg) er ikkje testa på ein ekte Windows-PC enno.

### PC-prototype v1.6.18 – kioskmodus med byte begge vegar, PIN og vakthund (kiosk, steg 2)
- **Nytt:** Kioskmodus: berre SNOWMAN på skjermen (Edge/Chromium `--kiosk`). Knappen nede heiter **«Vanleg skjerm»** i kiosk og **«Kioskmodus»** i vanleg vindauge. Oppstartsprogrammet lukkar det eine vindauget, ventar til det er heilt lukka, og opnar det andre. Kontrollerer at vindauget kom opp, og prøver ein gong til om ikkje.
- **Nytt:** Eigne nettlesarprofilar for kiosk og vanleg vindauge (`data/nettlesar-kiosk`, `data/nettlesar`), så det nye vindauget alltid blir ein eigen prosess. Innstillingane er like i begge (ligg i tenesta sidan v1.6.17).
- **Nytt:** Valfri **PIN-kode** for å gå ut av kiosk (Innst. › System). 4–8 siffer, lagra som SHA-256-hash. Av når SNOWMAN blir levert.
- **Nytt:** Fana **System** i Innstillingar: PIN-kode og «Start i kioskmodus (autostart)» (`data/system.json`, brukt av `--auto`).
- **Nytt:** Vakthund i oppstartsprogrammet: blir kioskvindauget lukka (t.d. Alt + F4), kjem det opp att etter 1,5 s. Krasjar tenesta, blir ho starta på nytt (maks 5 gonger på 2 min). «Avslutt SNOWMAN» stoppar alt som før.
- **Endra:** Ei preparering som pågår, blir stoppa og lagra før skjermen blir bytt (med spørsmål). Utan oppstartsprogrammet slår knappen nettlesaren sin fullskjerm av/på som før.
- **Endra:** `stopp` (meny, `snowman stopp`) stoppar oppstartsprogrammet først, så vakthunden ikkje startar tenesta på nytt.
- **Endra:** Menyval 4 heiter «Start i kioskmodus».
- **Testa:** Ekte Chromium (virtuell skjerm): kiosk → feil PIN avvist → rett PIN → vanleg skjerm → kioskmodus att; kioskvindauget drepe → opna att; tenesta drepen → starta att; stopp → alle prosessar borte.

### PC-prototype v1.6.17 – førarinnstillingane ligg i SNOWMAN-tenesta (kiosk, steg 1)
- **Endra:** Innstillingane i førarskjermen (perspektiv, bakgrunn, maskinmål, kartkjelde, snøintervall osv.) blir lagra i tenesta (`data/ui-config.json`) i staden for berre i nettlesaren. Same innstillingar i kioskvindauge, vanleg vindauge og alle nettlesarprofilar. Nettlesaren er reserve når tenesta manglar. Første gong blir innstillingane frå nettlesaren sende til tenesta.
- **Nytt:** `GET/POST /api/ui-config`, og `write_atomic()` i tenesta: skriv til mellombels fil og byter ut, så straumbrot aldri gir halvskrivne filer.
- **Nytt:** `docs/KIOSKMODUS.md` – analyse og plan for kioskmodus, autostart og installasjon som Maskin-PC. Avgjerder: valfri PIN for å gå ut av kiosk; automatisk innlogging blir ikkje sett opp automatisk.
- **Testa:** Innstillingar endra i éin nettlesarprofil blir viste i ein annan profil.

### PC-prototype v1.6.16 – «Avslutt SNOWMAN» i skjermbiletet
- **Nytt:** Knappen **⏻ AVSLUTT SNOWMAN** øvst i Innstillingar. Etter stadfesting: pågåande preparering blir stoppa og lagra (SNOWMAN ventar til økta er lagra i tenesta), innstillingane blir lagra, tenesta stoppar, simulatoren og vindauget blir lukka. Står vindauget att (t.d. starta utan oppstartsprogrammet), viser det «SNOWMAN er avslutta. Alt er lagra.»
- **Nytt:** `POST /api/shutdown` (berre på denne PC-en, ikkje på mobil-porten). Tenesta lagrar innstillingane og frigjer COM-porten til Leica når ho stoppar.
- **Endra:** `saveCurrentSession` returnerer når lagringa er ferdig; feilar lagringa i tenesta, blir økta lagra i nettlesaren i staden.
- **Testa:** Ekte Chromium: preparering med 23 punkt → Avslutt → økta lagra med 24 punkt, alle prosessar stoppa, vindauget lukka.
- **Avgjerd:** Knappen ligg i Innstillingar (ikkje i verktøylinja), så han ikkje blir trykt på ved eit uhell under køyring.

### PC-prototype v1.6.15 – HUD utan venting
- **Retta:** I demo (Demo-knappen) og når førarskjermen sender prepareringsstatus, venta HUD-straumen på neste GNSS-posisjon – utan mottakar berre éin gong i sekundet. No blir HUD-en varsla med éin gong førarskjermen sender noko (5 gonger i sekundet).
- **Endra:** Straumen sender kvar melding med éin gong (TCP_NODELAY), utan at operativsystemet samlar små pakkar.
- **Nytt:** HUD-menyen viser kor ofte HUD-en får nye tal («Oppdatering: 5,0 gonger/s (straum)»), så ein kan sjå om det er nettverket som er tregt.
- **Retta:** Knappen FULLSKJERM i HUD-menyen gjorde ingenting (same namnefelle som før: `fullscreen` er ein eigenskap på document).
- **Testa:** HUD med simulert mottakar: 10 oppdateringar/s. Demo utan mottakar: 5/s (før 1/s).

### PC-prototype v1.6.14 – oppdatering frå menyen også på Windows
- **Nytt:** Menyval 5 «Hent siste versjon» fungerer no utan git: SNOWMAN lastar ned siste versjon frå GitHub (zip), skriv berre filer som er endra inn i pc-mappa og oppdaterer bibliotek ved behov. Mappene `data` (terreng, kalibrering, kontroll) og `.venv` blir aldri rørte, og gamle prototypar (v1.2–v1.5) blir ikkje lasta ned. Med git (Linux-maskina) blir `git pull` brukt som før.
- **Testa:** Utpakka Windows-pakke v1.6.10 → menyval 5 → v1.6.13, 9 filer oppdaterte, data-mappa uendra.
- **Kvifor:** Eigaren ville oppdatere frå terminalvindauget på Windows-PC-en i staden for å laste ned og pakke ut zip-fila kvar gong.

### PC-prototype v1.6.13 – menyen nedst blir verande i 3D-terreng og frontrute
- **Retta:** Verktøylinja nedst forsvann hos eigaren når han bytte til 3D-terreng eller frontrute. Truleg årsak: på somme skjermkort/nettlesarar blir ei WebGL-flate som dekkjer heile vindauget teikna over resten av sida. Feilen kom ikkje fram i testmiljøet her.
- **Endra:** 3D-flata ligg no berre mellom topplinja og verktøylinja (aldri under dei), og topplinja og verktøylinja får eigne teiknelag (`translateZ(0)`).
- **Testa:** 3D-terreng og frontrute teiknar som før, og verktøylinja er øvst på 1024–1440 px breie skjermar.

### PC-prototype v1.6.12 – raskare HUD på mobil
- **Endra:** HUD-en hentar ikkje lenger data ved å spørje PC-en kvart 0,3 sekund (ny nettverkstilkopling kvar gong). I staden held han éi tilkopling open, og PC-en sender ny verdi med éin gong ein ny GNSS-posisjon kjem – 5 gonger i sekundet (Server-Sent Events, `GET /api/hud/stream`). Også tilgjengeleg på mobil-porten 8766; alt anna er framleis stengt der.
- **Nytt:** Vakthund i HUD-en: kjem det ikkje data på 4 sekund (t.d. mobilen har sove), koplar han til på nytt. Fell tilbake til spørjing om nettlesaren ikkje støttar straum.
- **Testa:** 5–6 meldingar i sekundet på begge portane, data under 0,01 s gamle når dei blir sende. HUD-sida opnar éi straumtilkopling og oppdaterer fart og snødjupne fortløpande.
- **Kvifor:** Eigaren opplevde at HUD på mobil låg etter førarskjermen.

### PC-prototype v1.6.11 – fullskjerm av og på medan SNOWMAN køyrer
- **Retta:** «Avslutt fullskjerm» på Windows lukka fullskjermvindauget, men det nye vanlege vindauget kom ikkje opp – føraren hamna i terminalvindauget. Årsak: SNOWMAN lukka og starta Edge på nytt.
- **Endra:** Fullskjerm blir no slått av og på inne i SNOWMAN (nettlesaren sin fullskjerm), utan å lukke eller opne vindauge. Knappen **Fullskjerm / Avslutt fullskjerm** står alltid i verktøylinja og under Innst. › Kart, og verkar i alle visingar (kart, førar, horisont, 3D-terreng, frontrute). Esc går også ut.
- **Nytt:** Valet blir hugsa. Var SNOWMAN i fullskjerm sist, går han i fullskjerm att ved første trykk på skjermen (nettlesaren tillèt ikkje fullskjerm utan eit trykk). Menyval 4 / `--kiosk` gjer det same.
- **Fjerna:** Kiosk-oppstart av nettlesaren og `POST /api/kiosk`.
- **Avgjerd:** Vanleg fullskjerm i staden for kiosk. Føraren kan alltid kome ut med knappen eller Esc, og vindauget blir aldri borte.
- **Testa:** Ekte Chromium (virtuell skjerm): første trykk → fullskjerm, byte av vising i fullskjerm, Avslutt fullskjerm → vanleg vindauge (same vindauge, ope), Fullskjerm igjen.

## 2026-10-04

### PC-prototype v1.6.10 – knapp for å avslutte fullskjerm
- **Nytt:** Knappen **Avslutt fullskjerm** i verktøylinja (og under Innst. › Kart) – berre synleg i fullskjerm. Etter stadfesting blir fullskjermvindauget lukka og SNOWMAN opna i eit vanleg vindauge. Tenesta køyrer vidare utan avbrot. Fungerer utan tastatur (Surface i trakkemaskina).
- **Nytt:** `POST /api/kiosk` – oppstartsprogrammet (`start_snowman.py`) får beskjed, lukkar fullskjermvindauget og opnar vanleg vindauge. Startar ein SNOWMAN utan oppstartsprogrammet, prøver knappen å lukke vindauget sjølv, og elles står det «trykk Alt + F4».
- **Endra:** SNOWMAN opnar nettlesaren med eigen profil (`data/nettlesar`), så vindauga kan lukkast av SNOWMAN og innstillingane i førarskjermen er dei same i fullskjerm og vanleg vindauge. **Merk:** innstillingar som berre låg i nettlesaren (t.d. vald perspektiv, maskinmål) må setjast éin gong til. Kalibrering, terreng og kontroll ligg i tenesta og er uendra.
- **Endra:** `start-snowman.sh` (Linux) brukar no same oppstartsprogram som Windows (`start_snowman.py`). Simulatoren går over TCP på begge.
- **Retta:** Knappen kalla først ein funksjon med same namn som nettlesaren sin `document.exitFullscreen`, og gjorde ingenting. Fanga i testen.
- **Testa:** Ekte Chromium i fullskjerm (virtuell skjerm): knappen er synleg berre i fullskjerm, stadfesting → vanleg vindauge, tenesta køyrer vidare.

### PC-prototype v1.6.9 – Windows-versjon
- **Nytt:** `pc/INSTALLER-WINDOWS.bat` – sjekkar Python (tilbyr installasjon med winget om det manglar), lagar eige Python-miljø (`v1.6\.venv`), installerer bibliotek og lagar snarvegen «SNOWMAN» på skrivebordet.
- **Nytt:** `pc/SNOWMAN.bat` – same meny som `snowman` på Linux: start, demo, test over terrengmodellane, fullskjerm, oppdater og stopp. Førarskjermen opnar i Edge eller Chrome som eige vindauge (fullskjerm med `--kiosk`).
- **Nytt:** `start_snowman.py` – felles oppstart for alle system i Python (simulator, teneste, nettlesar, stopp, meny, versjon). Batch-filene er berre ein tynn inngang.
- **Nytt:** Simulatoren kan sende NMEA over TCP (`--tcp 7777`), og tenesta les `socket://127.0.0.1:7777` som seriellport (pyserial `serial_for_url`). Windows har ikkje virtuelle seriellportar, så demo og test brukar dette der. Ekte Leica brukar COM-porten som før.
- **Retta:** Simulatorporten blir ikkje lenger lagra i innstillingane. Før vart ein seinare vanleg start ståande og vente på simulatoren.
- **Endra:** `v1.6\INSTALL.bat` og `v1.6\START-SNOWMAN.bat` viser vidare til dei nye filene i `pc\`.
- **Nytt:** `pc/LES-MEG-WINDOWS.txt` med installasjon, start, COM-port og oppdatering.
- **Testa:** Oppstart, demo over TCP, stopp, meny og oppdateringstekst frå utpakka zip (på Linux). Batch-filene er ikkje testa på ein ekte Windows-PC enno.
- **Avgjerd:** Krev Python 3.10+ på PC-en (installert av installasjonen). Ei ferdig .exe krev bygging på Windows og kan kome seinare.

### PC-prototype v1.6.8 – ryddigare verktøylinje og versjonsnummer
- **Endra:** Knappen for kartperspektiv viser no perspektivet som er i bruk (t.d. «Kart», «Horisont»). Trykk opnar ein meny med alle fem: Kart, Førar, Horisont, 3D-terreng og Frontrute.
- **Nytt:** Eigen knapp **Bakgrunn** rett ved sida av perspektivknappen – slår bakgrunnskartet (og høgdekurvene i 3D) av og på.
- **Fjerna:** Historikk-knappen i verktøylinja. Historikk ligg under Innst. › Historikk.
- **Endra:** Zoom ut har no eit reint minusteikn utan sirkel, likt plussteiknet på Zoom inn.
- **Nytt:** Versjonsnummeret som er i bruk står rett under «SNOWMAN by Alpindata», i vindaugstittelen, under Innst. › Maskin, i terminalen og i `snowman`-menyen. Éin stad i koden: `APP_VERSION` i driver.html og `VERSION` i snowman_pc.py.
- **Retta:** Tenesta ber nettlesaren alltid hente sida på nytt (`Cache-Control: no-cache`), så ein ny versjon synest med éin gong etter oppdatering.
- **Kvifor:** Ønske frå eigaren etter testing.

### PC-prototype v1.6.7 – kontroll av snødjupne og terrengmodell
- **Nytt:** Fana **Kontroll** (Innst.) med to typar kontroll:
  - **Kontrollmåling her:** maskina står med RTK FIX, føraren skriv inn kjend snødjupne (snøsonde rett under antenna, eller 0 på barmark). SNOWMAN lagrar si eiga utrekning ved sida av og viser avviket (grøn ≤ 5 cm, gul ≤ 15 cm, raud over).
  - **Kontrollpunkt:** kjend koordinat (EUREF89 UTM 32/33/35) og terrenghøgd NN2000 frå landmålar. Terrengmodellen blir samanlikna med punktet utan GNSS. Punkta blir viste på kartet (lilla) med avvik og avstand frå maskina.
- **Nytt:** Statistikk over kontrollmålingane: snittavvik, spreiing og største avvik. Med minst 3 målingar og eit systematisk avvik (≥ 3 cm og større enn spreiinga) kan SNOWMAN justere høgdeoffset med eitt trykk (med stadfesting).
- **Nytt:** Avvika blir alltid rekna mot gjeldande antennehøgd og høgdeoffset, så gamle kontrollmålingar framleis gjeld etter ei justering.
- **Nytt:** `kontroll.py`, API `GET /api/control` og `POST /api/control/check | check/delete | point | point/delete | apply-offset`. Data i `data/kontroll.json` (høyrer til anlegget, skal med i anleggspakka).
- **Nytt:** I testmodus skriv simulatoren den simulerte snødjupna til `data/sim-fasit.json`, og fana viser ho merka «TEST» – så kontrollmåling kan prøvast heime.
- **Testa:** 4 kontrollmålingar med 5 cm kjend feil → snittavvik +4,9 cm, spreiing ±0,5 cm → justering gav høgdeoffset 0,049 m og snittavvik 0. Kontrollpunkt 12 cm under modellen → avvik +12 cm. Ugyldige koordinatar og snødjupner blir avviste.
- **Avgjerd:** SNOWMAN justerer aldri kalibreringa av seg sjølv – berre når føraren stadfestar, og berre når avviket er systematisk.
- **Kvifor:** Utan kontroll mot kjende verdiar veit ein ikkje om snødjupna er til å stole på (t.d. WGS84-forskyving i lysmaster-modellen, ulike modellar som overlappar).

### Oppstart frå terminalen – kommandoen `snowman`
- **Nytt:** `pc/installer-linux.sh` – køyr éin gong. Installerer kommandoen `snowman` (lenkje i `~/.local/bin`) og ein snarveg «SNOWMAN» i programmenyen. Legg `~/.local/bin` til i PATH i `~/.bashrc` om det manglar. Endrar ikkje noko utanfor heimemappa.
- **Nytt:** `pc/snowman` – meny med start (Leica), demo, test over terrengmodellane, fullskjerm, oppdatering frå GitHub og stopp. Kan også brukast direkte: `snowman start | demo | test | oppdater | stopp | hjelp`.
- **Nytt:** Køyrer SNOWMAN alt (t.d. frå eit anna vindauge), blir den gamle stoppa før ny start – elles er porten oppteken.
- **Avgjerd:** Kommandoen ligg i `pc/` og vel den nyaste versjonsmappa (`pc/v1.6`, seinare `pc/v1.7` …), så han treng ikkje installerast på nytt ved ny versjon. `snowman oppdater` brukar `git pull --ff-only`, så lokale endringar aldri blir overskrivne.
- **Kvifor:** Eigaren ville kunne opne SNOWMAN direkte frå terminalen utan å hugse mapper og kommandoar.

### PC-prototype v1.6.6 – frontrute, bakgrunn av og snødjupne framfor maskina
- **Nytt:** Visinga **Frontrute** – 3D frå augehøgd i førarhuset (ca. 2,9 m), fast i køyreretninga, hallar med maskina i sidehelling og bakke. Zoom inn/ut endrar synsfeltet. Utan terrengmodell blir horisont vist.
- **Nytt:** **Bakgrunn av/på** (Innst. › Kart): skjuler bakgrunnskartet, og i 3D blir terrenget mørkt utan høgdekurver. Då synest berre spor og snødjupne.
- **Nytt:** **Snødjupne framfor maskina (estimat)**: vekta snitt (IDW) av målingar SNOWMAN alt har gjort innanfor 10 m (nabolanar og sporet bak). Krev minst 3 målingar og ei innanfor 6 m – elles blir det ikkje vist noko. Vist i 2 × 2 m ruter 4–40 m framfor maskina, blekare enn målt spor på kartet og skravert i 3D. Eigen boks øvst med stipla ramme: «FRAMFOR · ESTIMERT ≈0,62 m, minst 0,25 m · 6–30 m». Kan slåast av under Innst. › Kart.
- **Avgjerd:** Estimatet byggjer berre på eigne målingar i nærleiken – SNOWMAN kan ikkje måle snø der maskina ikkje har vore. Det er alltid merka ESTIMERT og blir aldri lagra som måling.
- **Kvifor:** Eigaren ville kunne skru av bakgrunnen, sjå snødjupna framfor maskina og ha ein førarmodus som er som å sjå ut gjennom frontruta.

### PC-prototype v1.6.5 – fleire visingar og 3D-terreng
- **Nytt:** Fire visingar. Knappen «Førarvising» blar gjennom dei, og under Innst. › Kart kan du velje direkte:
  - **Kart** – ovanfrå (som før).
  - **Førar** – kartet vippa 50° (som før).
  - **Horisont** – vippa 68° med dis-himmel og nærare zoom, så ein ser langt framover.
  - **3D-terreng** – ekte relieff frå terrengmodellen (WebGL). Snøkvitt terreng med lys og skugge og høgdekurver kvar meter (tjukkare kvar 5. m). Sporet blir måla på terrenget i snødjupnefargar. Trakkemaskina er teikna i målestokk (beltebreidd, skjær og fres frå maskininnstillingane) og vippar etter terrenget. Kameraet følgjer bak maskina. Zoom inn/ut flyttar kameraet nærare eller lenger unna.
- **Nytt:** `GET /api/terrain/patch` – terrengutsnitt (300 × 300 m, 1 m rute) rundt maskina frå det høgast prioriterte laget. Testa mot punktoppslag: maks avvik 0,5 mm. Nytt utsnitt blir henta når maskina har køyrt 60 m.
- **Nytt:** `vendor/three.snowman.min.js` – three.js r186 (MIT-lisens), berre dei delane SNOWMAN brukar (540 kB). Lisens i `vendor/THREE-LICENSE`.
- **Avgjerd:** 3D-terreng blir berre teikna der det finst terrengmodell. Utanfor modellen, eller utan terreng (t.d. i demo), blir horisontvisinga brukt automatisk – SNOWMAN dikter ikkje opp terreng.
- **Avgjerd:** Blir verande i mappa `pc/v1.6` (v1.6.5). Terrengbiblioteket ligg i `pc/v1.6/data`, og ei ny mappe ville gjort at det måtte leggjast inn på nytt.
- **Kvifor:** Eigaren ville ha fleire førarmodusar, meir vippa mot horisonten, så ein ser terrenget betre.

### Dokumentasjon – HUD på mobil stadfesta
- **Endra:** LES-MEG: skriv HUD-adressa med `http://` først. Testa av eigaren: HUD virkar på mobil etter `sudo ufw allow 8766/tcp` på Omarchy.

### PC-prototype v1.6.4 – test over ekte terrengmodell (simanlegg)
- **Nytt:** `./start-snowman.sh simanlegg` – den simulerte Leica-mottakaren køyrer over det øvste aktive terrenglaget i biblioteket (t.d. Topocad-modellane frå Fjellsætra). Høgda er ekte terreng + simulert snø (ca. 0,4–1,2 m og eit tynt felt) + antennehøgd. Lanane følgjer lengderetninga til modellen og held seg innanfor han. Når du legg inn eller endrar prioritet på eit lag, flyttar maskina seg dit innan nokre sekund.
- **Nytt:** Tenesta veit når mottakaren er simulatoren (`--simulert`, set automatisk av `sim`, `simterreng` og `simanlegg`). Førarskjermen viser då «TEST – SIMULERT MOTTAKAR OG SNØ», snødjupna heiter «SNØDJUPNE (TEST)» med «SIMULERT SNØ», HUD viser «DEMO – SIMULERT», og øktene blir lagra som demo.
- **Kvifor:** Eigaren ville teste terrengmodellane i demomodus. Før køyrde simulatoren berre over testterrenget, og simulert mottakar vart vist som ekte måling – det bryt regelen om at simulert snødjupne aldri skal sjå ut som ekte.
- **Testa:** Familietrekk, parkeringsplass og lysmaster: 100 % av ruta innanfor modellen. Snødjupne i tenesta lik simulert snø (0,78–0,84 m), FLOAT-perioden gir «IKKJE MÅLT – KREV RTK FIX».

### PC-prototype v1.6.3 – stadfesta høgdesystem blir lagra
- **Endra:** Når føraren hakar av «Eg har sjekka at høgdene er NN2000» ved import, blir laget lagra som «NN2000 (stadfesta)» i staden for «ukjent». Det synest i terrenglista og i oppslaga.
- **Avgjerd (eigar):** Topocad-filene frå Fjellsætra er i NN2000. Parkeringsmodellen er EUREF89 UTM 32N. Lysmaster-modellen er verkeleg WGS84 UTM 32N. Med 37 % median helling gir ei forskyving på ca. 0,9 m om lag 30 cm høgdefeil der, så modellen blir berre brukt til oversikt. Ingen automatisk WGS84→EUREF89-omrekning no: ho krev kva år punkta vart målte. Kontrollpunkt (v1.7) skal avdekkje slike skilnader.

### PC-prototype v1.6.3 – import av Topocad DTM
- **Nytt:** Terrengbiblioteket les Topocad-terrengmodellar (`.dtm`, trekantmodell/TIN). Trekantane blir gjorde om til eit 0,5 m rutenett ved import, berre innanfor modellen (ingen gjetting utanfor kanten). Bruddlinjer er med i trekantane.
- **Nytt:** Koordinatsystemet blir lese frå fila (EPSG). Manglar EPSG-koden, blir sona tolka frå namnet (t.d. «EUREF UTM 32») og føraren får ei åtvaring.
- **Nytt:** Åtvaringar ved import: Topocad oppgir ikkje høgdesystem (stadfest NN2000), fil merkt WGS84 kan liggje ca. 0,9 m forskyvd, og modellar med under 200 punkt er for grove til snødjupnemåling.
- **Endra:** Fana «Terreng» viser Topocad DTM som godteke format.
- **Testa:** Dei to filene frå Drive (Fjellsætra). «Terrängmodell parkeringsplass»: 9 265 punkt, 17 591 trekantar, 338–366 m, 0,15 km². Oppslag i tenesta mot modellen: maks avvik 1,4 cm (200 punkt). «Terreng fra lysmaster»: berre 36 punkt – berre til oversikt. GeoTIFF-import uendra.
- **Avgjerd:** Topocad-formatet er lese ut frå sjølve fila (ingen tredjepartskode). Formatet er ikkje offentleg dokumentert, så nye Topocad-versjonar må testast.

### PC-prototype v1.6.2 – HUD utan avbrot, HUD-knapp og HUD på mobil
- **Retta:** HUD viste av og til «VENTAR PÅ SNOWMAN». Årsak: nettlesaren bremsar førarskjermen når han ligg i bakgrunnen, og HUD fekk data derifrå. No set tenesta saman HUD-dataa sjølv – GNSS, fart, kurs og snødjupne kjem direkte frå mottakaren. Førarskjermen leverer berre prepareringsstatus. Ventemeldinga viser no årsaka.
- **Nytt:** Knappen «HUD» i verktøylinja: opne HUD på same PC (eigen skjerm), eller slå på «HUD på mobil» med QR-kode og adresse.
- **Nytt:** HUD på mobil/nettbrett går via ein eigen port (8766) på lokalnettet som **berre** viser HUD-sida og HUD-data. Styring og innstillingar er framleis berre tilgjengelege på PC-en (testa: 403 på alt anna). Valet blir hugsa.
- **Endra:** Hovudtenesta lyttar no alltid berre på PC-en sjølv (127.0.0.1). `--lan` / `LAN=1` slår på mobil-HUD-porten.
- **Nytt:** QR-kodebibliotek `vendor/qrcode.js` (MIT-lisens, Kazuhiko Arase).
- **Endra:** Rettleiing om brannmur i HUD-vindauget og LES-MEG (Omarchy har brannmur på som standard: `sudo ufw allow 8766/tcp`).
- **Avgjerd:** Mobil under HUD-film er tilrådd første HUD-løysing. Mobilen er berre skjerm – han kan ikkje styre SNOWMAN.

### PC-prototype v1.6.1 – lås kartrotasjonen
- **Nytt:** Kompassknapp øvst til høgre på kartet: trykk for å låse kartet med nord opp, eller la det rotere etter køyreretninga. Nålen viser alltid kvar nord er. Valet blir hugsa.
- **Endra:** Når kartet er låst, snur maskinteikninga seg etter køyreretninga i staden. Fungerer òg i førarperspektivet.
- **Retta:** Kartet snurra ein heil runde når kursen passerte nord (t.d. 359° → 1°). No blir vinkelen halden samanhengande, så kartet tek alltid den korte vegen.
- **Endra:** Mjukare rotasjon (0,4 s).

### PC-prototype v1.6 – Terrain Engine (ekte snødjupne)
- **Nytt:** `terrain.py` – terrengbibliotek med fleire lag: legg til, erstatt (eldre versjon blir teken vare på), slå av/på, prioritet og slett. Oppslag med interpolasjon frå det høgast prioriterte laget som har data.
- **Nytt:** Snødjupne = (GNSS-høgd − antennehøgd − høgdeoffset) − terrenghøgd, rekna i den lokale tenesta for kvar GNSS-posisjon. Vist i spor (fargar), førarskjerm og HUD, og lagra i arbeidsøktene.
- **Nytt:** Opplasting med analyse i fana «Terreng»: format, koordinatsystem (EUREF89/WGS84 UTM 32/33/35), høgdesystem (NN2000/NN54/ukjent), oppløysing, nodata, dekning av maskinposisjonen. Krev stadfesting når høgdesystemet er ukjent. Omriss av laga på kartet.
- **Nytt:** Kalibrering lagra i tenesta: antennehøgd, høgdeoffset, høgdekjelde (NN2000 eller ellipsoidisk + geoidehøgd).
- **Nytt:** `testterreng.py` (syntetisk bakke ved Fjellsætra) og `simuler-leica.py --terreng` med fasit-snødjupne. `./start-snowman.sh simterreng`.
- **Nytt:** `start-snowman.sh` lagar eige python-miljø (.venv) og installerer bibliotek automatisk.
- **Testa:** Snittavvik −0,1 cm, maks 2,1 cm mot fasit (simulert RTK-støy ca. 1 cm). Same resultat med lag i UTM-sone 33. Koordinatomrekning kontrollert mot pyproj: under 1 mm avvik.
- **Avgjerd:** Snødjupne blir berre vist når RTK FIX, terrengdekning og lagra kalibrering er på plass – elles blir årsaka vist.
- **Avgjerd:** Bibliotek: numpy, tifffile og imagecodecs (BSD-lisens). LAS/LAZ og XYZ kjem i v1.7.
- **Kjent avgrensing:** Horisontal antenneoffset og pitch/roll er ikkje med enno.

### Spesifikasjon: Terrain Engine
- **Nytt:** `docs/TERRAIN-ENGINE.md` – terrengbibliotek (legg til, erstatt, av/på, prioritet), typar flater (barmark, målflate, snøflate), opplastingsveivisar med formatkrav, fallgruver (UTM 32/33, NN2000 vs. ellipsoidisk høgd), trasear og anleggsobjekt, og rekkjefølgje v1.6–v1.8.
- **Avgjerd:** Terreng blir lagt inn som eit bibliotek med fleire lag og prioritet, ikkje som éi fil.
- **Avgjerd:** GeoTIFF er tilrådd format. LAS/LAZ og XYZ blir gjort om til rutenett ved import.
- **Avgjerd:** Snødjupne blir berre vist når RTK FIX, terrengdekning og kalibrering er på plass.
- **Avgjerd:** Trasear (ytterpunkt/omriss) og anleggsobjekt skal kunne registrerast – køyre og registrere, teikne på kart, eller importere fil.

### PC-prototype v1.5.2 – førarperspektiv og HUD
- **Nytt:** Førarperspektiv (knappen «Førarvising»): kartet blir vippa 50° og vist frå bak og over maskina, med horisont. Alltid køyreretning opp, zoomar nært maskina. Sporflate, piler og snødjupnefargar følgjer med i 3D.
- **Nytt:** HUD-versjon for frontruta (`hud.html`, opnast på `/hud`). Eiga side som kan køyre på eigen skjerm eller mobil på dashbordet: store tal for snødjupne og avvik frå måldjupne (✓ på mål / ▼ under / ▲ over), fart, kurs, RTK-status, prepareringstid. Spegling for HUD-film, nattmodus i dempa raudt, lysstyrke, fullskjerm, skjermen held seg vaken.
- **Nytt:** Førarskjermen sender tilstanden til den lokale tenesta (`/api/hud`), og HUD-en les derifrå. `--lan` / `LAN=1` gjer HUD tilgjengeleg for andre einingar i same nett.
- **Avgjerd:** HUD er skild ut som eigen versjon/side, så førarskjermen og HUD kan utviklast og testast kvar for seg.
- **Avgjerd:** HUD viser same reglar som førarskjermen: snødjupne berre som tal i demo (merka DEMO) til Terrain Engine finst. Nattmodus er dempa raud for å skåne nattsynet.
- **Avgjerd:** Ekte 3D-terreng (bakkar og kantar) kjem saman med Terrain Engine når LiDAR-modellen finst.

### PC-prototype v1.5.1 – spor som følgjer zoom
- **Retta:** Sporet etter maskina hadde fast breidd i pikslar og vart altfor breitt når ein zooma ut. No blir sporet teikna som ei flate i meter (fresbreidd), så det har rett storleik på alle zoomnivå og er like breitt som maskinteikninga.
- **Retta:** Overlappande spor vart mørkare. No blir all preparert flate vist med jamn farge, så opne felt synest tydeleg.
- **Retta:** Demoen la lanane med litt for stor avstand, slik at det vart smale opne felt. No ligg lanane med 0,2 m overlapp.
- **Endra:** Piler for køyreretning blir skjulte og senterlinja tynnare når ein zoomar langt ut.
- **Avgjerd:** Opne felt mellom spor skal berre visast når fres/utstyr faktisk ikkje har dekt flata.

### PC-prototype v1.5 – Linux-testpakke
- **Nytt:** `simuler-leica.py` – virtuell Leica (NMEA GGA, RTK FIX) for testing utan mottakar.
- **Endra:** `start-snowman.sh` har testmodus (`./start-snowman.sh sim`), sjekkar at pyserial finst, opnar vanleg vindauge som standard og fullskjerm med `KIOSK=1`, og stoppar tenesta når skriptet blir avslutta.

### PC-prototype v1.5 – kartkjelder og anleggsprofil
- **Nytt:** Val av kartkjelde per anlegg (Innstillingar › Kart): Kartverket topo/gråtone, lokale offline-kartfliser (`data/tiles`), eiga XYZ/WMTS- eller WMS-kjelde, OpenStreetMap (berre test) eller berre rutenett.
- **Nytt:** Anleggsprofil – eksporter alle innstillingar til ei fil og importer på dei andre maskinene på anlegget.
- **Avgjerd:** SNOWMAN skal kunne seljast til ulike anlegg og trakkemaskiner. Kart og maskinoppsett må difor kunne konfigurerast utan kodeendring.
- **Avgjerd:** OpenStreetMap sine kartfliser skal ikkje brukast i produktet (vilkåra tillèt ikkje kommersiell bruk).

### Lisens
- **Nytt:** `LICENSE` – alle rettar reserverte, bruk berre etter skriftleg lisensavtale. Copyright-linje i hovudfilene.
- **Avgjerd:** Repoet bør gjerast privat. Lisensnøkkel per maskin (signert, verkar offline) kjem seinare.

### PC-prototype v1.5 – v24-grensesnitt kopla til Leica/GNSS
- **Endra:** PC-versjonen bruker no same førargrensesnitt som Driver v24 (krav: «Alle funksjoner som virka i html varianten skal også virke i prototype. Husk å bruke samme layout»). Éi samla fil, hentar ikkje lenger kode frå GitHub ved oppstart.
- **Nytt:** Maskina følgjer GNSS-posisjonen frå den lokale tenesta. Spor, distanse, areal, fart og kurs blir rekna frå ekte posisjonar.
- **Nytt:** Fix, satellittar og HDOP frå mottakaren. Gult/raudt varsel utan RTK FIX. Varsel når GNSS-data stoppar.
- **Nytt:** Kalibrering (maskinnamn, antenne X/Y/Z, høgdeoffset) og LiDAR/terreng-registrering frå v1.4 som faner i innstillingane.
- **Nytt:** Arbeidsøkter blir lagra som filer på PC-en (`data/sessions`). Innstillingar (seriellport, NTRIP) blir hugsa mellom omstartar.
- **Nytt:** Areal-felt, kartretning nord opp / køyreretning opp, wake lock (skjermen sovnar ikkje), oppstart på Linux i Chromium kioskmodus (`start-snowman.sh`).
- **Nytt:** Leaflet ligg lokalt – appen startar utan nett.
- **Retta:** Maskinteikninga er i målestokk (fresbreidd = sporbreidd).
- **Retta:** Innstillingar frå v22/v23 gjekk tapt (feil lagringsnøkkel).
- **Retta:** Historikken kunne fylle nettlesarlageret og stoppe loggføringa.
- **Retta:** Distansen auka når maskina stod i ro (GPS-støy). No filter på minste flytting og dårleg nøyaktigheit.
- **Retta:** Kompass og GPS-kurs kjempa om kartrotasjonen. No styrer GNSS-kursen under køyring.
- **Retta:** «Start prep» under demo, og melding om lagring når ingenting vart lagra.
- **Endra:** Snødjupne blir vist som **IKKJE MÅLT** under ekte køyring, og sporet er nøytralt blått. Fargar og tal berre i demo, merka «DEMO – SIMULERTE DATA».
- **Avgjerd:** Simulert snødjupne skal aldri sjå ut som ekte måling.

### Opprydding
- **Nytt:** PC-prototype v1.2–v1.4 og SNOWMAN NTRIP Service v1.1 lagt inn i repoet (låg tidlegare berre som nedlastingar frå utviklinga i ChatGPT).
- **Avgjerd:** GitHub er staden for kode. Google Drive blir brukt til dokument (forretningsplan, investorpresentasjon).

---

## 2026-09-30

### PC-prototype v1.1 – v1.4 (utvikla i ChatGPT, lagt inn i repoet 2026-10-04)
- **v1.1:** PC-panel oppå v24 med Leica/NMEA via Web Serial, test-NMEA, NTRIP-test og terrengfil.
- **v1.2:** Éin samla oppstart (`START-SNOWMAN.bat`) med lokal Python-teneste. Grensesnittet vart for forenkla.
- **v1.3:** Forsøk på v24-layout + lokal GNSS/NTRIP-teneste.
- **v1.4:** Offline-kartidé, LiDAR-filval (LAS/LAZ/PLY/XYZ/CSV) med koordinat- og høgdesystem, maskinkalibrering. Kartet var eit rutenett, sporet og distansen var simulerte, og v24-layouten var ikkje med.
- **Nytt:** SNOWMAN NTRIP Service v1.1 – Python-bru mellom COM/Leica (NMEA GGA) og CPOS/NTRIP (RTCM).
- **Avgjerd:** Leica GS07 via RS232/NMEA skal støttast, men SNOWMAN skal vere leverandøruavhengig.
- **Avgjerd:** Mobil/HTML er demo og utviklingsverktøy. Sluttproduktet køyrer på PC i trakkemaskina (første kandidat: Surface Pro 1796 med lett Linux).

### Driver v20 – v24 (mobil/HTML)
- **v24:** Kartet roterer etter køyreretninga. Start/Stopp preparering – spor blir berre logga under aktiv preparering. Reset spor. Satellittstatus-panel. Samanhengande spor i fresbreidd i staden for boblar.
- **v23:** Satellittstatus og samanhengande dekningsspor.
- **v22:** Tidsbruk, piler for køyreretning, trakkemaskin-ikon.
- **v21:** Demo-område 300 × 50 m og avspeling av spor sortert på dato.
- **v20:** Retta av/på for snødjupne.

## 2026-09-29

### Snowman v2 – v19 (mobil/HTML)
- **v16–v19:** Fullskjerm førar-cockpit, innstillingsfaner, kart med køyreretning opp, vis/skjul maskin, klikkbar GPS-status.
- **v12–v15:** Gjennomsiktig trakkemaskin, justerbar maskinbreidd (5,5 m), skjer- og fresbreidd, snødjupneskala i seks nivå, utviklarnamn flytta til innstillingar.
- **v9–v11:** Mobil investorprototype, førarvisning med synleg trakkemaskin, kart med køyreretning opp.
- **v4–v8:** Terrenghøgd frå Kartverket Høydedata, terrengproxy (Cloudflare Worker), betre feilhandtering og 20 s timeout.
- **Avgjerd:** Geonorge/Kartverket-oppslag feila med timeout. Terrenget skal i staden kome frå eigen LiDAR-modell lagra lokalt.
- **v2:** Første versjon av Snowman by Alpindata.

---

## Planlagt

- **v1.6.2:** Kartverket DTM 1 m for Fjellsætra (frå hoydedata.no).
- **v1.7:** LAS/LAZ- og XYZ-import, kontrollpunkt, anleggspakke, horisontal antenneoffset.
- **v1.8 Trasear og anleggsobjekt.**
- Ekte 3D-terreng i førarperspektivet (frå LiDAR).
- HUD-test i maskina: lesbarheit natt/dag, dobbeltbilete i buet frontrute.
- Fleire maskinprofilar per anlegg.
- Lisensnøkkel per maskin.
- Felttest: RTK + LiDAR mot manuelt målt snødjupne.
