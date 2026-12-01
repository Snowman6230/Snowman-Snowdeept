# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""RTK-feilsøkar: går gjennom heile kjeda frå PC til RTK FIX, steg for steg, og seier kvar det stoppar og kva føraren
skal gjere. Vist på sida /feilsok (Innst. › GNSS › FEILSØK RTK og GNSS-panelet).

Kjeda:  mottakarport (berre lesing) → data frå mottakaren → satellittar → mottakarmodus
        → internett → caster → innlogging/mountpoint → korreksjonar → basen → avstand
        → RTK i SNOWMAN: motor → rådata frå mottakaren → basedata → satellittbaner
          (eller: mottakaren hentar korreksjonane sjølv)  → RTK FIX → snødjupne
SNOWMAN sender aldri noko til mottakaren (eigaren 2026-10-11).

Kvart steg: {"id","title","status": ok|warn|fail|wait|skip, "detail" (tal), "action" (kva gjere)}.
Leverandøruavhengig: tips for bestemte mottakarar (t.d. GeoMax Zenith) står som døme, ikkje som krav.
Ingen hemmelegheiter i rapporten: passord og brukarnamn blir aldri tekne med.
"""
import re
import socket
import time

OK, WARN, FAIL, WAIT, SKIP = "ok", "warn", "fail", "wait", "skip"
QUAL = {"NO DATA": 0, "NO FIX": 0, "GPS": 1, "DGPS": 2, "PPS": 3, "RTK FIX": 4, "RTK FLOAT": 5, "DR": 6,
        "MANUELL": 7, "SIMULERT": 8, "SBAS": 9}
OBS_TYPES = {1001, 1002, 1003, 1004, 1009, 1010, 1011, 1012} | set(range(1071, 1138))   # observasjonar (eldre + MSM)

_NET = {"t": 0, "key": None, "res": None}


def net_check(host, port, timeout=3.0):
    """DNS og TCP-samband til casteren. Mellomlagra i 15 s, så sida kan oppdaterast ofte utan å lage trafikk."""
    key = (host, port)
    if _NET["key"] == key and time.time() - _NET["t"] < 15:
        return _NET["res"]
    res = {"dns": None, "tcp": None, "ip": None, "ms": None, "err": ""}
    if host:
        try:
            res["ip"] = socket.getaddrinfo(host, int(port or 2101), proto=socket.IPPROTO_TCP)[0][4][0]
            res["dns"] = True
        except Exception as e:
            res["dns"], res["err"] = False, str(e)[:160]
        if res["dns"]:
            t0 = time.time()
            try:
                with socket.create_connection((host, int(port or 2101)), timeout=timeout):
                    res["tcp"], res["ms"] = True, int((time.time() - t0) * 1000)
            except Exception as e:
                res["tcp"], res["err"] = False, str(e)[:160]
    _NET.update(t=time.time(), key=key, res=res)
    return res


def _dur(s):
    """Tid i lesbar form: 75 s, 12 min, 5 t, 3 døgn, 21 år."""
    for lim, div, unit in ((120, 1, "s"), (7200, 60, "min"), (172800, 3600, "t"), (63072000, 86400, "døgn")):
        if s < lim:
            return f"{s / div:.0f} {unit}"
    return f"{s / 31557600:.0f} år"


def _step(steps, sid, title, status, detail="", action=""):
    steps.append({"id": sid, "title": title, "status": status, "detail": detail, "action": action})
    return status


def _snowman_steps(S, st, r, now):
    """Steg når RTK blir rekna i SNOWMAN: motor, rådata frå mottakaren, basedata, satellittbaner."""
    m = st.get("motor") or {}
    ms = str(st.get("rtk_motor") or "")
    if not m.get("ready"):
        if ms.startswith("feil"):
            _step(S, "motor", "RTK-motoren i SNOWMAN", FAIL, ms,
                  "pyrtklib (RTKLIB) må installerast éin gong og krev nett. Kople PC-en til nett og start SNOWMAN på nytt, "
                  "eller køyr INSTALLER-WINDOWS.bat.")
        else:
            _step(S, "motor", "RTK-motoren i SNOWMAN", WAIT, ms or "startar …",
                  "Første gong blir RTKLIB installert automatisk (krev nett, eitt par minutt).")
        for sid, t in (("raw", "Rådata frå mottakaren"), ("baseobs", "Basedata til motoren"), ("eph", "Satellittbaner")):
            _step(S, sid, t, SKIP)
        return
    rs = m.get("rtk_sys") or {}
    fr = m.get("float_reset") or 0
    omst = (f" · {fr} omstart{'ar' if fr != 1 else ''} etter 60 s FLOAT" if fr else "")
    if rs.get("brukt"):
        ikkje = rs.get("ikkje_brukt") or []
        _step(S, "motor", "RTK-motoren i SNOWMAN", OK, f"RTKLIB klar · reknar med {rs['brukt']}"
              + (f" ({', '.join(ikkje)} ikkje med i RTK)" if ikkje else "") + omst,
              "SNOWMAN vel sjølv: Galileo når både basen og mottakaren sender Galileo, elles GLONASS. BeiDou blir ikkje "
              "brukt: RTK-motoren (RTKLIB 2.4.3) handterer ikkje BeiDou-3-signala frå nye mottakarar, og FIX blir då "
              "ustabil (opptak 29.11). Fleire satellittar i straumen gjer ingen skade." if ikkje else "")
    else:
        _step(S, "motor", "RTK-motoren i SNOWMAN", OK, "RTKLIB klar" + omst)
    ra = m.get("rover_age")
    types = ", ".join(sorted(m.get("rover_types") or {})) or "ingen"
    if not m.get("rover_obs"):
        _step(S, "raw", "Rådata frå mottakaren", FAIL, f"Ingen rådata endå (meldingar frå mottakaren: {types}).",
              "Mottakaren må sende RÅDATA på same port som SNOWMAN les: RTCM 3 – MSM (1074/1084/1094/1124 eller 1077 …), "
              "1004/1012 eller 1002/1010 (berre L1, t.d. Emlid RS+ i basemodus) – eller u-blox UBX RXM-RAWX (+ RXM-SFRBX for "
              "banene), som ZED-F9P. Bluetooth på mange mottakarar ber berre éin straum: slå då av posisjonsutgangen (NMEA), "
              "SNOWMAN reknar posisjonen sjølv. GGA åleine kan ikkje gi RTK. "
              "(ZED-F9P: slå på RXM-RAWX og RXM-SFRBX på USB i u-center og lagre i mottakaren – SNOWMAN sender ingen kommandoar. "
              "Zenith35 Pro: i «RTK Base»-modus sender han eigne rådata ut på External/kabel – prøv det.)")
    elif ra is not None and ra > 5:
        _step(S, "raw", "Rådata frå mottakaren", FAIL, f"Siste rådata for {ra:.0f} s sidan.", "Sambandet til mottakaren er brote eller rådata er slått av.")
    else:
        co = m.get("clock_off")
        _step(S, "raw", "Rådata frå mottakaren", WARN if co else OK,
              f"{m.get('rover_obs')} epokar · {m.get('rover_fmt') or 'RTCM 3'} · meldingar {types}"
              + (f" · PC-klokka gjekk {_dur(abs(co))} {'for fort' if co > 0 else 'for seint'} – retta etter mottakaren" if co else ""),
              "Klokka på PC-en er feil. SNOWMAN brukar GNSS-tida frå mottakaren, så RTK verkar, men still klokka (Windows: "
              "Innstillingar › Tid › Synkroniser no)." if co else "")
    ba = m.get("base_age")
    if not m.get("base_obs"):
        _step(S, "baseobs", "Basedata til motoren", FAIL if r.get("frames") else WAIT,
              "Ingen observasjonsepokar frå basen er avkoda endå.", "Sjå stega om NTRIP og korreksjonar over.")
    elif ba is not None and ba > 10:
        _step(S, "baseobs", "Basedata til motoren", FAIL, f"Siste baseepoke for {ba:.0f} s sidan.", "Mobilnettet heng – SNOWMAN koplar til på nytt.")
    elif m.get("tdiff") is not None and abs(m["tdiff"]) > 30:
        _step(S, "baseobs", "Basedata til motoren", FAIL, f"Basen og mottakaren har {m['tdiff']:.0f} s ulik tid – basedataa blir ikkje brukte.",
              "Over ein time: klokka på PC-en er feil og mottakaren sender RTCM (utan full GPS-veke). Still klokka, eller bruk "
              "UBX RAWX frå mottakaren. Under ein time: basedataa kjem for seint – sjå mobilnettet.")
    elif not m.get("base_pos"):
        _step(S, "baseobs", "Basedata til motoren", WAIT if (m.get("base_obs") or 0) < 30 else FAIL,
              f"{m.get('base_obs')} epokar, men baseposisjonen (RTCM 1005/1006) er ikkje komen endå.",
              "Basen sender posisjonen sin kvart 5.–30. sekund. Kjem han aldri: vel eit anna mountpoint.")
    else:
        _step(S, "baseobs", "Basedata til motoren", OK, f"{m.get('base_obs')} epokar · baseposisjon kjend")
    ne, nf = m.get("eph") or 0, m.get("eph_file") or 0
    if ne >= 4:
        _step(S, "eph", "Satellittbaner", OK, f"{ne} baner frå straumane" + (f" · {nf} frå fil" if nf else ""))
    elif nf:
        ge = m.get("glo_ext") or 0
        _step(S, "eph", "Satellittbaner", WARN, f"Berre frå fil ({nf} baner"
              + (f", {ge} GLONASS-baner rekna fram i tid" if ge else "") + f") · {st.get('rtk_nav') or ''}",
              "Døgnfila frå IGS kan vere gammal. Best: slå på baner (RTCM 1019/1020/1042/1046) i rådata frå mottakaren.")
    else:
        _step(S, "eph", "Satellittbaner", FAIL, "Ingen satellittbaner (verken mottakar, base eller fil).",
              "Slå på utsending av baner (RTCM 1019 GPS, 1020 GLONASS, 1046 Galileo, 1042 BeiDou) på mottakaren, eller bruk eit "
              "mountpoint som sender dei. SNOWMAN prøver òg å hente banefil frå IGS (krev nett).")
    # Felles satellittar i utrekninga (v1.6.101): per system – rover, base, felles og felles med gyldig bane
    sd = m.get("sats")
    if isinstance(sd, dict) and sd and "feil" not in sd:
        alle = [k for k in ("GPS", "GLONASS", "Galileo", "BeiDou") if k in sd and sd[k]["base"]]
        brukt = (m.get("rtk_sys") or {}).get("brukt")
        main = [k for k in alle if not brukt or k in brukt]        # v1.6.158: berre systema RTK-motoren reknar med
        txt = " · ".join(f"{k} {sd[k]['bane']}/{sd[k]['felles']} (rover {sd[k]['rover']}, base {sd[k]['base']})" for k in main)
        if len(main) < len(alle):
            txt += " · ikkje i RTK: " + ", ".join(k for k in alle if k not in main)
        brukbar = sum(sd[k]["bane"] for k in main)
        utan = [k for k in main if sd[k]["bane"] < sd[k]["felles"]]
        if utan:
            _step(S, "common", "Felles satellittar i utrekninga", WARN if brukbar >= 8 else FAIL,
                  f"{brukbar} brukbare · {txt} (brukbare/felles)",
                  f"{', '.join(utan)}: felles satellittar utan gyldig bane blir ikkje brukte. Banene kjem frå BRDC-fila, og "
                  "GLONASS-baner gjeld berre ±30 min (GPS ±2 t). SNOWMAN hentar fila oftare når dette skjer. Varig løysing: "
                  "baner i straumen (1019/1020 frå mottakaren eller basen).")
        elif brukbar < 8:
            _step(S, "common", "Felles satellittar i utrekninga", WARN, f"{brukbar} brukbare · {txt} (brukbare/felles)",
                  "Få felles satellittar mellom mottakaren og basen. Same satellittsystem må vere på i begge (TH: GPS + "
                  "GLONASS), og antenna må ha fri sikt.")
        else:
            _step(S, "common", "Felles satellittar i utrekninga", OK, f"{brukbar} brukbare · {txt} (brukbare/felles)")


def check(st, cfg, ports=None, net=None, now=None):
    """Vurder alle stega. st = STATE, cfg = CFG (utan å lese passordet), ports = [{"port","desc"}], net = net_check()."""
    now = now or time.time()
    S = []
    port = str(cfg.get("serial_port") or "")
    ports = ports or []
    fix = st.get("fix") or "NO DATA"
    gga_age = (now - st["gga_time"]) if st.get("gga_time") else None
    # v1.6.114: gammal status skal ikkje stå som gjeldande (felttest 29.10: «RTK FIX» og snødjupne 3 min etter siste
    # posisjon). Same grense som førarskjermen og HUD (5 s).
    stale = gga_age is not None and gga_age > 5 and not st.get("simulated")
    if stale:
        fix = f"NO DATA (siste: {fix} for {_dur(gga_age)} sidan)"
    q = QUAL.get(fix, -1)
    err = str(st.get("last_error") or "")
    sim = bool(st.get("simulated"))
    mode = st.get("rtk_mode") if st.get("rtk_mode") in ("mottakar_sjolv", "unicore") else "snowman"
    # «unicore» (v1.6.160): UM981 reknar RTK, SNOWMAN sender berre korreksjonane (heile RTCM-rammer) og kontrollerer med RTKLIB

    # ---------- 1. Mottakarporten ----------
    pdesc = next((p.get("desc", "") for p in ports if str(p.get("port", "")).upper() == port.upper()), None)
    if not port:
        _step(S, "port", "Mottakarport vald", FAIL, "Ingen COM-port er vald.",
              "Innst. › GNSS: vel porten til mottakaren (Bluetooth: den UTGÅANDE porten under Windows › Bluetooth › COM-portar).")
    elif port.startswith("socket://") or port.startswith("/dev/") or sim:
        _step(S, "port", "Mottakarport vald", OK, f"{port}" + (" (simulator)" if sim else ""))
    elif ports and pdesc is None:
        _step(S, "port", "Mottakarport vald", FAIL, f"{port} finst ikkje på PC-en. Portar no: " +
              (", ".join(p["port"] for p in ports) or "ingen"),
              "Par mottakaren på nytt i Windows › Bluetooth (eller sett i kabelen), og vel porten som finst.")
    else:
        _step(S, "port", "Mottakarport vald", OK, f"{port}" + (f" – {pdesc}" if pdesc else "") +
              (" (Bluetooth: skal vere den UTGÅANDE porten)" if "bluetooth" in (pdesc or "").lower() else ""))

    # ---------- 2. Porten open ----------
    bt = "bluetooth" in (pdesc or "").lower()
    if st.get("serial_connected"):
        ap = st.get("serial_autoport") or {}
        _step(S, "open", "Porten er open", OK, f"{st.get('port') or port} @ {st.get('baud') or cfg.get('baud')}" +
              (f" · opna på nytt {st['serial_reopens']} gong(er)" if st.get("serial_reopens") else "") +
              (f" · automatisk portval: bytte frå {ap.get('fra') or '–'} til {ap.get('til')} for {_dur(now - ap['tid'])} sidan"
               if ap.get("tid") else ""))
    else:
        why = err if err.startswith("Serial") else "Porten er ikkje open."
        # v1.6.180 (eigaren): råda var berre for Bluetooth – no òg for USB/kabel (t.d. UM981 på USB), etter porttypen
        _step(S, "open", "Porten er open", FAIL, why[:300],
              ("Bluetooth: sjå at mottakaren er på og at lampa blir blå (tilkopla). Kople frå alt anna som brukar "
               "mottakaren (Landnova, telefon, anna program) – han tek berre éi tilkopling. Hjelper ikkje det: slå "
               "Bluetooth av/på på PC-en, start mottakaren på nytt, eller par på nytt. SNOWMAN prøver sjølv kvart 2. s.")
              if bt else
              ("USB/kabel: sjå at mottakaren har straum og at USB-kabelen sit godt i begge endar (prøv ein annan "
               "USB-port). Lukk alt anna som brukar porten (UPrecise, SJEKK-IMU, eit anna SNOWMAN-vindauge) – porten "
               "kan berre opnast av eitt program om gongen. Har porten fått eit anna COM-nummer (sjå Enhetsbehandling "
               "› Porter), vel han under Innst. › GNSS. SNOWMAN prøver sjølv kvart 2. s."))

    # ---------- 3. Data frå mottakaren ----------
    if not st.get("serial_connected"):
        _step(S, "data", "Posisjon (GGA) frå mottakaren", SKIP, "Ventar på at porten blir open.")
    elif gga_age is None and mode == "snowman" and (st.get("motor") or {}).get("rover_obs"):
        # Mottakaren sender berre rådata (t.d. Emlid RS+ i basemodus over Bluetooth, éin straum): posisjonen kjem frå motoren.
        _step(S, "data", "Posisjon (GGA) frå mottakaren", WAIT,
              "Mottakaren sender berre rådata – posisjonen kjem frå RTK-motoren i SNOWMAN når han har løysing (sjå «RTK FIX»).")
    elif gga_age is None:
        _step(S, "data", "Posisjon (GGA) frå mottakaren", FAIL, "Porten er open, men det har ikkje kome posisjon (GGA).",
              "Slå på GGA-utgang i mottakaren (t.d. Zenith: Settings › Sensor Settings › NMEA Streaming › GGA 1–5 Hz). "
              "Sjekk baud (kabel: same som i mottakaren, t.d. 115200).")
    elif gga_age > 5:
        _step(S, "data", "Posisjon (GGA) frå mottakaren", FAIL, f"Siste posisjon for {gga_age:.0f} s sidan.",
              "Sambandet er truleg brote. SNOWMAN opnar porten på nytt etter 15 s utan data. Start mottakaren på nytt om det varer.")
    else:
        bad = st.get("nmea_bad") or 0
        ex = st.get("gga_lag_excess")              # v1.6.181: forseinking i SNOWMAN (auke over det vanlege)
        slow = ex is not None and ex > 2
        act = ""
        if slow:
            act = ("Posisjonen kjem seinare enn vanleg – SNOWMAN rekk ikkje å lese mottakaren. Lukk tunge vindauge og "
                   "program på PC-en, slå av profilet eller set ned 3D-detaljen, og sjå at PC-en ikkje står i straumsparing. "
                   "Mange byte som ventar på porten tyder på at data hopar seg opp.")
        elif bad > 20:
            act = "Mange sjekksumfeil: dårleg samband (Bluetooth: avstand/støy · kabel: laus kontakt eller for lang USB-kabel) eller feil baud."
        _step(S, "data", "Posisjon (GGA) frå mottakaren", WARN if (bad > 20 or slow) else OK,
              f"Ny posisjon for {gga_age:.1f} s sidan" +
              (f" · alder ved mottak {st['gga_lag']:.1f} s (+{ex:.1f} s over det vanlege)" if ex is not None and st.get("gga_lag") is not None else "") +
              (f" · {st['rx_backlog']} byte ventar på porten" if st.get("rx_backlog") else "") +
              (f" · {bad} NMEA-linjer med feil sjekksum" if bad else ""), act)

    have_pos = st.get("serial_connected") and gga_age is not None and gga_age <= 5

    # ---------- 4. Satellittar ----------
    sats, hdop = st.get("satellites") or 0, st.get("hdop")
    if not have_pos:
        _step(S, "sats", "Satellittar og sikt", SKIP, "Ventar på posisjon.")
    elif sats < 8 or (hdop is not None and hdop > 2.0):
        _step(S, "sats", "Satellittar og sikt", WARN if sats >= 5 else FAIL, f"{sats} satellittar · HDOP {hdop}",
              "For få satellittar for sikker RTK. Antenna må ha fri sikt mot himmelen (ikkje inne i bil/under tak, "
              "unngå bygningar og tre). Slå på fleire satellittsystem i mottakaren (GPS + GLONASS + Galileo + BeiDou).")
    else:
        _step(S, "sats", "Satellittar og sikt", OK, f"{sats} satellittar · HDOP {hdop}")

    # ---------- 5. Mottakarmodus ----------
    if not have_pos:
        _step(S, "mode", "Mottakaren er rover", SKIP, "Ventar på posisjon.")
    elif fix == "MANUELL" and mode == "snowman":
        _step(S, "mode", "Mottakaren er rover", OK, "Mottakaren står som base/fast posisjon – det går bra når RTK blir rekna i SNOWMAN "
              "(han treng berre sende rådata).")
    elif fix == "MANUELL":
        _step(S, "mode", "Mottakaren er rover", FAIL, "Mottakaren melder MANUELL (fast/innlagd posisjon) – han står som base eller Static.",
              "Set Working Mode = RTK Rover på mottakaren (t.d. Zenith: 192.168.10.1 › Settings), Save Settings og start han på nytt. "
              "Basen er den faste stasjonen hjå casteren – mottakaren på maskina skal aldri vere base.")
    elif q in (0, -1):
        _step(S, "mode", "Mottakaren er rover", WAIT, f"Status {fix} – mottakaren har ikkje posisjon endå.", "Vent til han har funne satellittar.")
    else:
        _step(S, "mode", "Mottakaren er rover", OK, f"Status {fix}")

    # ---------- 6. Internett og caster ----------
    caster, cport = str(cfg.get("caster") or ""), cfg.get("caster_port") or 2101
    direct = not caster and fix in ("RTK FIX", "RTK FLOAT", "SIMULERT")   # mottakaren hentar korreksjonane sjølv (GSM/radio)
    if mode == "mottakar_sjolv":
        _step(S, "net", "Internett og caster", SKIP, "Mottakaren hentar korreksjonane sjølv (SIM/radio) – SNOWMAN koplar ikkje til "
              "casteren og sender ingenting til mottakaren (berre lesing).")
        caster = ""   # stega for korreksjonar via SNOWMAN gjeld ikkje
    elif direct:
        _step(S, "net", "Internett og caster", SKIP, f"Ingen caster i SNOWMAN – mottakaren har {fix}, så korreksjonane kjem "
              "direkte til han (t.d. GSM/SIM eller radio). Stega for korreksjonar via SNOWMAN gjeld ikkje.")
    elif not caster:
        _step(S, "net", "Internett og caster", FAIL, "Ingen caster er lagt inn.",
              "Innst. › GNSS: legg inn caster, port, mountpoint, brukarnamn og passord (eller la mottakaren hente korreksjonane sjølv).")
    elif st.get("ntrip_connected"):
        _step(S, "net", "Internett og caster", OK, f"{caster}:{cport} – tilkopla" + (f" ({st.get('ntrip_proto')})" if st.get("ntrip_proto") else ""))
    elif net is None:
        _step(S, "net", "Internett og caster", WAIT, f"{caster}:{cport} – testar …")
    elif net.get("dns") is False:
        _step(S, "net", "Internett og caster", FAIL, f"Finn ikkje {caster}: {net.get('err')}",
              "PC-en har ikkje nett, eller casteradressa er feilstava. Sjekk mobil-ruter/Wi-Fi. NB: er PC-en kopla til Wi-Fi-en "
              "til mottakaren (t.d. 192.168.10.x), har han ofte ikkje internett – bruk mobil-ruter eller kabel i tillegg.")
    elif net.get("tcp") is False:
        _step(S, "net", "Internett og caster", FAIL, f"{caster} ({net.get('ip')}) svarar ikkje på port {cport}: {net.get('err')}",
              "Sjekk portnummeret, eller om casteren er nede. Ein brannmur kan stengje porten.")
    else:
        _step(S, "net", "Internett og caster", WARN, f"{caster}:{cport} svarar ({net.get('ms')} ms), men NTRIP er ikkje tilkopla.",
              "Sjå neste steg (innlogging/mountpoint).")

    # ---------- 7. Innlogging og mountpoint ----------
    if not caster:
        _step(S, "auth", "Innlogging og mountpoint", SKIP)
    elif st.get("ntrip_connected"):
        _step(S, "auth", "Innlogging og mountpoint", OK, f"Mountpoint {cfg.get('mountpoint')}")
    elif err.startswith("NTRIP"):
        low = err.lower()
        act = ("Feil brukarnamn/passord, eller kontoen er i bruk på ei anna eining samtidig." if "401" in low or "passord" in low
               else "Mountpointet finst ikkje – bruk HENT MOUNTPOINTS og vel frå lista." if "mount" in low or "404" in low or "kjeldetabell" in low
               else "Sjå feilmeldinga. SNOWMAN prøver igjen av seg sjølv.")
        _step(S, "auth", "Innlogging og mountpoint", FAIL, err[:300], act)
    else:
        _step(S, "auth", "Innlogging og mountpoint", WAIT, "Koplar til …")

    # ---------- 8. Korreksjonar frå casteren ----------
    r = st.get("rtcm") or {}
    types = {int(t) for t in (r.get("types") or {}) if str(t).isdigit()}
    if not st.get("ntrip_connected"):
        _step(S, "rtcm", "Korreksjonar frå basen", SKIP, "Ventar på NTRIP.")
    elif not r.get("frames"):
        _step(S, "rtcm", "Korreksjonar frå basen", WAIT if (st.get("ntrip_wait") or 0) < 15 else FAIL,
              f"Ingen gyldige RTCM-meldingar endå ({st.get('bytes_rtcm', 0)} byte motteke).",
              "Er det framleis 0 etter 30 s: feil mountpoint eller format (må vere RTCM 3).")
    elif r.get("age") is not None and r["age"] > 10:
        _step(S, "rtcm", "Korreksjonar frå basen", FAIL, f"Siste korreksjon for {r['age']:.0f} s sidan.",
              "Mobilnettet heng eller basen har stoppa. SNOWMAN koplar til på nytt automatisk.")
    else:
        ce = r.get("crcErr") or 0
        _step(S, "rtcm", "Korreksjonar frå basen", WARN if ce > 10 else OK,
              f"{r.get('frames')} gyldige meldingar · {ce} CRC-feil · typar {', '.join(sorted(r.get('types') or {}))}",
              "Mange CRC-feil: ustabilt mobilnett." if ce > 10 else "")

    # ---------- 9. Basen sender det som trengst ----------
    if not r.get("frames"):
        _step(S, "base", "Basen: observasjonar og posisjon", SKIP)
    else:
        miss = []
        if not (types & OBS_TYPES):
            miss.append("observasjonar (1004/1012 eller MSM)")
        if r.get("station") is None:
            miss.append("baseposisjon (1005/1006)")
        if miss:
            _step(S, "base", "Basen: observasjonar og posisjon", FAIL, "Manglar: " + ", ".join(miss),
                  "Basen sender ikkje nok til RTK. Vel eit anna mountpoint, eller kontakt den som driv basen.")
        else:
            _step(S, "base", "Basen: observasjonar og posisjon", OK,
                  f"Satellittsystem: {', '.join(r.get('systems') or []) or '?'} · stasjon {r.get('station')}")

    # ---------- 10. Avstand til basen ----------
    km = r.get("baseKm")
    if km is None:
        _step(S, "dist", "Avstand til basen", SKIP, "Kjem når både posisjon og baseposisjon er kjende.")
    elif km > 35:
        _step(S, "dist", "Avstand til basen", FAIL, f"{km} km", "For langt for sikker RTK FIX. Vel ein nærare base eller nettverks-RTK (t.d. CPOS).")
    elif km > 20:
        _step(S, "dist", "Avstand til basen", WARN, f"{km} km", "Langt – FIX kan ta tid og vere ustabil. Under 20 km er best.")
    else:
        _step(S, "dist", "Avstand til basen", OK, f"{km} km")

    if mode == "snowman" and sim:
        _step(S, "motor", "RTK-motoren i SNOWMAN", SKIP, "Simulatoren sender ferdig rekna RTK (GGA) – rådata trengst ikkje i test.")
    elif mode == "snowman":
        _snowman_steps(S, st, r, now)
    elif mode == "unicore":
        _unicore_steps(S, st, have_pos, now)
    else:   # mottakar_sjolv: mottakaren hentar korreksjonane sjølv – SNOWMAN berre les
        bid = str(st.get("base_id") or "").strip()
        if not have_pos:
            _step(S, "use", "Mottakaren får korreksjonar sjølv", SKIP)
        elif fix in ("RTK FIX", "RTK FLOAT"):
            _step(S, "use", "Mottakaren får korreksjonar sjølv", OK, f"Korreksjonsalder {st.get('corr_age')} s · base-ID {bid or '?'}")
        else:
            _step(S, "use", "Mottakaren får korreksjonar sjølv", FAIL, f"Status {fix}" + (f" · base-ID {bid}" if bid else ", tomt korreksjonsfelt i GGA"),
                  "Korreksjonane kjem ikkje fram til mottakaren. Sjekk på mottakaren: RTK Data Source = GSM/GPRS (SIM med data, caster, "
                  "mountpoint og konto lagt inn i mottakaren) eller UHF (radio frå basen), og «Datalink Status» (t.d. Zenith: Status Info).")

    # ---------- 14. RTK-løysing ----------
    if fix == "RTK FIX" or fix == "SIMULERT":
        src = st.get("rtk_src")
        _step(S, "rtk", "RTK FIX", OK, fix + (" (rekna i SNOWMAN)" if src == "snowman" else
                                               " (reserve: RTKLIB i SNOWMAN – UM981 har ikkje FIX no)" if src == "snowman_reserve" else
                                               " (rekna i UM981)" if mode == "unicore" else ""))
    elif fix == "RTK FLOAT":
        _step(S, "rtk", "RTK FIX", WAIT, "RTK FLOAT – mottakaren reknar seg fram mot FIX.",
              "Vent 1–3 min med fri sikt. Varer det: betre sikt, fleire satellittsystem, eller nærare base.")
    else:
        mo = st.get("motor") or {}
        if mode == "snowman" and mo.get("ready") and mo.get("rover_obs") and mo.get("base_obs") and not mo.get("sol"):
            # Rådata og basedata kjem fram, men RTKLIB reknar ingen løysing – vis kvifor (feilmeldinga frå RTKLIB).
            err = str(mo.get("err") or "").split(": ", 1)[-1] or "ingen melding"
            _step(S, "rtk", "RTK FIX", FAIL, f"RTK-motoren reknar ingen løysing: «{err}»",
                  "«no common satellite»: roveren og basen har ingen felles satellittar – same satellittsystem må vere på i "
                  "begge (TH: GPS + GLONASS). «point pos error»: for få satellittar eller manglande baner. «age of "
                  "differential»: basedataa er for gamle.")
        else:
            _step(S, "rtk", "RTK FIX", SKIP if not have_pos else FAIL, f"Status {fix}")

    # ---------- 15. Snødjupne ----------
    ds = st.get("depth_status")
    if stale:
        _step(S, "depth", "Snødjupne", SKIP, "GNSS har stoppa – ingen gjeldande snødjupne.")
    elif fix not in ("RTK FIX", "SIMULERT"):
        _step(S, "depth", "Snødjupne", SKIP, "Krev RTK FIX.")
    elif ds == "OK":
        _step(S, "depth", "Snødjupne", OK, f"{st.get('depth')} m")
    else:
        txt = {"OUTSIDE": "Maskina er utanfor terrengmodellen.", "NO_CAL": "Kalibrering manglar.", "NO_ENGINE": "Terrengmotoren manglar.",
               "NEGATIVE": "Negativ snødjupne – sjekk høgdesystem og kalibrering.", "NO_GEOID": "Geoidehøgd manglar.", "NO_HEIGHT": "Inga GNSS-høgd."}
        _step(S, "depth", "Snødjupne", WARN, txt.get(ds, str(ds)), "Innst. › Terreng og Kalibrering.")

    first = next((s for s in S if s["status"] == FAIL), None) or next((s for s in S if s["status"] in (WARN, WAIT)), None)
    return {"steps": S, "first": first["id"] if first else None, "ok": first is None, "fix": fix, "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def _unicore_steps(S, st, have_pos, now):
    """v1.6.160: «I UM981» – kortet reknar RTK. Tre steg: korreksjonane blir sende, kortet brukar dei, og RTKLIB i
    SNOWMAN kontrollerer posisjonen."""
    rs = st.get("rx_send") or {}
    age = rs.get("age")
    if not st.get("ntrip_connected"):
        _step(S, "send", "Korreksjonar til UM981", SKIP, "Ventar på NTRIP.")
    elif not st.get("serial_connected") or not rs:
        _step(S, "send", "Korreksjonar til UM981", WAIT, "Porten til kortet er ikkje open for korreksjonar endå.")
    elif rs.get("errors") and rs.get("err") and (age is None or age > 5):
        _step(S, "send", "Korreksjonar til UM981", FAIL, f"Fekk ikkje sendt: {rs.get('err')}",
              "Kortet tek ikkje imot. Sjekk USB-kabelen, og at UPrecise eller eit anna program ikkje har porten.")
    elif not rs.get("frames") and (st.get("rtcm") or {}).get("frames"):
        _step(S, "send", "Korreksjonar til UM981", FAIL, "Korreksjonane kjem frå casteren, men ingen er sende til kortet.",
              "Vel «I UM981» på nytt og trykk LAGRE / KOPLE TIL (porten blir då opna for korreksjonar). Send rapporten om det varer.")
    elif not rs.get("frames"):
        _step(S, "send", "Korreksjonar til UM981", WAIT, "Ingen korreksjonar sendt endå.")
    elif age is not None and age > 10:
        _step(S, "send", "Korreksjonar til UM981", FAIL, f"Siste korreksjon sendt for {_dur(age)} sidan.",
              "Korreksjonane frå casteren har stoppa – sjå stega for NTRIP over.")
    else:
        _step(S, "send", "Korreksjonar til UM981", OK,
              f"{rs['frames']} RTCM-rammer ({rs.get('bytes', 0) // 1024} kB) sendt · siste for {age} s sidan · berre RTCM med rett CRC"
              + (f" · {rs['refused']} forsøk på å sende anna stoppa" if rs.get("refused") else ""))

    q = st.get("rx_q")
    rxfix = {4: "RTK FIX", 5: "RTK FLOAT", 1: "GPS", 2: "DGPS", 6: "DR", 0: "NO FIX"}.get(q, f"kvalitet {q}")
    ca, bid = st.get("rx_corr_age"), str(st.get("rx_base_id") or "").strip()
    if not have_pos or q is None:
        _step(S, "accept", "UM981 brukar korreksjonane", SKIP, "Ventar på posisjon frå kortet.")
    elif ca or q in (4, 5):
        _step(S, "accept", "UM981 brukar korreksjonane", OK, f"UM981: {rxfix}" + (f" · korreksjonsalder {ca} s" if ca else "")
              + (f" · base-ID {bid}" if bid else ""))
    elif not rs.get("frames"):
        _step(S, "accept", "UM981 brukar korreksjonane", WAIT, f"UM981: {rxfix} – ventar på korreksjonar.")
    else:
        _step(S, "accept", "UM981 brukar korreksjonane", FAIL, f"UM981: {rxfix}, tomt korreksjonsfelt i GGA – kortet brukar ikkje korreksjonane.",
              "Kortet må stå i rovermodus: i UPrecise «MODE ROVER» og «SAVECONFIG» (ikkje basemodus). Basen må sende MSM og "
              "baseposisjon (1005/1006). Kortet treng nokre sekund til minutt med fri sikt.")

    k, mo = st.get("rtk_kontroll") or {}, st.get("motor") or {}
    if not mo:
        _step(S, "ctrl", "Kontroll med RTKLIB i SNOWMAN", WAIT, "RTKLIB startar – ingen kontroll av UM981 endå.")
    elif k.get("varsel"):
        _step(S, "ctrl", "Kontroll med RTKLIB i SNOWMAN", WARN,
              f"UM981 og RTKLIB er ueinige: {k.get('dh')} cm grunnriss, {k.get('dv')} cm høgd "
              f"(grense {k.get('grense', ['?', '?'])[0]:.0f}/{k.get('grense', ['?', '?'])[1]:.0f} cm)",
              "Éin av dei har truleg feil FIX. Sjå snødjupna kritisk og kontroller mot eit kjent punkt. Varer det: vel «I SNOWMAN» "
              "(Innst. › GNSS) og ta opptak til analyse.")
    elif k and now - (k.get("t") or 0) < 10:
        _step(S, "ctrl", "Kontroll med RTKLIB i SNOWMAN", OK,
              f"Einige: {k.get('dh')} cm grunnriss, {k.get('dv')} cm høgd no · median {k.get('dh_median')}/{k.get('dv_median')} cm, "
              f"maks {k.get('dh_maks')}/{k.get('dv_maks')} cm over {k.get('n')} epokar")
    elif not mo.get("rover_obs"):
        _step(S, "ctrl", "Kontroll med RTKLIB i SNOWMAN", WARN, "Kortet sender ikkje rådata – RTKLIB kan ikkje kontrollere UM981.",
              "Behald RTCM-rådata på kortet (RTCM1074/1084/1094/1124 1 og banene 1019/1020/1042/1046 10).")
    else:
        _step(S, "ctrl", "Kontroll med RTKLIB i SNOWMAN", SKIP,
              f"Ingen felles FIX å samanlikne no (RTKLIB: {mo.get('last_name') or '–'}). UM981 reknar åleine.")


def report(res, version=""):
    """Rapport som tekst (til å kopiere og sende) – utan passord eller brukarnamn."""
    sym = {OK: "✓", WARN: "!", FAIL: "✗", WAIT: "…", SKIP: "–"}
    lines = [f"SNOWMAN {version} – RTK-feilsøking {res['time']} – status {res['fix']}"]
    for s in res["steps"]:
        lines.append(f"{sym.get(s['status'], '?')} {s['title']}: {s['detail']}".rstrip(": "))
        if s["status"] in (FAIL, WARN) and s["action"]:
            lines.append(f"   → {s['action']}")
    return "\n".join(lines)


if __name__ == "__main__":     # sjølvtest: python3 rtksjekk.py
    now = time.time()
    base = {"serial_connected": True, "port": "COM4", "baud": 115200, "gga_time": now - 0.5, "fix": "GPS", "satellites": 27, "hdop": 0.5,
            "ntrip_connected": True, "ntrip_proto": "NTRIP 1", "bytes_rtcm": 1480730,
            "rtcm": {"frames": 11580, "crcErr": 0, "types": {"1004": 1, "1006": 1, "1008": 1, "1012": 1, "1033": 1}, "systems": ["GLONASS", "GPS"],
                     "station": 0, "baseKm": 11.25, "age": 0.2},
            "corr_age": None, "base_id": None}
    cfg = {"serial_port": "COM4", "baud": 115200, "caster": "gpsbase.dyndns.org", "caster_port": 2101, "mountpoint": "TH"}
    ports = [{"port": "COM3", "desc": "Standard Serial over Bluetooth link (COM3)"}, {"port": "COM4", "desc": "Standard Serial over Bluetooth link (COM4)"}]
    motor = {"ready": True, "rover_obs": 0, "rover_types": {}, "base_obs": 50, "base_age": 0.5, "eph": 0, "base_pos": [1, 2, 3]}
    # Felttilstanden 9.10.: Zenith sender berre GGA → RTK i SNOWMAN stoppar på «rådata»
    r = check(dict(base, motor=dict(motor)), cfg, ports, None, now)
    print(report(r, "test"))
    assert r["first"] == "raw", r["first"]
    r = check(dict(base, serial_connected=False, last_error="Serial: could not open port 'COM4': FileNotFoundError(2, ...)"), cfg, ports, None, now)
    assert r["first"] == "open", r["first"]
    act = lambda r, k: next(x for x in r["steps"] if x["id"] == k)["action"]
    assert act(r, "open").startswith("Bluetooth:"), act(r, "open")      # Bluetooth-port → Bluetooth-råd
    usb = [{"port": "COM3", "desc": "USB Serial Port (COM3)"}]
    r = check(dict(base, serial_connected=False, port="COM3"), dict(cfg, serial_port="COM3"), usb, None, now)
    r2 = check(dict(base, gga_lag=9.1, gga_lag_excess=7.8, rx_backlog=5200), cfg, ports, None, now)
    d2 = next(x for x in r2["steps"] if x["id"] == "data")
    assert d2["status"] == WARN and "+7.8 s" in d2["detail"] and "profilet" in d2["action"], d2
    assert r["first"] == "open" and act(r, "open").startswith("USB/kabel:") and "lampa blir blå" not in act(r, "open"), act(r, "open")
    r = check(dict(base, ntrip_connected=False, rtcm={}), cfg, ports, {"dns": False, "err": "getaddrinfo failed"}, now)
    assert r["first"] == "net"
    sm = dict(base, rtk_mode="snowman", fix="MANUELL", motor=dict(motor))
    r = check(sm, cfg, ports, None, now)
    assert r["first"] == "raw", r["first"]
    sm["motor"].update(rover_obs=300, rover_age=0.2, rover_types={"1077": 300})
    r = check(sm, cfg, ports, None, now)
    assert r["first"] == "eph", r["first"]
    sm["motor"].update(eph=20); sm.update(fix="RTK FIX", rtk_src="snowman", depth_status="OK", depth=0.9)
    r = check(sm, cfg, ports, None, now)
    assert r["ok"], [(x["id"], x["status"]) for x in r["steps"] if x["status"] not in (OK, SKIP)]
    print(report(r, "snowman-test"))
    # Felttilstanden 28.10.: Emlid RS+ sender berre rådata (1002/1010), basedata kjem, men motoren reknar ingenting
    rs = dict(base, rtk_mode="snowman", fix="NO DATA", gga_time=None, motor=dict(motor, rover_obs=674, rover_age=0.2,
              rover_types={"1002": 674, "1010": 674, "1006": 13}, base_obs=135, eph_file=5894, sol=0,
              err="16:50:43.40: no common satell"))
    r = check(rs, cfg, ports, None, now)
    st_ = {x["id"]: x for x in r["steps"]}
    r2 = check(dict(rs, motor=dict(rs["motor"], sats={"GPS": {"rover": 9, "base": 10, "felles": 8, "bane": 8},
              "GLONASS": {"rover": 7, "base": 7, "felles": 6, "bane": 0}, "SBAS": {"rover": 2, "base": 0, "felles": 0, "bane": 0}})),
               cfg, ports, None, now)
    c = {x["id"]: x for x in r2["steps"]}["common"]
    assert c["status"] == WARN and "GLONASS" in c["action"] and "GLONASS 0/6" in c["detail"], c
    assert st_["data"]["status"] == WAIT, st_["data"]
    assert st_["rtk"]["status"] == FAIL and "no common satell" in st_["rtk"]["detail"], st_["rtk"]
    print(report(r, "rs-test"))
    ms = dict(base, rtk_mode="mottakar_sjolv", fix="GPS", ntrip_connected=False, rtcm={})
    r = check(ms, cfg, ports, None, now)
    assert r["first"] == "use", r["first"]
    r = check(dict(ms, fix="MANUELL"), cfg, ports, None, now)
    assert r["first"] == "mode", r["first"]
    r = check(dict(ms, fix="RTK FIX", corr_age=1.0, base_id="0000", depth_status="OK", depth=1.0), cfg, ports, None, now)
    assert r["ok"], [(x["id"], x["status"]) for x in r["steps"] if x["status"] not in (OK, SKIP)]
    assert not any(x["id"] in ("send", "accept") for x in r["steps"])   # ingen steg om å sende til mottakaren
    # v1.6.160: «I UM981» – kortet reknar, SNOWMAN sender korreksjonane og kontrollerer
    us = dict(base, rtk_mode="unicore", fix="GPS", rx_q=1, rx_send={"frames": 0, "bytes": 0, "refused": 0, "errors": 0, "age": None},
              motor=dict(motor))
    r = check(us, cfg, ports, None, now)
    assert r["first"] == "send", r["first"]
    us["rx_send"] = {"frames": 900, "bytes": 200000, "refused": 0, "errors": 0, "age": 0.4}
    r = check(us, cfg, ports, None, now)
    assert r["first"] == "accept", r["first"]
    us.update(fix="RTK FIX", rx_q=4, rx_corr_age="1.0", rx_base_id="0980", rtk_src="mottakar", depth_status="OK", depth=0.5,
              rtk_kontroll={"n": 50, "dh": 0.8, "dv": 1.2, "t": now, "dh_median": 0.7, "dv_median": 1.0, "dh_maks": 1.9,
                            "dv_maks": 3.0, "varsel": False, "grense": [5, 8]})
    r = check(us, cfg, ports, None, now)
    assert r["ok"], [(x["id"], x["status"]) for x in r["steps"] if x["status"] not in (OK, SKIP)]
    assert "rekna i UM981" in {x["id"]: x for x in r["steps"]}["rtk"]["detail"]
    print(report(r, "unicore-test"))
    us["rtk_kontroll"] = dict(us["rtk_kontroll"], varsel=True, dh=12.0)
    r = check(us, cfg, ports, None, now)
    assert r["first"] == "ctrl", r["first"]
    print("OK")
