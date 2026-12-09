![](bilete/cover_gpskort.png){width=100%}

**Gjeld:** UM981-02 (tråkkemaskina) og UM980 (SNOWMAN Base), programmert med UPrecise ·
SNOWMAN Snowdeep v1.6.213 · **Oppdatert:** 09.12.2026 · **Utgjevar:** Alpindata

Manualen blir oppdatert kvar gong innstillingane i UPrecise blir endra. Kommandoane her er dei som gjeld no.

# 1 Utstyr

| Del | Brukt til |
|---|---|
| **UM981-02** (gnss.store ELT0263-981.02) | Tråkkemaskina: RTK og IMU (helling). Merk kortet «MASKIN – UM981». |
| **UM980** (gnss.store ELT0223) | SNOWMAN Base: basemottakar. Merk kortet «BASE – UM980». |
| A-SKY L1/L2/L5-antenne (TNC), magnetfot | Éi per kort |
| Kabel TNC–SMA | Éin per kort |
| DC/DC 12/24 V → 5 V | Berre i tråkkemaskina, om USB ikkje gir nok straum |
| **UPrecise** | Unicore sitt program for å programmere korta (Windows). Last ned frå unicore.com › Products › UPrecise. Legg installasjonsfila i mappa «GPS-kort innstillingar» på Google Disk. |

# 2 Reglar

- **Antennekabel på FØR USB.** Ikkje kortslutt antennekontakten.
- Ikkje legg kortet på metall. Skru SMA-kontakten med fingrane.
- Ikkje USB og DC/DC-omformar samstundes.
- **UPrecise og SNOWMAN kan ikkje ha COM-porten open samstundes.** Lukk SNOWMAN før du opnar UPrecise, og lukk
  UPrecise før du startar SNOWMAN att.
- Antenna treng jordplan (metallflate under) og fri himmel heile vegen rundt.
- SNOWMAN sender aldri kommandoar til korta. Alt oppsett blir gjort i UPrecise og lagra i kortet med `SAVECONFIG`.

![Kopling i tråkkemaskina](bilete/dg02.png){width=100%}

# 3 Programmere eit kort med UPrecise

![Rekkjefølgja](bilete/dg04.png){width=100%}

1. Lukk SNOWMAN (Innst. › AVSLUTT SNOWMAN) – eller SNOWMAN Base om det er basekortet.
2. Opne UPrecise. Vel COM-porten til kortet og baud **AUTO** (finn 115200). Kople til.
3. Skriv **éin kommando** i det grå kommandofeltet nedst i **Data Stream**-vindauget og trykk **Enter**.
   Ikkje bruk «Send to all».
4. Vent på svaret `$command,…,response: OK*xx` før neste kommando.
5. Til slutt: `SAVECONFIG` – då blir oppsettet lagra i kortet og overlever straumbrot.
6. Lukk UPrecise og start SNOWMAN att.

# 4 UM981 i tråkkemaskina (rover)

**Montering:** kortet stivt fast og flatt, **Y-pila framover** (køyreretninga) og **X mot høgre**.

![Retning på kortet](bilete/dg03.png){width=60%}

## 4.1 Nytt kort – alle kommandoane

```
UNLOG
MODE ROVER
RTCM1074 1
RTCM1084 1
RTCM1094 1
RTCM1124 1
RTCM1019 10
RTCM1020 10
RTCM1042 10
RTCM1046 10
GPGGA 0.1
INSPVAXA 0.2
SAVECONFIG
```

| Kommando | Kva |
|---|---|
| `UNLOG` | Stoppar alle meldingar (startar reint). |
| `MODE ROVER` | Kortet er rover (i maskina). |
| `RTCM1074/1084/1094/1124 1` | Rådata (GPS, GLONASS, Galileo, BeiDou) kvart sekund – til kontrollen med RTKLIB i SNOWMAN. |
| `RTCM1019/1020/1042/1046 10` | Satellittbaner kvart 10. sekund. |
| `GPGGA 0.1` | Posisjon **10 gonger i sekundet** – jamn køyring på kartet. |
| `INSPVAXA 0.2` | Helling frå IMU-en 5 gonger i sekundet. |
| `SAVECONFIG` | Lagrar i kortet. |

## 4.2 Kort som alt er sett opp

Frå 1 Hz til 10 Hz (gjort 05.12.2026):

```
GPGGA 0.1
INSPVAXA 0.2
SAVECONFIG
```

