![](bilete/cover_snowdeep.png){width=100%}

**Gjeld:** SNOWMAN Snowdeep v1.6.219 · **Oppdatert:** 10.12.2026 · **Utgjevar:** Alpindata

Manualen blir oppdatert kvar gong SNOWMAN Snowdeep blir endra. Versjonsnummeret i programmet står øvst til venstre
under logoen. Er det nyare enn versjonen over, kan noko i programmet sjå annleis ut enn på bileta.

Bileta i manualen er tekne med **simulert mottakar og simulert snø**. Derfor står det «TEST – SIMULERT MOTTAKAR OG SNØ»
på dei, og bakgrunnskartet manglar. I maskina ser du kartet frå Kartverket og ekte snødjupne.

# 1 Kva er SNOWMAN Snowdeep?

SNOWMAN Snowdeep er programmet på PC-en i tråkkemaskina. Det viser føraren kor mykje snø det ligg under maskina, ved
skjeret og framfor maskina, medan han køyrer.

SNOWMAN reknar snødjupna slik:

- GPS-mottakaren (t.d. UM981) gir høgda til antenna med centimeternøyaktigheit (RTK FIX).
- SNOWMAN trekkjer frå antennehøgda og får høgda på snøoverflata under belta.
- Terrengmodellen (barmark, målt om sommaren) gir høgda på bakken.
- Skilnaden er snødjupna.

![Slik blir snødjupna rekna](bilete/dg05.png){width=90%}

SNOWMAN Snowdeep fungerer **heilt åleine**, også utan nett ute i bakken. To andre program kan koplast til, men er
valfrie:

| Program | Kva det gir Snowdeep |
|---|---|
| **SNOWMAN Base** | Eigne RTK-korreksjonar frå ein base på anlegget (i staden for eller i tillegg til TH/CPOS). |
| **SNOWMAN Office** | Terreng, trasear, hindringar og kontrollpunkt frå kontoret, og maskinene i sanntid på kontoret. |

![Dei tre SNOWMAN-programma](bilete/dg01.png){width=100%}

# 2 Installasjon på maskin-PC-en

Du treng Windows 10 eller 11, nett første gong og zip-fila **SNOWMAN-Snowdeep.zip** (mappa SNOWDEEP på Google Disk,
eller nedlastinga på GitHub).

