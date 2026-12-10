![](bilete/cover_office.png){width=100%}

**Gjeld:** SNOWMAN Office 1.5.4 (mappa `kontor/v1.0`), kart og anlegg = godkjend SNOWMAN Snowdeep (no v1.6.213) ·
**Oppdatert:** 10.12.2026 · **Utgjevar:** Alpindata

Manualen blir oppdatert kvar gong SNOWMAN Office eller kartet blir endra. Bileta er tekne med testdata og ei simulert
maskin.

# 1 Kva er SNOWMAN Office?

SNOWMAN Office er programmet på kontor-PC-en på anlegget. Her lagar du anlegget – terreng, trasear, hindringar og
kontrollpunkt – og sender det ut til alle tråkkemaskinene. Du ser maskinene på kartet i sanntid, får forslag frå
førarane og ser statusen til korreksjonane frå SNOWMAN Base.

![Office i samanhengen](bilete/dg01.png){width=100%}

Office har to delar:

| Del | Adresse | Kva |
|---|---|---|
| **Kart og anlegg** | `http://localhost:8770/` | Same skjermbilete som i maskinene (SNOWMAN Snowdeep i Office-modus, utan GNSS). Her gjer du nesten alt. |
| **Kontorsida** | `http://localhost:8790/` | Reserve: oversikt, anleggspakke, forslag, forbetringar, brukarar og system. |

Maskinene fungerer fullt ut utan Office. Det dei har henta, er lagra i maskina.

# 2 Installasjon (Windows)

1. Installer **Python 3.10 eller nyare** frå python.org om han manglar: «Install for all users» og «Add python.exe to
   PATH».
2. Pakk ut **SNOWMAN-Office.zip** (mappa OFFICE på Google Disk) **utanfor OneDrive**, t.d. til `C:\`. Du får
   `C:\SNOWMAN-Office\kontor\v1.0` (Office) og `C:\SNOWMAN-Office\pc\v1.6` (kartet). Begge må liggje der.
3. Opne `kontor\v1.0` og dobbeltklikk **INSTALLER-WINDOWS.bat** (godta administratorløyve). Han
   - lagar Python-miljøet,
   - lagar oppgåva «SNOWMAN Office», som startar Office ved kvar oppstart av Windows,
   - opnar port **8790** berre frå privat nett, og port **8791** (berre maskin-API-et) for sanntid ute,
   - lagar snarvegen **SNOWMAN Office** på skrivebordet.
4. Opne `http://localhost:8790/` og lag **administrator** og ein **brukar for maskinene** (rolla «maskin»).

![Lag administrator](bilete/of02_lag_admin.jpg){width=80%}

**PC-en:**

- **Fast IP-adresse** på nettet på anlegget (reservasjon i ruteren). Maskinene treng adressa.
- Nettverket må vere **Privat** i Windows.
- **Opne aldri port 8790 i ruteren.** For sanntid over mobilnett: send **berre port 8791** vidare og gi anlegget eit fast
  namn (t.d. DuckDNS).
- PC-en treng ikkje stå på heile tida. Maskinene brukar siste pakke, og forslag ventar i maskina.

Berre prøve: `START-SNOWMAN-OFFICE.bat`. Avinstallere: `INSTALLER-WINDOWS.bat fjern` (data blir ikkje sletta).

# 3 Kart og anlegg

Snarvegen **SNOWMAN Office** opnar kartet. Det er same skjermbilete, 3D, terreng, trasear og hindringar som i maskina
(sjå manualen for SNOWMAN Snowdeep). Maskinene som sender, står på kartet med namn, snødjupne og fix.

![Kart og anlegg med ei maskin i sanntid](bilete/of09_kart_og_anlegg.jpg){width=100%}

I Office-modus står det **OFFICE-MODUS – ingen GNSS** i innstillingane, og fana **Office** ligg først.

## 3.1 Lage anlegget

Bruk dei vanlege fanene i Innstillingar:

- **Terreng** – last inn terrengmodellane (GeoTIFF, Topocad DTM, LAS/LAZ, XYZ/PXY).
- **Trasear** – teikn trasear, forbodne område og hindringar.
- **Kontrollmåling** – kontrollpunkt med kjend koordinat.

## 3.2 Publiser til maskinene

**Innst. › Office › Publiser**:

![Publiser til maskinene](bilete/of10_office_publiser.jpg){width=65%}

1. Skriv ein **merknad** (kva er endra).
2. Hak av **Ta med terrengmodellane** om terrenget er nytt eller endra. Alle aktive lag blir med.
3. Trykk **⇪ PUBLISER TIL MASKINENE**.

Maskinene hentar pakka på wifi på anlegget og viser **📦 Ny anleggspakke – TA I BRUK / SEINARE**. Ingenting blir endra
før føraren trykkjer TA I BRUK, og berre når prepareringa er stoppa. Det som er tomt i pakka, blir ikkje sendt – då
held maskinene på sitt eige. Be førarane gjere ei kontrollmåling etter nytt terreng.

## 3.3 Dei andre fanene under Office