Tilbake til 1 Hz: `GPGGA 1`, `INSPVAXA 1`, `SAVECONFIG`.

## 4.3 Innstillingar i SNOWMAN Snowdeep etterpå

| Kvar | Verdi |
|---|---|
| Innst. › Kart og GNSS › GNSS / CPOS / NTRIP-OPPSETT › COM-port | porten til kortet, t.d. `COM3` |
| Baud | `115200` |
| Kvar blir RTK rekna? | **I UM981 (Unicore)** |
| Innst. › Kart og GNSS › Framskriving av maskina | 0,65 s (standard) |
| Innst. › Antenne og helling › Hellingskorreksjon | **IMU på (tilrådd)** |

**Kontroll:**

- **FEILSØK RTK** på NTRIP-sida skal vise «RTK blir rekna i: UM981».
- Farta og kartet skal oppdatere seg jamt.
- Køyr rett opp ein bakke: FRAM skal vise +. Høgre side ned: SIDE skal vise +.
- `SJEKK-IMU.bat` i SNOWMAN-mappa (SNOWMAN lukka) viser kor mange meldingar som kjem kvart sekund (RTCM, GGA, INSPVAXA)
  og hellinga. Står IMU-en på «rettar seg inn», køyr litt.

Datamengd på 115 200 baud: om lag 4–5 kB/s av 11,5 kB/s – god margin.

# 5 UM980 i SNOWMAN Base (base)

Basen må stå med **fast, innmålt koordinat** for antenna (ARP): breidd, lengd (EUREF89) og **ellipsoidisk høgd**.

```
UNLOG
CONFIG UNDULATION 0.0
MODE BASE <breidd> <lengd> <ellipsoidehøgd>
RTCM1006 10
RTCM1033 10
RTCM1074 1
RTCM1084 1
RTCM1094 1
RTCM1124 1
RTCM1019 10
RTCM1020 10
RTCM1042 10
RTCM1046 10
SAVECONFIG
```

| Kommando | Kva |
|---|---|
| `CONFIG UNDULATION 0.0` | **Må kome før MODE BASE.** Elles les kortet høgda som høgd over havet i staden for ellipsoidisk. |
| `MODE BASE …` | Basemodus med innmålt koordinat. |
| `RTCM1006 10`, `RTCM1033 10` | Baseposisjon og antenneinformasjon kvart 10. sekund. |
| `RTCM1074…1124 1` | Observasjonar (MSM4) kvart sekund. **Ikkje MSM3** – RTKLIB i SNOWMAN les ikkje MSM3. |
| `RTCM1019…1046 10` | Satellittbaner. |

**Mellombels utan innmålt punkt:** `MODE BASE TIME 600` i staden for linje 2–3 (kortet finn sjølv posisjonen på 10 minutt,
berre 1–2 m absolutt). Mål inn punktet seinare – rådata frå SNOWMAN Base (System › Rådata) kan brukast.

**Kontroll:** GGA-kvalitet 7 = basemodus. I SNOWMAN Base: Mountpoints › Nytt (t.d. FJELL), kjelde «Mottakar på USB /
COM-port», 115200. Legg inn same koordinat som «Innmålt basepunkt», så kontrollerer Base posisjonen basen sender.

# 6 Feilsøking

| Problem | Gjer dette |
|---|---|
| UPrecise får ikkje kontakt | SNOWMAN eller SNOWMAN Base har porten. Lukk dei. Sjekk COM-porten i Einingshandsaming. |
| Ingen `response: OK` | Skriv kommandoen på nytt, éin om gongen. Sjekk stavinga. |
| Oppsettet er borte etter straumbrot | `SAVECONFIG` vart ikkje køyrt. |
| Berre FLOAT i maskina | Korreksjonane: sjekk NTRIP i SNOWMAN. Antenna: fri sikt og metall under. |
| Kartet hakkar | Kortet sender 1 Hz: køyr `GPGGA 0.1` og `SAVECONFIG`, og vel «I UM981» i SNOWMAN. |
| Hellinga har feil forteikn | Kortet er snudd: Y framover, X mot høgre. Eller bruk «Snu …-helling» i SNOWMAN. |

Den eldre, lengre rettleiinga (19.11.2026, før 10 Hz) ligg i same mappe:
«GNSS-OPPSETT-UM981-UM980 (full rettleiing 19.11).docx».
