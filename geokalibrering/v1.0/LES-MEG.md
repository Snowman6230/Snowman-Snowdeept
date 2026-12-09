# SNOWMAN Base – GEO-kalibrering (versjon 1.0)

Finn den nøyaktige posisjonen (innmåling) til antenna på SNOWMAN Base, med ein statisk baseline mot ein kjend base
(TH, CPOS). Same metode som innmålinga av testpunktet 29.11.2026 (UM980 mot TH, om lag 1 cm).
Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata).

**Kvifor:** RTK måler alt relativt til basen. Står basen 1 m feil, blir alle snødjupnene feil med det same.
Sjølvinnmålinga i UM980 (`MODE BASE … TIME 600`) gir berre 1–2 m. Denne innmålinga gir om lag 1 cm.

Programmet **les berre filer**. Det sender ingenting til mottakarar eller til SNOWMAN Base. Du legg sjølv inn svaret i
UM980 (UPrecise) og i Base. Base sjølv har berre med satellittar og NTRIP å gjere (avgjerd 2026-11-22) – difor er dette
eit eige verktøy.

## Gangen

1. **Logg rådata.** I SNOWMAN Base: Mountpoints › Endre › legg til referansen (t.d. TH eller CPOS) **som kjelde 2**
   etter eigen mottakar, og lagre. Eigen base står framleis øvst og er i bruk. La begge sende samtidig:
   minst **2 timar** (under 5 km til referansen), **3 timar** (5–15 km) eller **4 timar** (lenger).
   Antenna må stå heilt i ro, med fri sikt.
2. **Last ned ZIP:** oppsettsida › System › **Rådata** › mountpoint, tidsrom og **begge kjeldene** › **Last ned ZIP**.
3. **Rekn ut:** start `START-GEO-KALIBRERING.bat`. Sida opnar seg (http://127.0.0.1:8785). Dra ZIP-fila inn, sjekk
   kva som er eigen base og referanse, og trykk **Rekn ut posisjonen**.
4. **Vurdering:** GODKJEND / BRUK MED VARSEMD / IKKJE BRUK, med kontrollane under.
5. **Legg inn svaret:**
   - UM980 i UPrecise (USB-kabelen frå Pi-en til PC-en ei kort stund – Base byter til reserven så lenge):
     `CONFIG UNDULATION 0.0`, `MODE BASE <ID> <breidd> <lengd> <høgd>`, `SAVECONFIG`.
   - SNOWMAN Base › Mountpoints › Endre › **Innmålt basepunkt** (same tal). Base åtvarar då om basen sender ein posisjon
     meir enn 5 cm frå dette.
6. Ta bort referansen som kjelde 2 igjen om han ikkje skal vere reserve.

## Utrekninga

| Steg | Korleis |
|---|---|
| RTCM → RINEX | RTKLIB `convrnx` (same som `convbin -r rtcm3`), éi fil per kjelde |
| Referansekoordinat | frå 1005/1006 i straumen til referansen (RINEX-hovudet), eller skriven inn for hand |
| Baseline | RTKLIB `postpos` (same som `rnx2rtkp`): statisk, L1+L2, GPS, elevasjonsmaske 15°, fix-and-hold, framover + bakover |
| Svar | snittet av alle FIX-epokane (ARP, ellipsoidisk høgd), NN2000 med Kartverket HREF2018B, UTM 32 |
| Kontroll 1 | kvar time rekna for seg – største avvik under 1,5 cm i plan og 3 cm i høgd |
| Kontroll 2 | GPS + GLONASS – same punkt innanfor 1 cm i plan og 2 cm i høgd |
| Krav | FIX i minst 95 % av epokane, og nok timar for lengda på baselinja |

Koordinaten blir i **same referanse som referansebasen**. Med TH som referanse blir basen konsistent med TH (og
terrengmodellen, sjå felttesten 29.10). For absolutt EUREF89 er CPOS best. Koordinaten gjeld berre der antenna står.

Resultata blir lagra i `resultat/<tid>_<mountpoint>/`: `rapport.html`, `rapport.txt`, `resultat.json`, RINEX-filene og
RTKLIB-løysingane (`*.pos`).

## Krav og installasjon

- Windows 10/11 med Python 3.10–3.13 (same som SNOWMAN Snowdeep). Pakk ut `SNOWMAN-Base-GEO.zip` utanfor OneDrive, t.d.
  til `C:\SNOWMAN-Base-GEO` (helst utan æøå i mappenamnet). Første start installerer RTKLIB (`pyrtklib5`) – krev nett éin gong.
- Linux/Mac: `./start-geo-kalibrering.sh`.
- Utan nettside: `python geo_kalibrering.py rekn <rådata.zip> [--eigen KJELDE] [--ref KJELDE] [--refpos LAT LON H]`.

## Testar

```
cd geokalibrering/v1.0 && python -m unittest discover -s test -v
```

Testdata: RTKLIB sine testdata (stasjon 0759 mot 3040, 3,3 km) koda som RTCM 3 slik Base lagrar dei. Svaret skal vere
det same som `rnx2rtkp` gir på dei originale RINEX-filene.

## Lisensar

RTKLIB (T. Takasu, BSD-2, her RTKLIB-EX/demo5 frå rtklibexplorer) via pyrtklib5 (IPNL-POLYU, MIT) – installert med pip,
ikkje lagt ved. Geoidemodellen HREF2018B: © Kartverket, CC BY 4.0 (sjå `geoide/LES-MEG.txt`).
