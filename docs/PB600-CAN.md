# PistenBully 600 SCR – maskindata frå CAN til SNOWMAN (forundersøking)

Status 2026-10-08: **forundersøking – ingen kode, inga tilkopling.** Første mål er å finne rett CAN-/diagnosedokumentasjon
for PB600 SCR og avgjere kva maskindata SNOWMAN kan hente utan ekstra sensorar.
Oppdatert 2026-10-08: maskina er truleg frå ca. 2020 – sjå kap. 1b (truleg Cummins X12-generasjonen).

**Merking i dette dokumentet** (vi gjettar aldri pinout, CAN-ID-ar eller signaldefinisjonar):

| Merke | Tyder |
|---|---|
| **[D]** | Dokumentert i ei kjelde (lenkje oppgitt) |
| **[S]** | Standard SAE J1939 – gjeld *om* motorstyringa sender meldinga; må stadfestast i CAN-logg frå maskina |
| **[O]** | Må observerast i CAN-logg frå maskina |
| **[H]** | Hypotese – ikkje stadfesta |
| **[E]** | Eigaren sine funn (ikkje kontrollert her) |

---

## 1. Maskina: kva generasjon er «PB600 SCR»?

| Opplysning | Merke | Kjelde |
|---|---|---|
| PB600 Polar SCR (katalog 3/2013): motor **Mercedes-Benz OM 460 LA**, 6 syl., 12,8 l, 375 kW (510 PS), **Tier 4i**, SCR-katalysator, AdBlue-tank 40 l | [D] | [Brosjyre 600 Polar SCR (DE)](https://static1.squarespace.com/static/592c1631c534a5adf88fa047/t/5c896fa3f4e1fc8e31044866/1552510902783/broschuere_600_Polar_SCR_de.pdf) |
| 24 V-anlegg, 24 V/140 A generator, 2 × 12 V/135 Ah batteri | [D] | same |
| «**PSX-Leitrechner**» for sentral styring og diagnose om bord; 10,4" touchskjerm og **TerminalControlCenter (TCC)** | [D] | same |
| Maskina er fjerndiagnostiserbar; **Com-Box** (standard) for driftsdata, telemetri og servicekommunikasjon | [D] | same |
| SNOWsat (snødjupne og flåtestyring) som tilleggsutstyr | [D] | same, og [datablad PB600](https://www.pistenbully.com/_Resources/Persistent/a/8/9/7/a89723a64173f56b81bc6583094a1aa75e5ff8ab/Datenblatt_PistenBully_600_EN_AWB.pdf) |
| Dagens PB600 (Stage V) har **Cummins X12** – altså ein annan motor/annan generasjon enn 2012–2018-maskina | [D] | [datablad PB600](https://www.pistenbully.com/_Resources/Persistent/a/8/9/7/a89723a64173f56b81bc6583094a1aa75e5ff8ab/Datenblatt_PistenBully_600_EN_AWB.pdf) |

**Konsekvens:** Kva motorstyring (ECU) OM 460 LA Tier 4i har, og kva J1939-meldingar ho sender, er **[H]** til vi har
chassisnummer/årsmodell og ein CAN-logg. Eksakt WKU/chassisnummer trengst for å bestille rett *Planbuch/Schaltplan*.

### 1b. Oppdatering 2026-10-08: maskina er truleg frå ca. 2020 [E]

Eigaren meiner no at maskina mest truleg er frå rundt 2020. Då er ho truleg av **den nye PB600-generasjonen**, ikkje
OM 460-generasjonen:

| Opplysning | Merke | Kjelde |
|---|---|---|
| Kässbohrer lanserte «den nye PistenBully 600» med **Cummins X12** og **EU Stage V** i oktober 2018 (nyheit datert 25.10.2018); partikkelfilter (DPF) som standard | [D] | [PistenBully: «Keiner ist sauberer» (2018)](https://www.pistenbully.com/en/news/2018/keiner-ist-sauberer) |
| Cummins X12, 11,8 l, 382 kW, Tier 4f / Stage V, AdBlue-tank 38 l, 24 V/180 A generator, **iTerminal** med 10" touchskjerm, SNOWsat (V1/V3) som tillegg | [D] | [Datablad 600 Polar](https://www.pistenbully.com/_Resources/Persistent/7/7/1/7/7717940ef3ff72d02d9662034d0c782232008343/Datenblatt_600Polar_EN.pdf), [Prospekt PB600](https://www.pistenbully.com/_Resources/Persistent/8/3/e/2/83e26474be2719dcdc9dfff552669b47bae197e5/PB_600_Prospekt_EN.pdf) |
| Automatisk nivåregulering i sidehelling og SlopeTracer → maskina har truleg helnings-/posisjonsgivarar | [D] funksjonane / [H] givarane | Prospekt PB600 |
| Fjorårsmodellar seld i 2019–2020 kan framleis ha Mercedes-motor | [H] | – |

**Slik avgjer du generasjonen på maskina (utan verktøy):**
- Motoren: står det **Cummins** (X12) eller **Mercedes-Benz** (OM 460/OM 471) på motoren/typeskiltet?
- Skjermen: **iTerminal** (ny generasjon) eller eldre TCC-terminal?
- Chassisnummer/WKU og byggjeår på typeskiltet.

**Kva det endrar (om det er Cummins X12):**
- Instruksjonsboka i kap. 2 gjeld ein eldre generasjon. Feilkodane der er berre ein peikepinn; vi treng
  dokumentasjon for den nye generasjonen.
- Cummins X12 er ein vanleg lastebil-/anleggsmotor, og slike motorstyringar sender normalt standard J1939
  (turtal, last, temperatur, forbruk, DEF/AdBlue, DPF, DM1-feilkodar) **[H]** – sannsynleg, men må stadfestast **[O]**.
- I tillegg kjem truleg data frå eksosreinsinga (DPF-sot/regenerering, AdBlue-kvalitet) som standard J1939-meldingar **[S]/[O]**.
- Fres-, ramme- og skjerdata er framleis proprietære **[O]** – men nyare maskin gjer det meir sannsynleg at dei finst
  elektronisk **[H]**.

## 2. Kva veit vi om CAN og sensorar på PB600 (eldre generasjon)?

Frå [instruksjonsboka PB600/600 Polar «From WKU 5 826 MA A L 011021»](https://telemet.com/_manuals/Pistenbully/PB600/600-ab-011021_en.pdf)
(OM 460 LA, EUROMOT III – **eldre enn SCR-generasjonen**, men same familie):

| Opplysning | Merke |
|---|---|
| Feilkode-undergruppe «7 = **CAN monitoring**», og feil «7,2,043 **No engine data available on CAN**» → motordata går over CAN til styresystemet | [D] (eldre gen.) |
| «3,2,002 **Length measuring system, tiller-depth cylinder**» → fresedjupna har **lengdemåling i sylinderen** | [D] (eldre gen.) |
| «3,2,001 **Length measuring system, lifting cylinder**» → løftesylinderen for bakre ramme har **lengdemåling** | [D] (eldre gen.) |
| «3,2,005/006 Tiller-depth sensor for lifting/lowering defective» | [D] (eldre gen.) |
| Fresedjupna blir vist på terminalen | [D] (eldre gen.) |
| Frontskjeret (løft, tilt, sving, venger) blir styrt med joystick; **inga posisjonsgivarar for skjeret er nemnde**, berre «Front-equipment detection» (16,3,037) | [D] (eldre gen.) |
| Bussfart, ID-ar, kva buss motor og fres ligg på, diagnosekontakt og pinout: **ikkje skildra** i instruksjonsboka | – |

**Vurdering:** Fresedjupn og løft av bakre ramme er truleg målte verdiar (sylinder med lengdemåling) som styresystemet
kjenner – og dermed **truleg** finst på ein CAN-buss **[H]**. Om dei ligg på ein buss vi kan lytte på (og ikkje berre
internt i PSX-styringa), må **[O]** observerast. Sideposisjon, fresturtal, kontakttrykk og flytestilling: **[H]/[E]**.
«0–1000»-verdiane (0 = venstre, 500 = midten, 1000 = høgre) er **[E]** – kjelda bør leggjast ved her.

Frontskjeret: ingen dokumentasjon på absolutte posisjonsgivarar → planlegg med at det **ikkje** finst **[H]**; eventuelt
eigne vinkel-/lengdegivarar seinare.

## 3. Diagnosekontakt, pinout og bussfart

| Punkt | Status |
|---|---|
| Diagnosekontakt, plassering og type på PB600 SCR | **Ukjend** – må finnast i Planbuch/servicehandbok (826 11720) eller sjåast på maskina **[O]** |
| *Om* maskina har ein standard J1939-kontakt (Deutsch HD10-9-1939, 9-pinnar): A = batteri −, B = batteri +, C = CAN_H, D = CAN_L, E = skjerm, F/G = J1708, H/J = OEM-/reiskaps-CAN | **[S]** – [Copperhill: J1939/13](https://copperhilltech.com/blog/sae-j193913-offboard-diagnostic-connector-deutsch-hd1091939-/). **Ikkje bruk før kontakten er stadfesta på maskina.** |
| Bussfart: J1939 er normalt 250 kbit/s (J1939-11) eller 500 kbit/s (J1939-14) | **[S]**; PB600 sin faktiske fart **[O]** (adapter i lyttemodus kan prøve 250/500 utan å forstyrre) |
| Kva buss motoren og fresa/bakre utstyr ligg på (CAN 1/CAN 2) | **[O]** / Planbuch |

## 4. Standard J1939-meldingar som truleg er nyttige [S]

Gjeld berre om motorstyringa/maskina sender dei – **[O]** stadfest i logg. PGN/SPN frå
[Woodward easYgen J1939-protokoll](https://support.woodward.com/file.php/8090PAZXYXHXGT8089993AB4A0F/easYgen-3000XT-Series-1939-Protocol.pdf);
skalering etter SAE J1939-71 må kontrollerast mot DBC før bruk.

| Variabel i SNOWMAN | J1939 | PGN (des / hex) | SPN |
|---|---|---|---|
| `engineRPM` | EEC1 | 61444 / 0xF004 | 190 |
| `engineLoad` (moment %) | EEC1 / EEC2 | 61444 / 61443 | 513 / 92 |
| `coolantTemperature` | ET1 | 65262 / 0xFEEE | 110 |
| oljetrykk | EFL/P1 | 65263 / 0xFEEF | 100 |
| `operatingHours` | HOURS | 65253 / 0xFEE5 | 247 |
| `fuelConsumption` (l/t) | LFE | 65266 / 0xFEF2 | 183 |
| totalt drivstoff brukt | LFC | 65257 / 0xFEE9 | 250 |
| `fuelLevel` | DD | 65276 / 0xFEFC | 96 |
| `adBlueLevel` | AdBlue-tank | 65110 / 0xFE56 | 1761 |
| feilkodar (SPN/FMI) | DM1 | 65226 / 0xFECA (fleirpakke via BAM) | – |
| `vehicleSpeed` | CCVS1 | 65265 / 0xFEF1 | 84 – **[H]**: hydrostatisk beltemaskin sender truleg ikkje hjulbasert fart; kan vere proprietær. GNSS gir fart uansett. |
| køyreretning | – | – | **[H]** proprietær; GNSS gir retning når maskina køyrer |

## 5. Proprietære PB600-signal (fres, bakre ramme, skjer) [O]

Kan ikkje gjettast. Metode når vi har logg-oppsett:
1. Logg rå CAN (alle ID-ar, tidsstempel) i lyttemodus med maskina i ro, motor på.
2. Utfør **éin** funksjon om gongen med kjende steg: fresedjupn +/−, løft/senk bakre ramme, sideflytt venstre → midt → høgre,
   fres på/av, flytestilling – og noter tid og kva TCC-terminalen viser.
3. Finn ID-ar/byte som endrar seg berre med den funksjonen; samanlikn med verdien på terminalen (fresedjupna blir vist der).
4. Skriv kvar funnen definisjon inn her med merket **[O]**, ID, byte, skalering og korleis han vart stadfesta.

Det kan vere enklare å be **Kässbohrer** om grensesnittdokumentasjon: maskina har Com-Box og SNOWsat-grensesnitt, så
produsenten har truleg ei definert dataflate **[H]**. Kontakt via
[PistenBully kundeservice / kontaktpersonar](https://pistenbully.com/en/services/pistenbully-customer-service).

## 6. USB-CAN-adapter til Windows-PC-en

Krav: galvanisk isolert, **lyttemodus (listen-only)**, Windows 10/11, støtta av `python-can`, 250/500 kbit/s.

| Adapter | Isolasjon | Lyttemodus | Merknad |
|---|---|---|---|
| **PEAK PCAN-USB opto-decoupled (IPEH-002022)** | Ja, opptil 500 V [D] | `python-can`: `state=BusState.PASSIVE` [D] | D-Sub 9 (CiA 106), 5 kbit/s–1 Mbit/s, drivarar for Windows 10/11 [D]. **Tilrådd.** [PEAK](https://www.peak-system.com/products/hardware/external-pc-interfaces/pcan-usb/?&L=1), [python-can PCAN](https://python-can.readthedocs.io/en/v4.3.1/interfaces/pcan.html) |
| Kvaser Leaf Light HS v2 | Ja [D] | **Nei** i følgje databladet [D] | Utelukka på grunn av manglande lyttemodus. [Datablad](https://www.farnell.com/datasheets/1885452.pdf) |
| ELM327 / Bluetooth OBD2 | – | – | Ikkje eigna (eigaren vil heller ikkje bruke det) |

Treng i tillegg: overgang frå maskinkontakten (når han er kjend) til D-Sub 9, **utan** termineringsmotstand (bussen er
allereie terminert), og sikring på eventuell straumforsyning.

## 7. Tryggleik og reglar

- **Berre lytting.** Adapteren i lyttemodus og ingen sendekode i SNOWMAN. Lyttemodus hindrar òg at adapteren sender
  kvittering (ACK) – han er usynleg på bussen.
- Ingen ekstra termineringsmotstand; kople til med tenninga av; galvanisk isolasjon mellom maskin og PC.
- Avklar garanti/serviceavtale med Kässbohrer før fysisk tilkopling.
- CAN-loggar kan innehalde maskin- og føraråtferd → same personvernreglar som feltloggen (sjå VEGEN-VIDARE kap. 10).

## 8. Plan for SNOWMAN (når 1–3 er avklart)

Eige lag `maskindata` (ny modul) som:
1. Opnar adapteren i lyttemodus (`python-can`), og **loggar rå CAN** til fil i feltloggen (for analyse og seinare funn).
2. Dekodar standard J1939 (kap. 4) → `engineRPM`, `engineLoad`, `coolantTemperature`, `fuelLevel`, `fuelConsumption`,
   `adBlueLevel`, `operatingHours`, feilkodar (DM1).
3. Dekodar stadfesta PB600-signal (kap. 5) → `tillerDepth`, `tillerLiftPosition`, `tillerSidePosition`, `tillerRPM`,
   `tillerActive`; og berre om dei finst: `bladeLiftPosition`, `bladeTilt`, `bladeAngle`.
4. Koplar dataa til resten av SNOWMAN: **fres aktiv** avgjer preparert areal (betre enn fartsgrensa – 49 km/t frå v1.6.184, Innst. › System),
   **målt drivstoff** erstattar estimatet i rapporten, fresedjupn/sideposisjon gir rett plassering av fresa i kartet,
   feilkodar og temperaturar i feltloggen, med varsling (sjå kap. 8b).

## 8b. Feilkodar og varsling (DM1) – plan, ingen kode

Lagt til 2026-10-22 etter spørsmål frå eigaren: kan SNOWMAN varsle om feilkodar når han er kopla til CAN?
Svar: ja, for aktive feilkodar som motorstyringa sender sjølv **[S]/[O]**. Alt under er berre lytting.

**Kva SNOWMAN kan lese**

| Kva | J1939 | Merke | Merknad |
|---|---|---|---|
| Aktive feilkodar | DM1, PGN 65226 / 0xFECA | [S] | Blir sendt av seg sjølv (normalt kvart sekund) når det finst aktive feil. Fleire feil → fleirpakke via BAM (TP.CM 60416 / TP.DT 60160). |
| Lampestatus | DM1 byte 1–2 | [S] | Motorlampe (MIL), raud stopplampe, gul varsellampe, «protect» – og om lampa blinkar. |
| Kvar feil | DM1, 4 byte per feil | [S] | **SPN** (19 bit, kva komponent), **FMI** (5 bit, kva type feil), **OC** (7 bit, kor mange gongar). |
| Eldre/lagra feil | DM2, PGN 65227 | [S] | **Kan ikkje hentast**: må etterspørjast (request, PGN 59904), og SNOWMAN sender aldri. SNOWMAN lagar i staden eigen historikk frå han koplar seg på. |
| Partikkelfilter | DPFC1 (PGN 64892) m.fl. | [S] – kontroller PGN/SPN mot J1939-71 | Regenerering aktiv / treng regenerering, sotnivå. |
| PistenBully-feilkodar (t.d. «7,2,043») | proprietære | [O] | Kjem frå maskinstyringa, truleg ikkje standard J1939. Må finnast i logg eller fåast frå Kässbohrer. |

**Varsling i SNOWMAN**

| Hending | Varsel |
|---|---|
| Raud stopplampe i DM1 | Raudt varsel med éin gong på skjerm og HUD, med SPN-tekst |
| Gul varsellampe / ny feilkode | Gult varsel, kan kvitterast av føraren (berre i SNOWMAN – aldri på maskina) |
| Feilkode borte frå DM1 | Logg «løyst» med varigheit |
| Eigne grenseverdiar (innstillbare) | Kjølevasstemperatur, oljetrykk, lågt drivstoff, lågt AdBlue (t.d. under 15 % før nattøkt), DPF-regenerering i gang («ikkje stans motoren») |
| Driftstimar passerer serviceintervall | Påminning om service (intervall per maskin i innstillingane) |

**Kvar varselet havnar**
- Feltloggen: tid, GNSS-posisjon, SPN/FMI/OC, lampestatus, kva maskina gjorde (fart, preparering på/av).
- Rapporten: feilkodar per økt og per maskin.
- Driftsleiar: i driftsleiarvisinga på mobil (`/leiar`, v1.6.92) og via serveren i v1.8 (varsel med maskin, posisjon og tid).

**Tekst til feilkodane**
- SPN-namn frå ein tabell i SNOWMAN (standard J1939) **[S]**.
- Nøyaktig feilskildring og tiltak for Cummins X12 krev Cummins si feilkodeliste **[O]** – må skaffast og leggjast inn som tabell.
- Ukjend kode blir vist som «SPN 1234 / FMI 3» – aldri gjetta tekst.

**Reglar**
- Maskina sin eigen skjerm er alltid primærvarslinga. SNOWMAN supplerer og dokumenterer.
- SNOWMAN kvitterer eller slettar aldri feilkodar på maskina (det ville kravd sending).
- Feilkodar med posisjon og tid kan seie noko om føraren → same personvernreglar som feltloggen (VEGEN-VIDARE kap. 10).

## 9. Opne punkt – å finne (eigaren si liste)

| # | Punkt | Status |
|---|---|---|
| 0 | Generasjon: Cummins X12 (2019→) eller Mercedes (–2018)? | Sjå motor, skjerm og typeskilt (kap. 1b) |
| 1 | Planbuch/Schaltplan for rett generasjon (truleg ca. 2020) | Trengst chassisnummer; be Kässbohrer/forhandlar |
| 2–4 | Diagnosekontakt, plassering, kontakttype, pinout, CAN-H/CAN-L/jord | Ukjend – Planbuch eller sjå på maskina |
| 5 | Bussfart | [O] – lyttemodus 250/500 |
| 6–7 | Kva buss motor og fres ligg på | Planbuch / [O] |
| 8 | Standard J1939 PGN/SPN | Liste i kap. 4 [S] – stadfest i logg |
| 9–13 | Proprietære meldingar: fresedjupn, løft, sideposisjon, turtal/aktiv | [O] metode i kap. 5 (eller Kässbohrer) |
| 14 | Absolutte posisjonsgivarar på frontskjer | Ikkje funne i dokumentasjon – truleg nei [H] |
| 15 | USB-CAN-adapter | PEAK PCAN-USB opto-decoupled tilrådd [D] |
| 16 | Sender motoren DM1 på bussen vi lyttar på? | [O] – første CAN-logg, gjerne med ein kjend feil aktiv |
| 17 | Cummins X12 feilkodeliste (SPN/FMI → tekst og tiltak) | Be Kässbohrer/Cummins-forhandlar |
| 18 | PistenBully sine eigne feilkodar på CAN? | [O] / Kässbohrer |