| Fane | |
|---|---|
| Oversikt | Maskinene, SNOWMAN Base og hendingar. |
| Forslag | Hindringar og merknader frå førarane. Godkjenn, avvis eller merk som gjort. |
| Pakkar | Alle publiserte versjonar. Gjer ein eldre aktiv for å gå tilbake. **SLETT**: du blir spurd om pakka også skal slettast i maskinene. |
| Brukarar | Maskin- og kontorbrukarar. |
| Forbetringar | Forslag frå reglane og frå Base. Kan lastast ned som liste til Alpindata. |
| System | Oppdatering, adressa til SNOWMAN Base og hendingar. |

# 4 Kontorsida (reserve)

Alt på kontorsida finst òg i Kart og anlegg › Office.

![Kontorsida – oversikt](bilete/of03_kontorside.jpg){width=100%}

## 4.1 Brukarar

| Rolle | Kven | |
|---|---|---|
| **maskin** | Tråkkemaskinene | Brukarnamn og passord i SNOWMAN Snowdeep under Innst. › Trasear › Kopling til SNOWMAN Office |
| **kontor** | Administrator | Kontorsida |

Passord: minst 8 teikn, blir aldri viste – berre endra. NTRIP-brukarane (korreksjonane) ligg i SNOWMAN Base, ikkje
her.

![Brukarar](bilete/of04_brukarar.jpg){width=100%}

## 4.2 Anleggspakke

Vanlegvis publiserer du frå Kart og anlegg. Her kan du òg laste opp ei ferdig pakke (zip). Office kontrollerer pakka
før ho blir teken imot.

![Anleggspakke](bilete/of05_anleggspakke.jpg){width=100%}

## 4.3 Forslag og forbetringar

![Forslag](bilete/of06_forslag.jpg){width=100%}

![Forbetringar](bilete/of07_forbetringar.jpg){width=100%}

## 4.4 System – SNOWMAN Base og oppdatering

Skriv adressa til statussida i SNOWMAN Base, t.d. `http://snowman-base.local:8780` eller IP-adressa til Pi-en, og
trykk **Lagre og hent status**. Office les statusen kvart minutt og endrar aldri noko i Base.

![System](bilete/of08_system.jpg){width=100%}

# 5 Kople maskinene til Office

I kvar maskin: **Innst. › Trasear › Kopling til SNOWMAN Office**:

| Felt | Verdi |
|---|---|
| Adresse til PC-en med Office | den faste IP-adressa til kontor-PC-en |
| Port | `8790` |
| Adresse ute / Port ute | valfritt: det faste namnet til anlegget og `8791` |
| Brukarnamn / passord | brukar med rolla **maskin** |
| Sanntid til kontoret | PÅ |

Slå på koplinga, **LAGRE KOPLINGA** og **⇩ HENT FRÅ OFFICE**. Sjå også manualen for SNOWMAN Snowdeep, kap. 11.

# 6 Oppdatering

Office ser sjølv etter ny versjon ved oppstart og kvar 3. time – både av Office og av kartet. Er det noko nytt, kjem
eit **gult varsel** øvst med **Oppdater no**:

- **Berre kartet er nytt** (vanlegast): berre kartet startar på nytt. Maskinene merkar ingenting.
- **Office er nytt:** heile Office startar på nytt (nokre sekund).

Kartet følgjer den versjonen av SNOWMAN Snowdeep som Alpindata har godkjent for maskinene (greina «stabil»), så kartet
og maskinene er like. Office sjølv følgjer siste versjon. Kartet blir aldri sett tilbake til ein eldre versjon.

## 6.1 Varsel til maskinene

Office sender den godkjende versjonen av SNOWMAN Snowdeep vidare til maskinene kvar gong dei melder seg. Maskinene viser
då sjølv eit varsel om ny versjon (sjå manualen for SNOWMAN Snowdeep, 14.2). Føraren vel når det skal hentast.

I **Oversikt › Maskiner** viser kolonnen **Snowdeep** versjonen i kvar maskin. Står det **eldre** ved sida av, har
maskina ikkje henta den godkjende versjonen enno.

Data blir aldri rørte, og korreksjonane i Base blir ikkje påverka.

# 7 Gløymt passord og kommandoar

I `kontor\v1.0` på kontor-PC-en (også medan Office køyrer):

```
START-SNOWMAN-OFFICE.bat brukar liste
START-SNOWMAN-OFFICE.bat brukar legg-til NAMN --rolle maskin
START-SNOWMAN-OFFICE.bat brukar passord NAMN
START-SNOWMAN-OFFICE.bat snarveg
```

# 8 Data og kopi

Alt ligg i `kontor\v1.0\data\` (innstillingar, brukarar, maskiner, forslag, anleggspakkar og loggar). Ta med mappa i
vanleg kopi av PC-en.

# 9 Feilsøking

| Problem | Gjer dette |
|---|---|
| Maskina får ikkje kontakt | Same nett? Fast IP på kontor-PC-en? Nettverket «Privat» i Windows? Rett brukar (rolla maskin)? |
| Maskina står ikkje på kartet | Sanntid må vere PÅ i maskina. Ute i bakken krev det port 8791 vidaresend og «Adresse ute». |
| Ny pakke kjem ikkje i maskina | Maskina må vere på wifi på anlegget. Føraren må trykkje TA I BRUK med prep stoppa. |
| Base-status manglar | Sjekk adressa under System › SNOWMAN Base. |