1. **Pakk ut zip-fila** til `C:\` (du får `C:\SNOWMAN-Snowdeep`), eller til ei anna mappe **utanfor OneDrive**.
   Ikkje køyr frå inne i zip-fila.
2. **Dobbeltklikk `INSTALLER-WINDOWS.bat`.**
   - Får du «Windows beskytta PC-en din»: trykk **Meir info** › **Køyr likevel**.
   - Manglar Python, spør installasjonen om å installere det. Køyr `INSTALLER-WINDOWS.bat` ein gong til etterpå.
3. **Vel M (Maskin-PC).** Då startar SNOWMAN av seg sjølv i kioskmodus når PC-en startar. (K = kontor-PC: du startar
   sjølv med snarvegen.) Valet kan endrast seinare under Innst. › System.
4. Når det står **Ferdig!**, ligg snarvegen **SNOWMAN** på skrivebordet.
5. Første gong spør Windows om Python får bruke nettverket. Vel **Privat nettverk** og **Tillat**. (Trengst for HUD
   på mobil og koplinga til Office.)

**Flytte frå ein annan maskin-PC:** Kopier heile SNOWMAN-mappa. Slett `.venv` og desse i `v1.6\data`: `logg`,
`opptak`, `sessions`, `nettlesar*`, `brdc`, `snoflate.json`, `maskin-id.txt`, `launcher.json`, `run.pids`, `sim-*`.
Behald `snowman-config.local.json`, `terrain`, `anleggspakke` og `ui-config.json` (innstillingar, terreng og
kalibrering). Køyr så `INSTALLER-WINDOWS.bat`.

**Kontroller Windows på maskin-PC-en:**

- Straum: aldri dvale eller kvilemodus når PC-en står i straumen.
- Klokke: automatisk tid (viktig for rapportar og loggar).
- Windows Update: utanfor driftstida (t.d. aktive timar 06–22).

## 2.1 Starte og avslutte

Snarvegen **SNOWMAN** opnar ein meny:

| Val | Kva |
|---|---|
| 1 | Start (GNSS-mottakar) – vanleg drift |
| 2 | Demo – simulert mottakar |
| 3 | Test over terrengmodellane dine |
| 4 | Start i kioskmodus (tråkkemaskin) |
| 5 | Hent siste versjon |
| 6 | Stopp SNOWMAN |

Avslutt med **AVSLUTT SNOWMAN** øvst i Innstillingar. Då blir alt lagra.

Står konsollvindauget (det svarte) stille med «Velg» i tittellinja, har du klikka i det. Trykk **Esc**, så går det
vidare.

# 3 Kople til GNSS-mottakaren

Mottakaren (UM981) må vere programmert først, sjå manualen **GPS-kort** (mappa GPS-kort innstillingar).

1. Kople antennekabelen til kortet **før** USB-kabelen.
2. Finn COM-porten: høgreklikk Start › **Einingshandsaming** › **Portar (COM og LPT)**, t.d. `COM3`. Viss du er usikker:
   dra ut USB-kabelen og set han i att – porten som forsvinn og kjem att, er mottakaren.
3. I SNOWMAN: **Innst. › Kart og GNSS › GNSS / CPOS / NTRIP-OPPSETT**. Då opnar NTRIP-sida.

![NTRIP-sida med oppsett for UM981 (eksempelverdiar)](bilete/sd30_ntrip.jpg){width=85%}

| Felt | Verdi |
|---|---|
| COM-port | porten du fann, t.d. `COM3` |
| Baud | `115200` |
| Caster / Port | adressa til basen. Eigen base: namnet på anlegget (t.d. `fjellsatra.duckdns.org`) og `2101`. Norman sin base: `gpsbase.dyndns.org`, `2101`. |
| Mountpoint | t.d. `FJELL` eller `TH`. **HENT MOUNTPOINTS** viser lista. |
| Brukarnamn / passord | NTRIP-brukaren (frå SNOWMAN Base, Norman eller Kartverket/CPOS). Står aldri i manualen. |
| NTRIP-versjon | Auto (tilrådd) |
| Kvar blir RTK rekna? | **I UM981 (Unicore)** for UM981-kortet. |

Trykk **LAGRE / KOPLE TIL**. Status øvst til høgre på skjermen går frå GNSS AV til GPS/FLOAT og så **RTK FIX**,
vanlegvis innan eitt minutt med fri sikt.

Om «Kvar blir RTK rekna?»:

- **I UM981 (Unicore)** – kortet reknar RTK sjølv med alle satellittsystema og IMU-en, 10 gonger i sekundet. SNOWMAN
  sender berre korreksjonane frå basen til kortet. RTKLIB i SNOWMAN reknar samstundes som kontroll, og som reserve når
  kortet ikkje har FIX.
- **I SNOWMAN** – SNOWMAN reknar RTK med RTKLIB frå rådata. Berre éin posisjon i sekundet; brukast for andre mottakarar.
- **I mottakaren** – mottakaren hentar korreksjonane sjølv (SIM-kort eller radio). SNOWMAN les berre posisjonen.

## 3.1 Feilsøk RTK

Knappen **🔍 FEILSØK RTK** på NTRIP-sida går gjennom alle stega frå port til RTK FIX og viser kvar det stoppar.
**KOPIER RAPPORT** gir ein tekst du kan sende til Alpindata.

![Feilsøk RTK](bilete/sd32_feilsok.jpg){width=85%}

Vanlege årsaker:

| Det står | Gjer dette |
|---|---|
| GNSS AV / ingen data | Feil COM-port, eller porten er open i UPrecise. Lukk UPrecise. |
| GPS/FLOAT lenge | Ingen korreksjonar: sjekk nett, caster, mountpoint og passord. Sjekk fri sikt. |
| «Ingen korreksjonar på 20 s» | Mobilnettet fall ut. SNOWMAN koplar til på nytt av seg sjølv. |

# 4 Kalibrering – må gjerast éin gong per maskin

Snødjupne blir **berre vist når kalibreringa er lagra**. Elles står det KALIBRERING MANGLAR.

## 4.1 Maskinmål

**Innst. › Maskin:** breidda på frontskjer og fres (full og innkøyrd), maskinbreidde og kor langt skjeret står framfor
midten av beltet. Brukast til teikninga av maskina, sporet, prosent preparert og snødjupna ved skjeret.

![Innst. › Maskin](bilete/sd10_innst_maskin.jpg){width=60%}

## 4.2 Antenne og helling

**Innst. › Antenne og helling:**

![Innst. › Antenne og helling](bilete/sd14_innst_antenne.jpg){width=60%}

| Felt | Korleis |
|---|---|
| Maskinnamn | Blir vist i rapportane og på kontoret. |
| Antenne framfor midten av beltet | Mål i meter, + = framover, − = bakover. Brukast til snødjupna ved skjeret. |
| Antenne til sida for midtlinja | + = høgre, − = venstre. |
| **Antennehøgd** | Frå **botnen av antennefestet** ned til **underkanten av belta**, målt loddrett med maskina på flat mark. Antennehøgda i sjølve mottakaren skal vere 0. |
| Høgdekorreksjon | Normalt 0. Blir sett av JUSTER HØGDEKORREKSJON etter kontrollmålingar – ikkje gjett. |

Trykk **LAGRE KALIBRERING (BRUKAST TIL SNØDJUPNE)**.

**Helling:** Vel **IMU på (tilrådd)**. Antenna sit høgt, og i bakke står ho ikkje rett over belta (ca. 4 cm feil ved 10°,
18 cm ved 20° utan korreksjon). Kontroll: køyr rett opp ein bakke – FRAM skal vise +. Stå med høgre side ned – SIDE skal
vise +. Viser det feil retning, bruk «Snu fram/bak-helling» eller «Snu side-helling».

![Kortet skal sitje med Y framover](bilete/dg03.png){width=60%}

IMU-en rettar seg inn når maskina har køyrt litt. `SJEKK-IMU.bat` i SNOWMAN-mappa viser meldingane frå kortet kvart
sekund (lukk SNOWMAN først).

## 4.3 Kontrollmåling

**Innst. › Kontrollmåling** viser om SNOWMAN reknar rett. Gjer det etter kalibrering, etter nytt terreng og innimellom.

![Innst. › Kontrollmåling](bilete/sd16_innst_kontroll.jpg){width=60%}

1. Stopp maskina og vent på **RTK FIX**.
2. **På barmark** (brøyta veg, parkeringsplass, grus): trykk **KONTROLL PÅ BARMARK (0 m SNØ)**.
   **På snø:** stikk snøsonda ned til bakken rett under antenna, skriv djupna og trykk **LAGRE MED SNØSONDE**.
3. Gjer minst **3 målingar på ulike stader**.
4. Er avviket **likt overalt**, er det kalibreringa: trykk **JUSTER HØGDEOFFSET**. Sprikar avvika, er det terrengmodellen
   eller sonderinga som er usikker.

**Kontrollpunkt** er punkt med kjend koordinat og terrenghøgd frå landmålar (bolt, kum, fundament). SNOWMAN samanliknar
terrengmodellen med punktet, utan GNSS.

# 5 Terrengmodell

Utan terrengmodell under maskina står det UTANFOR TERRENGMODELL, og snødjupne blir ikkje vist.

**Innst. › Terreng › LEGG TIL TERRENG:**

![Innst. › Terreng](bilete/sd15_innst_terreng.jpg){width=60%}

| Format | |
|---|---|
| ✅ **GeoTIFF (.tif)** – tilrådd | Barmark, 0,25–1 m rute, EUREF89 UTM 32 eller 33, NN2000 |
| ✅ Topocad DTM (.dtm) | Blir gjort om til 0,5 m rutenett |
| ✅ LAS/LAZ | Eigen LiDAR – bakkepunkt (klasse 2) blir rutenett |
| ✅ XYZ/CSV/TXT/PXY | Austing nording høgd per linje |
| ⛔ OBJ, PLY, bilete | Manglar koordinatar |

1. **ANALYSER FIL** – SNOWMAN viser koordinatsystem, oppløysing, dekning, feil og åtvaringar.
2. Store filer (over 1 GB): **ANALYSER FRÅ STI** og klipp ut eit utsnitt (2–6 km).
3. Gi laget namn og **vel høgdesystem** (NN2000 frå hoydedata.no og landmålar, ellipsoidisk frå eiga drone/GNSS).
4. **IMPORTER TIL BIBLIOTEKET**. Fleire lag kan liggje saman; rekkjefølgja (▲▼) avgjer kva som gjeld der dei overlappar.

Utan eiga skanning: last ned DTM 1 m frå hoydedata.no. Kjem terrenget frå SNOWMAN Office, skjer alt dette på kontoret.

## 5.1 Terrengfargar (dronefoto / ortofoto)

Originale fargar frå eit dronefoto (ortomosaikk) eller ortofoto kan leggjast oppå terrenget – i kartet og i 3D – så
føraren kjenner att vegar, bygg, skog og stein. **Fargane er eit eige lag.** Høgdene kjem framleis frå terrengmodellen
over, og fargane rører aldri snødjupna.

![Dronefoto i kartet](bilete/sd33_fargar_2d.jpg){width=90%}

![Dronefoto på terrenget i 3D](bilete/sd34_fargar_3d.jpg){width=90%}

**Innst. › Terreng › TERRENGFARGAR:**

![Terrengfargar i Innst. › Terreng](bilete/sd35_innst_fargar.jpg){width=60%}

| Format | |
|---|---|
| ✅ **GeoTIFF (.tif)** – tilrådd | RGB eller RGBA (8 bit) rett frå droneprogrammet (ortomosaikk), EUREF89 UTM 32 eller 33 |
| ✅ WGS 84 UTM 32/33 | Godteke – kontroller fotoet mot køyresporet (sjå under) |
| ✅ Fil med høgder **og** fargar | Fargane blir henta ut som fargelag; høgdene blir importerte som terreng (over) |
| ⛔ PDF, JPG/PNG utan koordinatar | Eksporter som GeoTIFF |

1. Lim inn stien til fila (Shift + høgreklikk › «Kopier som bane») og trykk **ANALYSER FRÅ STI**. Mindre filer kan
   lastast opp med **ANALYSER OPPLASTA FIL**.
2. SNOWMAN viser oppløysing, storleik og kor mykje plass laget tek. Fargane blir lagra med om lag 7 cm oppløysing
   (finare gir ikkje betre bilete i maskina) – ei fil på fleire GB blir typisk 20–100 MB.
3. Gi laget namn og trykk **IMPORTER FARGELAGET**. Importen går i bakgrunnen med låg prioritet; køyringa går som vanleg.
   Ei ortomosaikk på 4 GB tek om lag 5–15 minutt. **Ligg fila på Google Disk eller eit nettverk, kopier ho til lokal
   disk først.**
4. Kjeldefila blir aldri endra eller flytt.

**Vising:**

| Innstilling | |
|---|---|
| **ORIGINALE TERRENGFARGAR: PÅ/AV** | Viser eller skjuler fargelaga. Følgjer òg BAKGRUNN (kart/terreng) – bakgrunn av skjuler fargane. |
| **Fargemetning** 0–200 % | 100 % = originalfargane. Lågare = blassare, høgare = sterkare fargar. |
| **Lysstyrke, kontrast** 50–150 % | Gjer fotoet lysare/mørkare eller skarpare. |
| **Gjennomsikt** 0–90 % | Let bakgrunnskartet skine gjennom fotoet. |
| **HØGDEKURVER OPPÅ FOTOET I 3D** | Høgdekurvene i 3D oppå fotoet (standard: av). |
| **FARGAR TILBAKE TIL ORIGINALEN** | Set metning, lysstyrke, kontrast og gjennomsikt tilbake til standard. |

Spor, snødjupne og tidlegare spor ligg alltid oppå fotoet. Der det ikkje finst fargelag, blir vanleg bakgrunn brukt.

**Ligg fotoet skeivt?** Køyr sakte langs ein skarp kant (vegkant, bygningshjørne) og sjå om sporet følgjer kanten i
fotoet. Er det ein fast skilnad (t.d. når fila er merkt WGS 84), slett laget og importer på nytt med **Flytt fargelaget
mot nord / aust** (meter).

# 6 Skjermbiletet

![Hovudskjermen i ny vising (under preparering)](bilete/sd01_hovudskjerm.jpg){width=100%}

## 6.1 Topplinja

- **Logo og versjon** øvst til venstre.
- **Fargeskalaen** viser kva fargane på kartet tyder (raud = under 0,3 m, … blå = over 1,6 m). Grensene kan endrast
  under Innst. › Snødjupne. «Preparert (ikkje målt)» og «Blek = tidlegare spor» viser spor utan måling.
- **GNSS-status** øvst til høgre: RTK FIX / FLOAT / GPS, tal på satellittar og nøyaktigheit. Under preparering står det
  PREPARERER.

## 6.2 Kartet

- **Kart / 3D / Frontrute / ⋯** øvst til venstre byter vising. **⋯** opnar alle perspektiva (sjå 7).
- **+ / −** zoomar, **⌖** sentrerer på maskina.
- **Kompasset** (N): **LÅST** = nord opp, **ROTERER** = køyreretninga opp. Trykk for å byte.
- **⟲ ⟳** snur kartet. Når prepareringa er stoppa, kan du dra og vri fritt; **⌖ Følg maskina** går tilbake.
- Sporet blir farga etter snødjupna. Raudt kryss = hindring. Linjer = trasear.

## 6.3 Panelet til høgre

| Boks | Kva |
|---|---|
| **SNØDJUPNE (MIDT)** | Snødjupna under midten av maskina no. Grøn ramme = på mål. Står det ein grunn (UTANFOR TERRENGMODELL, KREV RTK FIX …), blir ingen snødjupne vist. |
| **SKJER V / H** | Snødjupna ved venstre og høgre ende av frontskjeret. |
| **FRAMFOR · ESTIMERT** | Estimat framfor maskina frå tidlegare trakka flate (stipla gul ramme = estimat, ikkje måling). Alderen på flata står under. |
| **PÅ TVERS** | Tverrprofil: snøen og terrenget frå venstre til høgre, sett bakfrå. |
| **LANGS** | Lengdeprofil: bak maskina → framfor. |
| **HELLING · IMU** | Fram/bak, side og bakke i grader. |
| **FART, KURS, SPOR, AREAL, TID** | For denne økta. |

**⤢ STOR** på ein profil opnar han i ein eigen, større boks (sjå 8.3).

## 6.4 Knappane nede

| Knapp | Kva |
|---|---|
| **≋ Flate** | Vel kor gammal trakka flate estimatet framfor kan byggje på (sjå 8.2). |
| **▶ START PREPARERING / ■ STOPP** | Startar og stoppar ei økt. Berre økter med Start tel i rapport, areal og prosent preparert. |
| **⛶ Fullskjerm** | Fullskjerm av/på (i kiosk: «Vanleg skjerm» / «Kioskmodus»). |
| **⋯ Meir** | Resten av funksjonane (sjå 9). |

## 6.5 Klassisk vising

Skjermbiletet slik det var før v1.6.194 kan alltid veljast under **Innst. › System › SKJERMBILETE › KLASSISK**. Byte
skjer med ein gong; data og økta blir verande.

![Klassisk vising](bilete/sd08_klassisk.jpg){width=90%}

# 7 Visingar

Trykk **⋯** ved Kart/3D/Frontrute (eller i Meir) for **VEL KARTPERSPEKTIV**:

![Vel kartperspektiv](bilete/sd07_visingsmeny.jpg){width=90%}

| Vising | |
|---|---|
| **Kart** | Ovanfrå. |
| **Førar** | Kartet vippa 50°. |
| **Horisont** | Lågt og langt fram. |
| **3D-terreng** | Bak maskina, med ekte relieff frå terrengmodellen og sporet måla på bakken. |
| **Frontrute** | Som å sjå ut frå førarhuset. |
| **Bakgrunn** | Bakgrunnskart av/på. |

![3D-terreng](bilete/sd02_3d.jpg){width=90%}

![Frontrute](bilete/sd03_frontrute.jpg){width=90%}

# 8 Preparering

## 8.1 Start og stopp

Trykk **▶ START PREPARERING** når du byrjar å preparere, og **■ STOPP PREPARERING** når du er ferdig. Fortare enn
transportgrensa (standard 49 km/t, Innst. › System) blir rekna som transport, ikkje preparering.

## 8.2 Flate – estimat framfor maskina

SNOWMAN hugsar høgda på snøoverflata der maskina har køyrt (1 × 1 m, i 60 døgn). Framfor maskina blir den gamle flata
samanlikna med terrengmodellen, og du får eit **estimat** – merka med stipla gul ramme. Nysnø, vind og setningar etter
siste køyring er ikkje med.

![Flate-valet](bilete/sd05_flate.jpg){width=90%}

| Val | Kva |
|---|---|
| AV | Berre målingane i denne økta. |
| 3 / 5 / 10 / 15 / 24 / 48 / 72 timar | Flata frå så mange timar tilbake. |
| **Siste trakking** | Flata frå den siste trakkinga før denne økta, same kor lenge sidan. Berre den trakkinga blir vist blek – det du køyrer no, viser sporet i økta. |

Etter mykje nysnø: **Innst. › Kart og GNSS › GLØYM TIDLEGARE OVERFLATE**.

Dei tidlegare spora blir henta for eit område dobbelt så stort som kartet, og på nytt når maskina nærmar seg kanten
(høgst kvart 15. sekund under køyring). Det kan difor ta nokre sekund før dei kjem fram i nye område.

## 8.3 Profilane

Trykk på den vesle profilen i panelet (eller **⤢ STOR**, eller **Meir › Profil langs / Profil på tvers**). Boksane kan
flyttast (dra i tittellinja) og skalerast (dra i hjørnet), og begge kan vere opne samstundes. Talet over profilen er
snødjupna; gul stipla del er estimat. Lukk med **✕**.

![Profil langs og på tvers i eigne boksar](bilete/sd06_profilboksar.jpg){width=100%}

## 8.4 Framskriving av maskina

Posisjonen kjem 10 gonger i sekundet, men er nokre tidels sekund gammal når skjermen viser han. SNOWMAN skriv difor
maskina litt fram. Standard er **0,65 s**. Heng maskina etter eller er ho føre på kartet, juster med **− / +** under
**Innst. › Kart og GNSS › FRAMSKRIVING AV MASKINA**.

# 9 Meir

![Meir](bilete/sd04_meir.jpg){width=90%}

| Gruppe | Knappar |
|---|---|
| **Profil** | Profil langs, Profil på tvers |
| **Kartlag** | Snødjupne, Spor, Maskin (av/på) |
| **Verktøy** | HUD, Vêr, AI |
| **System** | Innst. (innstillingar), Reset spor (spør først) |

**Vêr** viser vêrmelding og snøproduksjonsvêr. **AI** gir prepareringsråd (snøkart, når ein bør preparere, hol, kvalitet)
rekna lokalt i maskina utan nett. Alt er merka som forslag og estimat – føraren avgjer.

# 10 Trasear, hindringar og forbodne område

**Innst. › Trasear**:

![Innst. › Trasear](bilete/sd17_innst_trasear.jpg){width=60%}

- **✎ TEIKN NY TRASÉ PÅ KARTET**: trykk på kartet for kvart hjørne rundt bakken, **FERDIG**, gi namn, vanskegrad og
  eventuell måldjupne.
- **HENT OMRISS FRÅ TERRENGMODELLEN**: når terrengmodellen er målt for éin bakke.
- **⛔ TEIKN FORBODE OMRÅDE** (veg, bygg, bekk, parkering): raudt varsel når maskina kjem inn.
- **⚠ LEGG INN HINDRING** (hydrant, snøkanon, heismast, stein, kum): raudt varsel 10 m før skjeret når hindringa ligg i
  køyrebana, med nedteljing og pip – på skjermen og på HUD.
- Oransje i ein trasé er areal fresen ikkje har gått over i dag. Prosent preparert blir rekna per prepareringsdøgn
  (kl. 12–12).

Måldjupne (**Innst. › Måldjupne**) seier kor mykje snø løypa skal ha. Innanfor toleransen står det **✓ PÅ MÅL**, under
blir talet raudt (**▼ UNDER MÅL**), over blått (**▲ OVER MÅL**). Ein trasé kan ha eiga måldjupne.

# 11 Kopling til SNOWMAN Office

Valfritt. **Innst. › Trasear › Kopling til SNOWMAN Office**:

![Kopling til SNOWMAN Office](bilete/sd22_innst_office_kopling.jpg){width=60%}

| Felt | Verdi |
|---|---|
| Namn på maskina | t.d. «PB 600 nr. 1» (vist på kontoret) |
| Adresse til PC-en med Office | fast IP-adresse til kontor-PC-en, t.d. `192.168.1.20` |
| Port | `8790` |
| Adresse ute / Port ute | valfritt: namnet på anlegget (t.d. `fjellsetra.duckdns.org`) og `8791` – for sanntid over mobilnett |
| Sanntid til kontoret | PÅ – posisjon og snødjupne kvart 10. sekund |
| Brukarnamn / passord | brukar med rolla **maskin** i SNOWMAN Office (ikkje NTRIP-brukaren) |

Slå på, **LAGRE KOPLINGA** og **⇩ HENT FRÅ OFFICE** (på wifi på anlegget).

- **Ny anleggspakke:** maskina lastar ho ned sjølv og viser **📦 Ny anleggspakke – TA I BRUK / SEINARE**. Ingenting blir
  endra før du trykkjer **TA I BRUK**, og berre når prepareringa er stoppa. Gjer ei kontrollmåling etter nytt terreng.
- **↶ ANGRE** går tilbake til det du hadde før. **🗑 SLETT PAKKA FRÅ KONTORET** gir maskina att det ho hadde før kontoret.
- **✉ SEND FORSLAG TIL KONTORET:** ny hindring, trasé eller merknad.

# 12 Rapport, drivstoff og historikk

**Innst. › Rapport:** rapport per prepareringsdøgn (kl. 12–12) som **PDF** (med kart) eller **CSV/Excel**: tid med prep,
køyrd lengd og areal, prosent preparert og snødjupne per trasé, og drivstoff. Med **automatisk lagring** blir rapportane
lagra i ei mappe kvart 5. minutt og når prep blir stoppa. Ligg mappa i OneDrive, Google Drive eller Dropbox, blir dei
lasta opp når PC-en har nett.

![Innst. › Rapport](bilete/sd19_innst_rapport.jpg){width=60%}

**Innst. › Drivstoff:** fyll tanken heilt opp kvar gong og skriv inn literane (og gjerne timeteljaren). SNOWMAN reknar
liter per time og liter per daa preparert.

**Innst. › Historikk:** spel av ei økt (**▶ SPEL AV**), sjå alle samla (**▦ SAMLA**), eller **VIS TRAKKA OMRÅDE** for ein
periode – fargen viser kor lenge sidan det vart køyrt.

Demo og simulator er alltid merka TEST og tel aldri i summane.

# 13 HUD og driftsleiar på mobil

**Meir › HUD**: snødjupna i store tal for frontruta.

- **HUD på denne PC-en:** på ein eigen skjerm.
- **HUD på mobil eller nettbrett:** slå på, skann QR-koden med mobilen (same nett som PC-en), og trykk **FULLSKJERM** og
  **SPEGLING** på HUD-en. Legg mobilen under HUD-filmen – spegling gjer at teksten blir rett i ruta.
- **VIS QR FOR DRIFTSLEIAR:** driftsleiaren ser maskinene, kartet og dagsrapporten på mobilen – berre lesing.

![HUD (spegla for frontruta)](bilete/sd31_hud.jpg){width=70%}

Kjem ikkje HUD-en opp på mobilen: sjekk at mobilen er på wifi (ikkje mobildata) og at Python fekk lov i
Windows-brannmuren (privat nettverk).

# 14 System

**Innst. › System:**

![Innst. › System](bilete/sd21_innst_system.jpg){width=60%}

| Del | |
|---|---|
| Tastatur på skjermen | AUTO (kjem når du trykkjer med fingeren), ALLTID eller AV. |
| **Yting** | LETT, NORMAL eller KRAFTIG – kor mykje skjermen teiknar (sjå 14.1). |
| **Skjermbilete** | NY VISING eller KLASSISK. |
| **Kioskmodus** | Start automatisk når PC-en startar, og start i kioskmodus. |
| **PIN-kode** | 4–8 siffer for å gå ut av kiosk. **LÅS INNSTILLINGANE (FØRARMODUS)**: Innst. spør etter PIN, og rett kode opnar i 15 minutt. Gløymd kode: slett `kioskPinHash` i `data/ui-config.json`. |
| Transport | Transportgrensa (standard 49 km/t). |
| Demo | **▶ START DEMO**: ei tenkt maskin med simulert snø, alltid merka DEMO. Trykk på DEMO-merket for å stoppe. |
| **Feltlogg** | **START LOGG** ved prøving i maskina. Loggen har det mottakaren sender og det SNOWMAN reknar ut, ingen passord. Send han til Alpindata om noko ikkje stemmer. |
| **Oppdatering** | **HENT SISTE VERSJON** (krev nett), **START SNOWMAN PÅ NYTT**, **↶ GÅ TILBAKE TIL FØRRE VERSJON** (verkar utan nett). Terreng, kalibrering og historikk blir ikkje rørte. |

Maskinene hentar alltid den versjonen Alpindata har prøvd og godkjent (greina «stabil»).

## 14.2 Varsel om ny versjon

SNOWMAN ser sjølv etter ny godkjend versjon: eitt minutt etter oppstart og så kvar 6. time når maskina har nett, og
med ein gong ho får kontakt med SNOWMAN Office (Office sender det vidare). Ingenting blir henta eller endra før du
trykkjer **HENT NO**.

Er det ein ny versjon, kjem det ein **prikk på Meir** og knappen **⬆ Ny versjon** under SYSTEM:

![Prikk på Meir og knappen Ny versjon (eksempel)](bilete/sd24_oppd_meir.jpg){width=90%}

**Ny versjon** opnar Innst. › System. Øvst står kva som er nytt:

![Varselet i Innst. › System (eksempel)](bilete/sd25_oppd_system.jpg){width=60%}

| Knapp | |
|---|---|
| **HENT NO** | Hentar den nye versjonen og startar SNOWMAN på nytt (om lag eitt minutt). Innstillingar, terreng, kalibrering og historikk blir verande. |
| **SEINARE** | Gøymer prikken i 12 timar. Varselet står framleis i Innst. › System. |

Er det ei **viktig retting**, kjem eit raudt vindauge med ein gong prepareringa er stoppa:

![Viktig retting (eksempel)](bilete/sd26_oppd_viktig.jpg){width=90%}

Under preparering blir det aldri vist noko vindauge, og det går ikkje an å oppdatere. Varselet kjem att når du stoppar.
Verkar ikkje den nye versjonen: **↶ GÅ TILBAKE TIL FØRRE VERSJON** (14).

Oppdateringa hentar berre programmet for maskina (om lag 4 MB), ikkje heile pakka. Maskiner med v1.6.215 eller eldre
hentar heile pakka (om lag 12 MB) éin gong til.

## 14.1 Yting – Lett, Normal eller Kraftig

Hakkar kartet, eller heng maskina etter på ein eldre PC, vel du eit lågare nivå. Trykk **i** ved YTING, så måler
SNOWMAN PC-en (prosessor, minne, grafikk og kor mange bilete i sekundet skjermen klarer) og viser kva som er tilrådd.
**BRUK TILRÅDD** byter med ein gong. Skjermen startar då på nytt. Det går berre når prepareringa er stoppa.

![Yting – tilråding for PC-en (testmaskin)](bilete/sd23_yting_info.jpg){width=90%}

| | Lett | Normal | Kraftig |
|---|---|---|---|
| Passar for | Eldre/svake PC-ar: 4 GB minne, eldre Intel HD-grafikk (t.d. Surface Pro 3) | Vanlege PC-ar: 8 GB, Intel HD/UHD 520–630 (t.d. Surface Pro 4) | Nye PC-ar: Iris Xe, Arc eller eige grafikkort |
| Kart og profil | 1× oppløysing | Skjermoppløysing | Skjermoppløysing |
| Sporet på kartet | Éi flate kvart sekund (éin farge) | Striper med farge på tvers | Striper med farge på tvers |
| Posisjon på skjermen | 2–3 gonger i sekundet | 5 gonger i sekundet | 10 gonger i sekundet |
| 3D og frontrute | 20 bilete/s, låg detalj | 30 bilete/s | 60 bilete/s, høg detalj |

Berre visinga blir påverka. Målingane, økta, rapportane og det som går til Office er like i alle tre.

# 15 Feilsøking

| Det står / skjer | Grunn og løysing |
|---|---|
| **UTANFOR TERRENGMODELL** | Ingen terrengmodell under maskina. Legg inn terreng (5) eller hent frå Office. |
| **KALIBRERING MANGLAR** | Lagre kalibreringa (4.2). |
| **IKKJE MÅLT – KREV RTK FIX** / RTK FLOAT | Ventar på FIX. Sjekk korreksjonane (3.1) og fri sikt. |
| **INGA GNSS-HØGD** / GNSS AV | Ingen posisjon frå mottakaren: COM-port, kabel, eller porten er open i UPrecise. |
| **FEIL – SJEKK HØGDESYSTEM/KALIBRERING** | Snødjupna er urimeleg (t.d. mange meter). Sjekk antennehøgd, høgdesystem på terrenglaget og kontrollmål. |
| Maskina heng etter / er føre på kartet | Juster framskrivinga (8.4). Hakkar det òg, vel lågare yting (14.1). |
| Dronefotoet ligg skeivt | Sjå 5.1 – importer på nytt med «Flytt fargelaget mot nord/aust». |
| Maskina hoppar på kartet under køyring | Sjå etter «Posisjonen kjem … seinare enn vanleg» i loggen (Innst. › System). Prøv **Flate AV** og send loggen til Alpindata. |
| Snødjupna hoppar ved bru, bekk, fylling | Terrengmodellen har bekk eller fylling under – ikkje GPS-feil. |
| Konsollvindauget står med «Velg» | Trykk Esc. |
| Ny versjon verkar ikkje | Innst. › System › **↶ GÅ TILBAKE TIL FØRRE VERSJON**. |
| Prikk på Meir | Ny versjon er klar (14.2). Hent han når maskina står. |

Send gjerne skjermbilete, feltlogg og rapporten frå FEILSØK RTK til Alpindata.

# 16 Snøggreferanse for føraren

1. Start PC-en – SNOWMAN kjem opp av seg sjølv (kiosk).
2. Vent på **RTK FIX** øvst til høgre.
3. Vel **≋ Flate** (t.d. Siste trakking) om du vil ha estimat framfor.
4. Trykk **▶ START PREPARERING**.
5. Følg snødjupna i panelet: grønt = på mål, raudt = for lite, blått = for mykje.
6. Raudt varsel = hindring eller forbode område framfor.
7. Trykk **■ STOPP PREPARERING** når du er ferdig.
