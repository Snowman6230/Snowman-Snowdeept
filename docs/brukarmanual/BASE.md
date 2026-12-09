![](bilete/cover_base.png){width=100%}

**Gjeld:** SNOWMAN Base 1.5.3 (mappa `v1.0`) · **Oppdatert:** 09.12.2026 · **Utgjevar:** Alpindata

Manualen blir oppdatert kvar gong SNOWMAN Base blir endra. Bileta er tekne med ein simulert basemottakar.

# 1 Kva er SNOWMAN Base?

SNOWMAN Base er eigen RTK-base og NTRIP-caster på anlegget. Han tek imot korreksjonane frå basemottakaren (UM980) og
sender dei vidare til tråkkemaskinene – på same måte som Norman sin base (TH) eller Kartverket sin CPOS.

**Base gjer berre satellittar og NTRIP** (avgjerd 22.11.2026). Kontorsida, anleggspakkar, forslag og maskinoversikt
ligg i SNOWMAN Office. Ei feil eller oppdatering i Office kan difor aldri stoppe korreksjonane til maskinene.

![Base i samanhengen](bilete/dg01.png){width=100%}

| Funksjon | |
|---|---|
| NTRIP-caster (port 2101) | NTRIP 1 og 2, same som TH og CPOS. |
| Kjelder med reserve | Eigen mottakar først, reserve (t.d. TH eller CPOS) om han stoppar. Tilbake når eigen base har sendt stabilt i 60 s. |
| Brukarar | Brukarnamn og passord. Rolla **ntrip** for maskinene, **kontor** for administrator. |
| Basekontroll | Posisjonen basen sender blir samanlikna med innmålt punkt. Avvik over 5 cm gir åtvaring. |
| Rådatalogg | Alt kjeldene sender, éi fil per time, i 30 dagar – til innmåling og feilsøking. |
| Åtvaringar | Manglande baner, MSM3, reserve i bruk, mange byte, CRC-feil, lite diskplass m.m. |

# 2 Installasjon

Tilrådd: Base åleine på ein **Raspberry Pi 4 eller 5 ved antenna**, med minnekort for kontinuerleg skriving eller SSD,
og UPS. Ikkje på ein PC som blir brukt til anna. Base kan også køyre på Windows eller NAS (Docker).

## 2.1 Raspberry Pi / Linux

```
git clone https://github.com/Snowman6230/Snowman-Snowdeept.git
cd Snowman-Snowdeept/base/v1.0
bash installasjon/installer-linux.sh
```

Installasjonen lagar systemtenesta og kommandoen `snowman-base`. Opne så `http://<ip-til-pi>:8780/oppsett/` frå ein
PC på same nett.

## 2.2 Windows

1. Pakk ut **SNOWMAN-Base.zip** (mappa BASE på Google Disk) **utanfor OneDrive**, t.d. til `C:\`.
2. Dobbeltklikk `v1.0\INSTALLER-WINDOWS.bat` og godta administratorløyve. Installasjonen
   - lagar Python-miljøet,
   - lagar oppgåva «SNOWMAN Base», som startar Base ved kvar oppstart av Windows (også etter straumbrot),
   - opnar brannmuren for port 2101 (og 8780 berre frå privat nett),
   - slår av dvale og USB-straumsparing.
3. Opne `http://localhost:8780/oppsett/`.

Berre prøve: `START-SNOWMAN-BASE.bat` (ikkje samstundes med tenesta). Fjerne: `INSTALLER-WINDOWS.bat fjern`.

## 2.3 Basemottakaren

UM980 må vere programmert i basemodus med innmålt koordinat – sjå manualen **GPS-kort**. Kople han til Pi-en/PC-en
med USB. Base sender aldri kommandoar til mottakaren.

# 3 Første oppstart

Første gong ber oppsettsida deg lage **administrator** og gjerne brukaren til maskinene. Det går berre frå det lokale
nettet. Skriv ned passorda – dei blir aldri viste att.

![Lag administrator](bilete/ba02_lag_admin.jpg){width=90%}

| Rolle | Kven | Brukt til |
|---|---|---|
| **ntrip** | Tråkkemaskinene | Brukarnamn og passord i SNOWMAN Snowdeep under NTRIP |
| **kontor** | Administrator | Oppsettsida (namnet er historisk – har ingenting med SNOWMAN Office å gjere) |

Passord: minst 5 teikn. Bruk lengre for administrator, og ein eigen NTRIP-brukar for maskinene (NTRIP sender passordet
ukryptert, som alle castarar).

# 4 Statussida

`http://<adresse>:8780/` viser kvart mountpoint: kjeldene, satellittsystem, baseposisjon, datamengd og maskiner som
hentar korreksjonar no, åtvaringar og hendingar.

![Statussida](bilete/ba01_status.jpg){width=100%}

Grønt «OK: korreksjonar med baseposisjon og satellittbaner» er målet. Åtvaringane har eit forslag til kva du skal gjere.

# 5 Oppsettsida

## 5.1 Oversikt

Kart med basar (raud) og maskiner som hentar korreksjonar no (grøn).

![Oversikt](bilete/ba03_oversikt.jpg){width=100%}

## 5.2 Mountpoints

Eit mountpoint er éin korreksjonsstraum ut til maskinene (t.d. `FJELL`). Kvart mountpoint har éi eller fleire kjelder i
prioritert rekkjefølgje: den første som sender, blir brukt; dei neste er reserve.

![Mountpoints](bilete/ba04_mountpoints.jpg){width=100%}

**+ Nytt mountpoint:**

![Nytt mountpoint](bilete/ba05_nytt_mountpoint.jpg){width=100%}

1. **Namn** – det maskinene skriv i «Mountpoint», t.d. `FJELL`.
2. **Kjelder** (øvst = første val):
   - **Mottakar på USB / COM-port** – UM980 på Pi-en, t.d. `COM5` eller `/dev/ttyACM0`, 115200 baud. **Finn portar**
     viser portane.
   - **Relé frå annan caster (NTRIP)** – reserve, t.d. `gpsbase.dyndns.org`, 2101, mountpoint `TH`, med brukarnamn og
     passord frå Norman. **Hent mountpoints frå casteren** viser lista.
   - **Opplasting til Base** – ein Raspberry Pi ved antenna sender inn (str2str). Passordet blir vist éin gong.
   - **Mottakar sender inn på ein TCP-port** eller **Mottakar på nettet**.
3. **Innmålt basepunkt** (valfritt, tilrådd): breidd, lengd (EUREF89) og ellipsoidisk høgd for antenna (ARP). Er TH
   reserve, bør punktet vere målt inn mot TH, så snødjupna ikkje hoppar når Base byter.
4. **Byte til reserve etter** (sekund utan data) og **Tilbake til første kjelde** (standard 60 s).
5. **Lagre og ta i bruk.** Endringa gjeld med éin gong; maskinene koplar seg til på nytt av seg sjølv.

## 5.3 Tilgang – slik når maskinene Base

Fana viser kva maskinene skal skrive i SNOWMAN Snowdeep, både ute i bakken (mobilnett) og på anlegget.

![Tilgang](bilete/ba06_tilgang.jpg){width=100%}

For mobilnett treng anlegget:

1. **Fast lokal IP-adresse** til maskina med Base (reservasjon i ruteren).
2. **Port-vidaresending** i ruteren: **TCP 2101** → maskina med Base. **Aldri 8780.**
3. **Fast namn** (dynamisk DNS, t.d. DuckDNS): lim inn oppdaterings-adressa under **Dynamisk DNS**, så held Base namnet
   oppdatert.
4. **Test:** SNOWMAN-PC-en på mobilnett (deling frå telefonen) → **HENT MOUNTPOINTS** med det faste namnet.

Har sambandet delt offentleg adresse (CGNAT, vanleg på mobilt breiband), verkar ikkje port-vidaresending. Bruk då
Tailscale, eller send straumen vidare til ein caster på internett.

I SNOWMAN Snowdeep (NTRIP-sida):

| Felt | Ute i bakken | På anlegget |
|---|---|---|
| Caster | det faste namnet, t.d. `fjellsatra.duckdns.org` | IP-adressa til Base |
| Port | 2101 | 2101 |
| Mountpoint | t.d. `FJELL` | same |
| Brukarnamn / passord | brukar med rolla ntrip | same |

## 5.4 Brukarar

Lag, endre og slett brukarar, og byt passord. Kvar maskin kan ha sin eigen NTRIP-brukar. Ein brukar kan avgrensast til
visse mountpoints. Nytt passord gjeld med éin gong.

![Brukarar](bilete/ba07_brukarar.jpg){width=100%}

## 5.5 System

- **Oppdatering:** **Sjekk etter ny versjon** og **Oppdater og start på nytt**. Maskinene mistar korreksjonane nokre
  sekund – oppdater når ingen preparerer. Data blir aldri rørte.
- **Rådata:** vel mountpoint og tidsrom, **Last ned ZIP** – til innmåling av basepunktet (mot ein annan base eller PPP)
  og feilsøking.
- **Hendingar** og **Innstillingar** (utan passord).

![System](bilete/ba08_system.jpg){width=100%}

# 6 Gløymt passord og kommandoar

På maskina Base køyrer på (fungerer også medan Base køyrer):

| Windows | Linux / Pi |
|---|---|
| `START-SNOWMAN-BASE.bat brukar passord NAMN` | `snowman-base brukar passord NAMN` |
| `START-SNOWMAN-BASE.bat brukar liste` | `snowman-base brukar liste` |
| `START-SNOWMAN-BASE.bat brukar legg-til NAMN --rolle ntrip` | `snowman-base brukar legg-til NAMN --rolle ntrip` |
| `START-SNOWMAN-BASE.bat oppdater` | `snowman-base oppdater` |

# 7 Tryggleik og drift

- Opne berre port **2101** mot internett, aldri 8780.
- Etter 10 feil passord frå same IP-adresse blir adressa sperra i 10 minutt.
- Ta kopi av mappa `data/` (innstillingar og brukarar). Rådataloggen kan utelatast.
- SNOWMAN Office kan vise statusen frå Base (berre lesing): skriv adressa til statussida under Office › System.

# 8 Feilsøking

| Det står | Gjer dette |
|---|---|
| «basen er ikkje kontrollert mot innmålt punkt» | Legg inn innmålt basepunkt under Mountpoints › Endre. |
| «ingen reserve» | Legg til ei relékjelde (TH eller CPOS) etter eigen base. |
| Kjelda står som «fråkopla» | Kabel, COM-port eller straum til UM980. Er porten open i UPrecise? |
| Maskinene får ikkje kontakt ute | Sjekk Tilgang: port-vidaresending 2101, fast namn og CGNAT. |
| MSM3 / manglande baner | Programmer UM980 med MSM4/MSM7 og 1019/1020/1042/1046 (manualen GPS-kort). |
