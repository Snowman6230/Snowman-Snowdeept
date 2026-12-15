#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""
SNOWMAN PC Prototype v1.6 – lokal teneste
GNSS/NTRIP-bru, Terrain Engine (snødjupne), førargrensesnitt og lagring av arbeidsøkter.

Flow:
  GNSS-mottakar (seriell) <-> SNOWMAN NTRIP <-> NTRIP caster
  Browser UI         <-> localhost HTTP/WebSocket-like polling API

No third-party packages required for the core service.
Windows COM ports are supported through a tiny PowerShell serial bridge if pyserial
is not installed; installing pyserial is recommended for reliable binary RTCM.
"""
VERSION="1.6.219"   # versjonen som er i bruk (same som APP_VERSION i driver.html)
import sys
import argparse, base64, shutil, collections, json, math, os, re, socket, threading, time, http.server, urllib.parse, urllib.request
from pathlib import Path

HERE=Path(__file__).resolve().parent
DATA=HERE/"data"; SESS=DATA/"sessions"
CFG_FILE=HERE/"snowman-config.local.json"   # lokal, aldri i git (sjå .gitignore)
VENDOR={"leaflet.js":"application/javascript","leaflet.css":"text/css","qrcode.js":"application/javascript","three.snowman.min.js":"application/javascript","snowman-icon.png":"image/png","trakkemaskin-side.png":"image/png","trakkemaskin-ovanfra.webp":"image/webp",
        # v1.6.186: fotomodellen av maskina i 3D (verktoy/lag_maskinmodell.py)
        "trakkemaskin-3d-front.webp":"image/webp","trakkemaskin-3d-bak.webp":"image/webp","trakkemaskin-3d-venstre.webp":"image/webp",
        "trakkemaskin-3d-hogre.webp":"image/webp","trakkemaskin-3d-fres-bak.webp":"image/webp","trakkemaskin-3d.json":"application/json"}
import terrain as T
TERR=T.TerrainLibrary(DATA/"terrain")
# v1.6.219: terrengfargar (dronefoto/ortofoto) som eige lag – aldri i høgderutenettet. Importen går i eigen prosess.
import ortofoto as OF
ORTO=OF.OrthoLibrary(DATA/"ortofoto",log=lambda m: LOG.event(m))
ORTO_VENT={}   # opplasta fargefiler som ventar på import: token → {"fil","namn","t"}
import snoflate as SF
SURF=SF.SnowSurface(DATA/"snoflate.json")   # snøflateminne: målt snøoverflate, til estimat framfor maskina
import ver as VER
WX=VER.Weather(DATA/"ver-cache.json",VERSION)   # vêr og snøproduksjon (MET Locationforecast), lagra for bruk utan nett
import frost as FR
try: import snokart as SK; SNOWMAP=SK.SnowMap()
except Exception: SK=SNOWMAP=None   # snøkartet krev numpy (same som terrengmotoren)
SNOWMAP_CACHE={}   # snøkart (estimat) i Vêr – byggjer på den gjeldande terrengmodellen
FROST=FR.Frost(DATA/"frost-cache.json",VERSION)  # målingar frå næraste vêrstasjonar (MET Frost) – «MÅLT NO» i Vêr
import kontroll as K
import helling as HL
HEL=HL.Helling()   # hellingskorreksjon: antenna står ikkje rett over beltet når maskina står på skrå
import skjer as SK_   # v1.6.157: snødjupne ved skjeret (venstre/høgre) og profil frå sida
import feltlogg as F
LOG=F.FeltLogg(DATA/"logg")   # feltlogg: alt frå mottakaren + det SNOWMAN rekna ut (Innst. › System)

import traceback, platform
def where(e):
    """Kvar i koden ein feil oppstod (fil:linje i funksjon) – til feltloggen."""
    tb=traceback.extract_tb(e.__traceback__) if e is not None and e.__traceback__ else []
    return f" [{Path(tb[-1].filename).name}:{tb[-1].lineno} i {tb[-1].name}]" if tb else ""
def _thread_err(a):
    LOG.event(f"Programfeil i tråd {a.thread.name if a.thread else '?'}: {a.exc_type.__name__}: {a.exc_value}{where(a.exc_value)}",err=True)
threading.excepthook=_thread_err
_old_hook=sys.excepthook
def _main_err(t,v,tb):
    try: LOG.event(f"Programfeil: {t.__name__}: {v}{where(v)}",err=True)
    except Exception: pass
    _old_hook(t,v,tb)
sys.excepthook=_main_err

def log_changes(what,before,after,keys):
    """Endra innstillingar til feltloggen (passord og brukarnamn blir aldri skrivne – berre at dei er endra)."""
    ch=[]
    for k in keys:
        a,b=before.get(k),after.get(k)
        if a!=b: ch.append(f"{k}: endra" if k in ("password","username") else f"{k}: {a} → {b}")
    if ch: LOG.event(f"Innstilling endra ({what}): "+"; ".join(ch))

def start_log(note):
    """Start feltloggen og skriv ei oppstartsblokk med alt som trengst for å forstå loggen (aldri passord)."""
    if LOG.active(): return LOG.name
    name=LOG.start(note)
    try:
        LOG.event(f"Oppstart: SNOWMAN v{VERSION} · {platform.platform()} · Python {platform.python_version()}")
        LOG.event(f"Kalibrering: antennehøgd {CFG['antZ']} m, høgdekorreksjon {CFG['zOff']} m, høgd via geoiden (Kartverket), "
                  f"lagra {bool(CFG.get('calibrated'))}"
                  +(f" (høgdevalet «{HEIGHT_OLD[0]}» er erstatta av geoide – kontroller høgdekorreksjonen)" if HEIGHT_OLD[0] else ""))
        LOG.event(f"Helling: {CFG.get('tiltMode')}, snu fram/bak {bool(CFG.get('tiltFlipPitch'))}, snu side {bool(CFG.get('tiltFlipRoll'))}")
        LOG.event(f"Mottakar: port {CFG['serial_port'] or '-'} @ {CFG['baud']}, RTK: {rtk_mode()}, "
                  +("SNOWMAN sender berre korreksjonar (heile RTCM-rammer med rett CRC) til mottakaren" if rtk_unicore()
                    else "berre lesing (SNOWMAN sender ikkje noko til mottakaren)"))
        LOG.event(f"NTRIP: {CFG['caster'] or '-'}:{CFG['caster_port']}/{CFG['mountpoint'] or '-'}, versjon {CFG.get('ntrip_version')}, "
                  f"vakthund {CFG.get('ntrip_timeout')} s, GGA kvart {CFG['gga_interval']} s, brukar sett {'ja' if CFG['username'] else 'nei'}")
        if T.AVAILABLE:
            ls=[f"{m.get('name')} ({m.get('type')}, {m.get('res')} m, {'aktiv' if m.get('active') else 'av'})" for m in TERR.listing()]
            LOG.event("Terrenglag: "+("; ".join(ls) if ls else "ingen"))
        try:
            u=json.loads(UI_CFG.read_text("utf-8")); c=u.get("cfg",u) if isinstance(u,dict) else {}
            LOG.event("Maskin: "+", ".join(f"{k} {c.get(k)}" for k in ("mname","machine","blade","bladeN","tiller","tillerN","target","tol","detail3d") if k in c))
        except Exception: pass
        if STATE.get("client_info"): LOG.event("Skjerm/3D: "+STATE["client_info"])
    except Exception as e: LOG.event(f"Kunne ikkje skrive oppstartsblokka: {e}{where(e)}",err=True)
    return name
KON=K.Kontroll(DATA/"kontroll.json",TERR if T.AVAILABLE else None,T.utm_inverse)
try:
    import trasear as TR   # trasear (yttergrenser), forbodne område og prosent preparert – krev numpy som Terrain Engine
    TRA=TR.Trasear(DATA/"trasear.json",SESS)
    TR.set_speed_source(lambda: ui_cfg().get("transportKmh"))   # v1.6.184: Innst. › System (standard 49 km/t)
    OBJ=TR.Objekt(DATA/"objekt.json")   # hindringar (punkt) med varsel på skjerm og HUD
    import drivstoff as DS   # drivstoff (manuelt) og rapport per prepareringsdøgn
    FUEL=DS.Drivstoff(DATA/"drivstoff.json",TRA)
except ImportError as e:
    TR=TRA=FUEL=OBJ=None; TRA_ERR=str(e)
import kontorkopling as KK   # v1.6.136/137: anleggspakke frå kontoret (SNOWMAN Office)
KONTOR=KK.KontorKopling(DATA,VERSION,LOG.event)
import oppdvarsel   # v1.6.216: varsel om ny godkjend versjon (pc/stabil.json i greina «stabil», eller via Office)
VARSEL=oppdvarsel.Varsel(VERSION,DATA)
STYRT_TXT=("Styrt frå kontoret (SNOWMAN Office): trasear, forbodne område og kontrollpunkt blir endra på kontorsida. "
           "Send eit forslag, eller slå av koplinga til Office i Innst. › Trasear.")
def kontor_styrt(): return KONTOR.styrt(CFG) and MODUS[0]!="kontor"
# v1.6.138: OFFICE-MODUS – same program og same skjerm som i maskina, på kontor-PC-en, utan GNSS, NTRIP og RTK.
# Blir starta av SNOWMAN Office (kontor/v1.0) med SNOWMAN_MODUS=kontor, SNOWMAN_KONTOR_URL og SNOWMAN_KONTOR_NOKKEL.
# Kontoret teiknar trasear, hindringar og kontrollpunkt og hentar inn terrengmodellar her, og «Publiser til
# maskinene» sender alt som ei anleggspakke til SNOWMAN Office.
MODUS=[os.environ.get("SNOWMAN_MODUS") or "maskin"]
KONTOR_LOKAL={"url":(os.environ.get("SNOWMAN_KONTOR_URL") or "http://127.0.0.1:8790").rstrip("/"),
              "nokkel":os.environ.get("SNOWMAN_KONTOR_NOKKEL") or ""}
# v1.6.141: kontorsida inne i SNOWMAN (kontormodus) – kall vidare til SNOWMAN Office med den lokale nøkkelen.
# Berre JSON, berre lista adresser, og berre med eigen header (ein annan nettstad i nettlesaren kan ikkje sende han).
KONTOR_PROXY=re.compile(r"^(status|v1/(maskiner|anleggspakke/versjonar|anleggspakke/aktiv|anleggspakke/slett|forslag|forslag/svar|maskin/fjern|"
                        r"forbetringar|forbetringar/status|forbetringar/analyser|ai|ai/innstillingar|ai/forehandsvis|ai/analyser|"
                        r"base|brukarar|brukar|brukar/fjern|hendingar|oppdatering/sjekk|oppdater))$")
def kontor_proxy(h,u,body=None):
    sub=u.path[len("/api/kontormodus/k/"):]
    try:
        if MODUS[0]!="kontor": raise PermissionError("Berre i kontormodus (SNOWMAN Office).")
        if h.headers.get("X-Snowman-Kontor")!="1": raise PermissionError("Manglar X-Snowman-Kontor.")
        if not KONTOR_PROXY.match(sub): raise PermissionError("Ukjend adresse")
        path="/api/"+sub+("?"+u.query if u.query else "")
        r=kontor_lokal(path,json.loads(body or b"{}") if body is not None else None,timeout=600 if sub in ("v1/oppdater","v1/ai/analyser","v1/ai/sporsmal") else 30)
        if isinstance(r,dict) and r.get("ok") is False and "error" not in r: r["error"]=r.get("feil","Feil frå SNOWMAN Office")
        h.headers_ok(); h.wfile.write(json.dumps(r).encode())
    except PermissionError as e:
        h.headers_ok(403); h.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
    except Exception as e:
        h.headers_ok(502); h.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())

def kontor_lokal(path,body=None,fil=None,headers=None,timeout=30):
    """Kall til SNOWMAN Office på same PC (kontormodus) med den lokale nøkkelen."""
    if not KONTOR_LOKAL["nokkel"]: raise RuntimeError("Office-modus er ikkje starta frå SNOWMAN Office (manglar lokal nøkkel).")
    h={"X-Lokal-Nokkel":KONTOR_LOKAL["nokkel"],"User-Agent":f"SNOWMAN/{VERSION} kontormodus",**(headers or {})}
    data=None
    if body is not None: data=json.dumps(body).encode(); h["Content-Type"]="application/json"
    if fil is not None: data=open(fil,"rb"); h["Content-Length"]=str(Path(fil).stat().st_size); h["Content-Type"]="application/zip"
    rq=urllib.request.Request(KONTOR_LOKAL["url"]+path,data=data,headers=h,method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(rq,timeout=timeout) as r: return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try: msg=json.loads(e.read().decode("utf-8")).get("feil")
        except Exception: msg=None
        raise RuntimeError(msg or f"SNOWMAN Office svarte {e.code}")
    except (urllib.error.URLError,OSError) as e:
        raise RuntimeError(f"Får ikkje kontakt med SNOWMAN Office ({getattr(e,'reason',e)})")
    finally:
        if hasattr(data,"close"): data.close()
def kontor_live_loop():
    """v1.6.138: sanntid til SNOWMAN Office – posisjon, snødjupne og status kvart 10. s, og RTK FIX-målingar for
    deling. Berre når koplinga og sanntid er på. Prøver wifi på anlegget først, så maskinporten ute (sjå kontorkopling)."""
    punkt=[]; fixhist=[]; last_send=0.0; last_pt=0.0
    while not STOP.wait(1.0):
        try:
            if MODUS[0]=="kontor" or not CFG.get("kontor_on"): punkt.clear(); continue
            kontor_pakke_vakt()
            if not CFG.get("kontor_sanntid",True):
                punkt.clear()
                if time.time()-last_send>=30: last_send=time.time(); KONTOR.hjarteslag(CFG)
                continue
            st=dict(STATE); now=time.time()
            fresh=st.get("gga_time") and now-st["gga_time"]<5
            fx=st.get("fix") or ""
            fixhist.append(1 if fx=="RTK FIX" else 0); del fixhist[:-3600]
            if fresh and fx=="RTK FIX" and st.get("depth") is not None and now-last_pt>=2 and st.get("lat") is not None:
                punkt.append({"t":now,"lat":st["lat"],"lon":st["lon"],"h":st.get("h_nn2000"),"djupne":st["depth"],"fix":4,
                              "kalibrert":bool(CFG.get("calibrated")),"simulert":bool(st.get("simulated"))})
                last_pt=now; del punkt[:-900]
            if now-last_send<10: continue
            last_send=now
            prep=bool(HUD.get("preparing")) and now-HUD.get("t",0)<30
            status={"lat":st.get("lat") if fresh else None,"lon":st.get("lon") if fresh else None,
                    "fix":{"RTK FIX":4,"RTK FLOAT":5}.get(fx,1 if fresh else 0),"fixtekst":fx,
                    "fixdel":round(sum(fixhist)/len(fixhist),3) if len(fixhist)>=60 else None,
                    "djupne":st.get("depth") if fresh else None,"fart":st.get("speed"),"kurs":st.get("course"),
                    "prep":prep,"demo":bool(HUD.get("demo")),"simulert":bool(st.get("simulated"))}
            if KONTOR.live(CFG,status,list(punkt)): punkt.clear()
        except Exception as e:
            LOG.event(f"Sanntid til Office feila: {e}",err=True); STOP.wait(30)
VAKT={"hent":0.0}
def kontor_meld():
    """Hjarteslag med éin gong (i bakgrunnen), så kontoret ser kva pakke maskina har no."""
    threading.Thread(target=lambda: KONTOR.hjarteslag(CFG),daemon=True).start()
def kontor_pakke_vakt():
    """v1.6.154: ny pakke på kontoret → last ned og kontroller (ikkje ta i bruk); kontoret har bede om sletting →
    slett når prepareringa er stoppa, og gi føraren melding."""
    now=time.time()
    prep=bool(HUD.get("preparing")) and now-HUD.get("t",0)<30
    if KONTOR.slett_ordre and not prep:
        try:
            r=KONTOR.slett(kontor_restore,(lambda t: TERR.remove_office(t)) if T.AVAILABLE else None,KK_FILER,fra_kontoret=True)
            KONTOR.varsel={"t":now,"tekst":r["melding"]}; LOG.event("Office: "+r["melding"])
            kontor_meld()
        except Exception as e: LOG.event(f"Office: sletting frå kontoret feila: {e}",err=True)
    if KONTOR.treng_henting() and now-VAKT["hent"]>60 and not KONTOR.lock.locked():
        VAKT["hent"]=now
        try:
            r=KONTOR.fetch(CFG,kontor_apply)
            if r.get("klar"): LOG.event("Office: "+r["melding"])
        except Exception as e: LOG.event(f"Office: kunne ikkje hente ny anleggspakke: {e}")
def kontor_publiser(merknad="",terreng=True):
    if TRA is None or OBJ is None: raise RuntimeError("Trasear og hindringar krev numpy: "+TRA_ERR)
    try: ui=json.loads(UI_CFG.read_text("utf-8")); ui=ui.get("cfg",ui)
    except Exception: ui={}
    lag=TERR.export_layers() if (terreng and T.AVAILABLE) else []
    tmp=DATA/"anleggspakke"/"publiser.zip"; tmp.parent.mkdir(parents=True,exist_ok=True)
    # Tomme lister blir ikkje sende: då held maskinene på sine eigne (t.d. kontrollpunkt kontoret ikkje har lagt inn)
    tra=TRA.listing(); obj=[o for o in OBJ.listing() if not o.get("lokal")]; kp=list(KON.data.get("points",[]))
    if not (tra or obj or kp or lag): raise ValueError("Ingenting å publisere: legg inn trasear, hindringar, kontrollpunkt eller terreng først.")
    KK.lag_pakke(tmp,anlegg=str(ui.get("site") or ""),laga_av="kontoret",trasear=tra or None,objekt=obj or None,
                 kontrollpunkt=kp or None,terreng=lag)
    try:
        r=kontor_lokal("/api/v1/anleggspakke",fil=tmp,headers={"X-Merknad":urllib.parse.quote(str(merknad)[:300])},timeout=600)
    finally:
        tmp.unlink(missing_ok=True)
    LOG.event(f"Office: anleggspakke v{r['pakke']['versjon']} publisert til maskinene ({len(lag)} terrenglag)")
    return r
def kontor_apply(innhald):
    """Tek ei kontrollert anleggspakke i bruk. Alt blir sjekka før noko blir endra, så pakka gjeld heilt eller ikkje."""
    if TRA is None or OBJ is None: raise KK.Feil("Trasear og hindringar krev numpy: "+TRA_ERR)
    tra,obj,kp=innhald.get("trasear.json"),innhald.get("objekt.json"),innhald.get("kontrollpunkt.json")
    try:
        if tra is not None: TRA.replace_all(tra,dry=True)
        if obj is not None: OBJ.replace_from_package(obj,dry=True)
        if kp is not None: KON.replace_points(kp,dry=True)
    except (ValueError,KeyError,TypeError) as e:
        raise KK.Feil("Anleggspakka har ugyldig innhald: "+str(e))
    KONTOR.backup([DATA/"trasear.json",DATA/"objekt.json",DATA/"kontroll.json"])
    godkjende=0
    if tra is not None: TRA.replace_all(tra)
    if obj is not None: godkjende=OBJ.replace_from_package(obj)
    if kp is not None: KON.replace_points(kp)
    return godkjende
def rapport_bakgrunn(m):
    """v1.6.155: dempa bakgrunn til karta i PDF-rapporten – terrengmodellen (barmark) og hindringane i kartet."""
    import pdfrapport as PR
    hf=(lambda la,lo,X,Y:(lambda r:None if r is None else r[0])(TERR.heights_local(la,lo,X,Y))) if T.AVAILABLE else None
    return PR.bakgrunn(m,hf,list(OBJ.items) if OBJ is not None else [],TR.OBJ_TYPES)
if FUEL is not None: FUEL.bakgrunn=rapport_bakgrunn
KK_FILER=[DATA/"trasear.json",DATA/"objekt.json",DATA/"kontroll.json"]
def kontor_restore(mappe):
    """v1.6.154 (ANGRE/SLETT): trasear, hindringar og kontrollpunkt frå mappa (forrige/ eller for-kontoret/) inn att.
    Lokale hindringar (ventar på kontoret) og kontrollmålingar blir verande. mappe=None: berre det frå kontoret blir teke bort."""
    def les(n,key):
        if mappe is None: return None
        f=Path(mappe)/n
        if f.exists(): return json.loads(f.read_text("utf-8")).get(key,[])
        return [] if (Path(mappe)/(n+".manglar")).exists() else None
    tra,obj,kp=les("trasear.json","trasear"),les("objekt.json","objekt"),les("kontroll.json","points")
    if TRA is not None:
        with TRA.lock:
            TRA.items=tra if tra is not None else [t for t in TRA.items if t.get("source")!="kontoret"]
            TRA._masks.clear(); TRA._stamps.clear(); TRA._status=(0,None,None)
            TRA._save()
    if OBJ is not None:
        with OBJ.lock:
            lokale=[o for o in OBJ.items if o.get("lokal")]
            base=obj if obj is not None else [o for o in OBJ.items if o.get("source")!="kontoret" and not o.get("lokal")]
            ids={o.get("id") for o in base}
            OBJ.items=base+[o for o in lokale if o.get("id") not in ids]
            OBJ._save()
    if kp is not None:
        with KON.lock:
            KON.data["points"]=kp; KON._save()
def kontor_prep_stopp(kva):
    if HUD.get("preparing") and time.time()-HUD.get("t",0)<30:
        raise ValueError(f"Stopp prepareringa først. {kva} medan du preparerer.")
SIM_FASIT=DATA/"sim-fasit.json"   # skriven av simuler-leica.py: simulert snødjupne der maskina står (berre test)
def sim_truth():
    """Fasit frå simulatoren, berre når mottakaren er simulert og fila er fersk."""
    if not STATE.get("simulated"): return None
    try:
        if time.time()-SIM_FASIT.stat().st_mtime>3: return None
        return json.loads(SIM_FASIT.read_text()).get("snow")
    except Exception: return None

STATE = {
    "version":VERSION,"running":True,"serial_connected":False,"ntrip_connected":False,
    "port":"","baud":115200,"caster":"","mountpoint":"","bytes_rtcm":0,
    "last_gga":"","fix":"NO DATA","satellites":0,"hdop":None,"altitude":None,
    "lat":None,"lon":None,"last_error":"","last_update":0
}
CFG = {"serial_port":"","baud":115200,"caster":"","caster_port":2101,"mountpoint":"",
       "username":"","password":"","gga_interval":5,
       "ntrip_version":"auto","ntrip_timeout":20,   # NTRIP 1/2/auto, og vakthund: sekund utan korreksjonar før ny oppkopling
       "antZ":2.8,"zOff":0.0,"heightMode":"geoide","calibrated":False,
       "tiltMode":"auto","tiltFlipPitch":False,"tiltFlipRoll":False,
       "rtk_mode":"snowman",   # "snowman" (RTK i SNOWMAN – standard), "unicore" (UM981 reknar, SNOWMAN sender berre heile
                                # RTCM-rammer til kortet – eigaren 2026-11-29) eller "mottakar_sjolv" (SIM/radio, berre lesing)
       "hudLan":False,
       "auto_port":True,       # v1.6.113: Bluetooth-porten byter nummer i Windows – SNOWMAN finn sjølv porten som sender
       "frost_client_id":"",   # tomt = SNOWMAN sin innebygde Frost-ID (berre opne data); eit anlegg kan setje sin eigen
       "frost_stations":"",    # tomt = næraste stasjonar etter GPS; elles t.d. "SN60190,SN60225"
       # v1.6.137: kopling til SNOWMAN Office (PC på anlegget, port 8790) – valfri, av som standard (kap. 16/19).
       # (v1.6.136 heitte det kopling til SNOWMAN Base; base_* blir gjort om til kontor_* ved oppstart.)
       "kontor_on":False,"kontor_host":"","kontor_port":8790,"kontor_user":"","kontor_pass":"","kontor_maskinnamn":"",
       # v1.6.138: ute i bakken (sanntid): det faste namnet til anlegget og maskinporten til Office (valfri)
       "kontor_host_ute":"","kontor_port_ute":8791,"kontor_sanntid":True}
CFG_NOTE=[]   # v1.6.193: melding til feltloggen når innstillingane vart henta frå reservekopien
def read_json_safe(path):
    """v1.6.193: les ei innstillingsfil. Er ho øydelagd (t.d. straumbrot medan ho vart skriven), blir ho teken vare på
    som <namn>.oydelagd-<tid> og reservekopien (<namn>.bak, den førre gode utgåva) blir brukt. Returnerer
    (data, kjelde) der kjelde er "fil", "reserve" eller None (ingen fil)."""
    path=Path(path); bak=path.with_name(path.name+".bak")
    try: return json.loads(path.read_text("utf-8")),"fil"
    except FileNotFoundError: pass
    except Exception as e:
        try: shutil.copy2(path,path.with_name(path.name+".oydelagd-"+time.strftime("%Y%m%d-%H%M%S")))
        except Exception: pass
        CFG_NOTE.append(f"{path.name} var øydelagd ({e})")
    try:
        d=json.loads(bak.read_text("utf-8"))
        CFG_NOTE.append(f"{path.name}: henta frå reservekopien {bak.name}")
        try: write_atomic(path,json.dumps(d,ensure_ascii=False,indent=1))   # set den gode utgåva på plass att
        except Exception: pass
        return d,"reserve"
    except Exception: return None,None
def load_cfg():
    try:
        raw,_=read_json_safe(CFG_FILE)
        if raw is None: raise FileNotFoundError
        for k in ("on","host","port","user","pass","maskinnamn"):   # v1.6.136 → v1.6.137: Base → Office
            if "base_"+k in raw and "kontor_"+k not in raw: raw["kontor_"+k]=raw["base_"+k]
        if raw.get("kontor_port") in (0,"",None): raw["kontor_port"]=8790
        CFG.update({k:v for k,v in raw.items() if k in CFG})
    except FileNotFoundError: pass
    except Exception as e: print("Kunne ikkje lese config:",e)
    if CFG.get("heightMode")!="geoide":   # v1.6.95: berre geoide – eldre val (nn2000/ellipsoid) blir gjort om
        HEIGHT_OLD[0]=CFG.get("heightMode"); CFG["heightMode"]="geoide"
HEIGHT_OLD=[None]
REAL_PORT=[None]   # seriellporten til ekte mottakar; simulatorporten blir aldri lagra i innstillingane
def save_cfg():
    d=dict(CFG)
    if REAL_PORT[0] is not None: d["serial_port"]=REAL_PORT[0]
    try: write_atomic(CFG_FILE,json.dumps(d,indent=1),bak=True)   # v1.6.193: fsync + reservekopi (straumbrot i maskina)
    except Exception as e: print("Kunne ikkje lagre config:",e)
HUD={"t":0}   # siste tilstand frå førarskjermen (prep, tid, demo, mål), til HUD-visinga
DEPTH_TXT={"OUTSIDE":"UTANFOR TERRENGMODELL","NO_CAL":"KALIBRERING MANGLAR","NO_FIX":"IKKJE MÅLT – KREV RTK FIX",
    "NEGATIVE":"FEIL – SJEKK HØGDESYSTEM/KALIBRERING","NO_ENGINE":"TERRENGMOTOR MANGLAR","NO_HEIGHT":"INGA GNSS-HØGD","NO_GEOID":"GEOIDEHØGD MANGLAR"}
# v1.6.161 (eigaren): teksten på skjermane (HUD) – «utanfor» og «ventar på GPS» er ikkje feil i snødjupna. Loggen brukar DEPTH_TXT.
DEPTH_VIS=dict(DEPTH_TXT,OUTSIDE="Ingen terrengmodell her",NO_FIX="Ventar på RTK FIX",NO_HEIGHT="Ventar på GNSS-høgd")

def hud_state():
    """HUD-data sett saman i tenesta: GNSS og snødjupne direkte frå mottakaren (alltid ferske),
    prepareringsstatus frå førarskjermen. Då stoppar ikkje HUD sjølv om førarskjermen ligg i bakgrunnen."""
    now=time.time(); drv=dict(HUD); drv_age=now-drv.get("t",0); fresh_drv=drv_age<15
    # Alderen på GNSS-data er tida sidan siste tolka GGA – ikkje siste oppdatering av noko i STATE (NTRIP o.l.)
    gnss_age=now-STATE.get("gga_time",0); gnss_ok=STATE.get("serial_connected") and STATE.get("lat") is not None and gnss_age<5
    if fresh_drv and drv.get("demo"):
        out=drv; age=drv_age
    elif gnss_ok:
        out={k:drv.get(k) for k in ("preparing","elapsed","distance","area","target","tol","bounds","trase","warn","warnLevel","ahead")} if fresh_drv else {"target":0.8,"tol":0.1}
        d=STATE.get("depth"); ter=STATE.get("terrain") or {}
        out.update(src="gnss",demo=bool(STATE.get("simulated")),fix=STATE.get("fix"),sats=STATE.get("satellites"),
                   speed=round((STATE.get("speed") or 0)*3.6,1),heading=STATE.get("course"),
                   depth=d,depthNote=ter.get("name","") if d is not None else DEPTH_VIS.get(STATE.get("depth_status"),"IKKJE MÅLT"),
                   change=STATE.get("surf_change") if d is not None else None,
                   last=STATE.get("surf_last") if d is None else None)
        age=gnss_age
    elif fresh_drv:
        out=drv; age=drv_age
    else:
        out={"fix":"AV"}; age=min(drv_age,gnss_age)
    out["age"]=age; out["t"]=now-age
    out["reason"]="" if age<5 else ("Mottakaren har slutta å sende posisjon" if STATE.get("serial_connected") and STATE.get("gga_time")
                                      else "Ingen GNSS-data og førarskjermen er ikkje open")
    return out
LEIAR_KEYS=("src","demo","fix","sats","speed","heading","depth","depthNote","change","last","preparing","elapsed",
            "distance","area","target","tol","trase","warn","warnLevel","age","t","reason")
def leiar_state():
    """Driftsleiar-visinga (/leiar): kort og berre lesing. Same tal som HUD-en, pluss posisjon og maskinnamn.
    Inneheld aldri innstillingar, innloggingar eller rådata frå mottakaren."""
    h=hud_state(); out={k:h.get(k) for k in LEIAR_KEYS}
    now=time.time(); drv=dict(HUD); fresh_drv=now-drv.get("t",0)<15
    gnss_ok=STATE.get("serial_connected") and STATE.get("lat") is not None and now-STATE.get("gga_time",0)<5
    if h.get("src")=="gnss" and gnss_ok: lat,lon=STATE.get("lat"),STATE.get("lon")
    elif fresh_drv: lat,lon=drv.get("lat"),drv.get("lon")
    else:
        try: p=json.loads(LASTPOS.read_text("utf-8")); lat,lon=p.get("lat"),p.get("lon"); out["posOld"]=True; out["posT"]=int(p.get("t",0))*1000
        except Exception: lat=lon=None
    try: uc=json.loads(UI_CFG.read_text("utf-8")); c=uc.get("cfg",uc)
    except Exception: c={}
    out.update(ok=True,version=VERSION,machine=c.get("mname") or "Trakkemaskin",bounds=c.get("bounds") or [0.3,0.5,0.8,1.2,1.6],
               lat=lat,lon=lon,simulated=bool(STATE.get("simulated")),now=int(now*1000))
    return out
LEIAR_DAG={}   # dagsrapport med kart til driftsleiar-visinga: same tal som rapporten, mellomlagra litt (tung utrekning)
def leiar_dag(date=None):
    if FUEL is None: raise RuntimeError("Dagsrapport krev numpy: "+TRA_ERR)
    k=date or "i dag"; c=LEIAR_DAG.get(k)
    if c and time.time()-c[0]<(20 if k=="i dag" else 300): return c[1]
    r=FUEL.report(date,maps=True)
    r.pop("sessions",None)   # økt-ID-ar og detaljar trengst ikkje på mobilen
    r["ok"]=True; r["trasearAlle"]=[{k2:t.get(k2) for k2 in ("id","name","kind","level","color","poly","target")} for t in TRA.listing()] if TRA else []
    LEIAR_DAG[k]=(time.time(),r)
    if len(LEIAR_DAG)>8: LEIAR_DAG.pop(next(iter(LEIAR_DAG)))
    return r
LOCK=threading.Lock()
STOP=threading.Event()
serial_obj=None
ntrip_sock=None

UI_CFG=DATA/"ui-config.json"   # innstillingane i førarskjermen – same i kiosk og vanleg vindauge
def write_atomic(path,text,bak=False):
    """Skriv trygt: først til mellombels fil, så bytt ut. Straumbrot midt i gir aldri ei halvskriven fil.
    bak=True (v1.6.193): den førre utgåva blir først kopiert til <namn>.bak – men berre om ho er gyldig JSON, så ein
    reservekopi aldri blir overskriven av ei øydelagd fil."""
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    if bak and path.exists():
        try:
            old=path.read_text("utf-8"); json.loads(old)
            if old!=text:
                b=path.with_name(path.name+".bak.tmp")
                with open(b,"w",encoding="utf-8") as f: f.write(old); f.flush(); os.fsync(f.fileno())
                os.replace(b,path.with_name(path.name+".bak"))
        except Exception: pass
    tmp=path.with_name(path.name+".tmp")
    with open(tmp,"w",encoding="utf-8") as f:
        f.write(text); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)
import oppstart as O
from rtcm import RtcmMonitor, only_frames
import ntripklient as NK
RTCM=RtcmMonitor()   # kontroll av korreksjonane (gyldige rammer, meldingstypar, basestasjon)
def system_cfg():
    d=O.system_cfg(); d["autostart"]=O.autostart_status(); return d
RESTART=[False]   # «Start SNOWMAN på nytt» etter oppdatering: tenesta avsluttar med kode 3
SERVER=[None]   # hovudtenesta, så «Avslutt SNOWMAN» kan stoppe ho
HUD_TICK=threading.Condition()   # varslar HUD-straumane kvar gong ny GNSS-posisjon kjem
def update(**kw):
    with LOCK:
        STATE.update(kw); STATE["last_update"]=time.time()
        if "last_gga" in kw: STATE["gga_time"]=STATE["last_update"]   # berre ein tolka posisjon gjer GNSS-data «ferske»
    if "last_gga" in kw:
        with HUD_TICK: HUD_TICK.notify_all()

def nmea_check(line):
    """NMEA-sjekksum: XOR av teikna mellom «$» og «*» skal vere lik dei to hex-sifra etter «*».
    Returnerer True (rett), False (feil) eller None (linja har ingen sjekksum)."""
    if "*" not in line: return None
    body,_,ck=line[1:].partition("*")
    try: want=int(ck.strip()[:2],16)
    except ValueError: return False
    x=0
    for ch in body: x^=ord(ch)
    return x==want

def nmea_coord(v, hemi, is_lat):
    if not v: return None
    n=2 if is_lat else 3
    deg=float(v[:n]); mins=float(v[n:])
    x=deg+mins/60.0
    return -x if hemi in ("S","W") else x

_prev={"hist":[],"raw":[],"v":0.0,"h":None}
# v1.6.199 (eigaren: «står still og farta er 2,9 km/t», og 91 km/t før): farta blir rekna over 1–2,5 s, ikkje mellom to
# GGA-ar som kom tett. Flyttinga må vere større enn støyen for fix-typen før maskina reknast å køyre, og hopp som ville gitt
# meir enn 80 km/t blir ikkje brukte. Farta som blir vist, er medianen av utrekningane det siste sekundet, så eit kort
# hopp (t.d. 4 m i 0,3 s) ikkje slår ut. Før kunne 0,3 m støy over 0,1 s bli 3 m/s, og eit FLOAT-hopp kunne gi transportfart.
MOTION_NOISE={"RTK FIX":0.12,"SIMULERT":0.12,"RTK FLOAT":0.8}   # m over vindauget; andre fix-typar: 2,5 m
MOTION_MAX=80/3.6
def _motion(lat,lon,fix=None):
    """Fart (m/s) og kurs (grader) frå GGA-posisjonane det siste par sekunda – så tenesta kan forsyne HUD utan førarskjermen."""
    now=time.time(); pr=_prev; H=pr["hist"]
    if lat is None or lon is None:   # ingen posisjon (tunnel, NO FIX): fart 0, start på nytt
        H.clear(); pr["raw"].clear(); pr["v"]=0.0; return pr["v"],pr["h"]
    H.append((now,lat,lon))
    while H and now-H[0][0]>2.5: H.pop(0)
    old=None
    for x in H:   # nyaste punktet som er minst 1 s gammalt
        if now-x[0]>=1.0: old=x
        else: break
    if old is None:
        if len(H)==1: pr["v"]=0.0   # første posisjon etter opphald
        return pr["v"],pr["h"]
    dt=now-old[0]; dy=(lat-old[1])*111320; dx=(lon-old[2])*111320*math.cos(math.radians(lat)); d=math.hypot(dx,dy)
    noise=MOTION_NOISE.get(fix,2.5); R=pr["raw"]
    if d<noise: R.append((now,0.0))   # innanfor støyen: maskina står i ro (kursen blir ståande)
    elif d/dt>MOTION_MAX: R.append((now,None))   # hopp i posisjonen (t.d. FLOAT): ikkje bruk det
    else:
        R.append((now,d/dt))
        if d>=0.3: pr["h"]=(math.degrees(math.atan2(dx,dy))+360)%360
    while R and now-R[0][0]>1.0: R.pop(0)
    vs=sorted(x[1] for x in R if x[1] is not None)
    if vs: pr["v"]=vs[len(vs)//2] if len(vs)%2 else 0.5*(vs[len(vs)//2-1]+vs[len(vs)//2])
    return pr["v"],pr["h"]

SURFX={"chg":[],"last_t":0}
_TW={"mt":None,"w":0.0}
def tiller_w():
    """Fresbreidda (m) frå innstillingane i førarskjermen (UI_CFG), lesen på nytt berre når fila er endra."""
    try:
        mt=UI_CFG.stat().st_mtime
        if mt!=_TW["mt"]:
            u=json.loads(UI_CFG.read_text("utf-8")); c=u.get("cfg",u) if isinstance(u,dict) else {}
            _TW.update(mt=mt,w=float(c.get("tiller") or 0))
    except Exception: pass
    return _TW["w"]
_UIC={"mt":None,"c":{}}
def ui_cfg():
    """Innstillingane i førarskjermen (UI_CFG), lesne på nytt berre når fila er endra (v1.6.157)."""
    try:
        mt=UI_CFG.stat().st_mtime
        if mt!=_UIC["mt"]:
            u=json.loads(UI_CFG.read_text("utf-8")); _UIC.update(mt=mt,c=u.get("cfg",u) if isinstance(u,dict) else {})
    except Exception: pass
    return _UIC["c"]
BLADE_X_STD=3.0   # m frå midten av beltet fram til skjeret når det ikkje er målt (Innst. › Maskin)
def kurs_no(h):
    """Kursen til maskina: frå IMU/antenne når ho sender kurs (gjeld òg når maskina står), elles frå køyreretninga."""
    a=HEL.ant
    if HEL.antenna_ok() and a and a.get("heading") is not None: return float(a["heading"])
    return h if h is not None else STATE.get("course")
def skjer_upd(dstat,det,lat,lon,g,h):
    """v1.6.157: snødjupne på tvers ved skjeret, og planet maskina står i (til profilen)."""
    hk=kurs_no(h)
    if g is None and T.AVAILABLE and lat is not None:
        try: g=HL.Helling._terrain_grad(TERR,lat,lon)
        except Exception: g=None
    surface=det.get("surface") if dstat=="OK" else None
    STATE["mplan"]={"lat":lat,"lon":lon,"g":None if g is None else [round(g[0],4),round(g[1],4)],"hdg":hk,"surface":surface,"t":time.time()}
    if surface is None or hk is None or not T.AVAILABLE:
        STATE["skjer"]=None; STATE["tvers"]=None; return
    try:
        u=ui_cfg(); fx=float(u.get("bladeX") or BLADE_X_STD)
        # posisjonen er antenna (retta for helling); skjeret er målt frå midten av beltet → trekk frå antenneplasseringa
        ax=float(u.get("antX") or 0); ay=float(u.get("antY") or 0)
        lin=SK_.skjerlinje(TERR,lat,lon,surface,g,hk,fx-ax,-ay)
        if lin: lin["std"]=not ui_cfg().get("bladeX")
        STATE["skjer"]=lin
        # v1.6.183: same linje under midten av beltet – til sporet på kartet og i 3D (djupna på tvers, ikkje berre midten)
        tv=SK_.skjerlinje(TERR,lat,lon,surface,g,hk,-ax,-ay)
        if tv: tv["t"]=time.time()
        STATE["tvers"]=tv
    except Exception as e:
        STATE["skjer"]=None; STATE["tvers"]=None
        if time.time()-LOGRATE.get("skjer",0)>60: LOGRATE["skjer"]=time.time(); LOG.event(f"Skjer-utrekning: {e}{where(e)}",err=True)
def parse_gst(line):
    """$xxGST frå mottakaren: standardavvik breidd/lengd/høgd (felt 6–8, m). Berre når posisjonen er mottakaren sin –
    med RTK i SNOWMAN kjem talet frå motoren (v1.6.157)."""
    if STATE.get("rtk_src") in ("snowman","snowman_reserve") and MOTOR[0] is not None: return
    try:
        p=line.split("*")[0].split(",")
        a,b,c=float(p[6]),float(p[7]),float(p[8])
        h=math.hypot(a,b); update(pos_sd={"h":round(h,4),"v":round(c,4),"d3":round(math.sqrt(a*a+b*b+c*c),4),"src":"mottakar (GST)","t":time.time()})
    except Exception: pass
def surf_upd(dstat,det,lat,lon,ter,hdg=None,g=None):
    """Snøflateminnet: lagre overflata ved gyldig snødjupne, og rekn ut til HUD-en
    – endring i overflata sidan førre preparering (median av dei siste målingane), og
    – «sist målt her» frå minnet når den direkte målinga manglar (høgst 1 gong i sekundet)."""
    test=bool(STATE.get("simulated")); now=time.time()
    if dstat=="OK" and det.get("surface") is not None:
        # v1.6.110: heile fresbreidda (snøflata i 3D og estimatet framfor treng breidda, ikkje berre midtlinja)
        w=tiller_w()
        # v1.6.183: med målt sidehelling (IMU/antenne) blir breidda lagra i planet maskina står i – ein flat veg i ein
        # bratt bakke får då rett djupne ved kvar kant (t.d. 0,5 m mot fjellsida og 3 m mot dalsida). Utan målt
        # helling: som før, sidehellinga til det glatta terrenget.
        side=None
        if g is not None and hdg is not None:
            hr=math.radians(hdg); side=g[0]*math.cos(hr)-g[1]*math.sin(hr)
        # v1.6.184 (eigaren): fyll mellom førre og denne posisjonen (kvar 0,5 m), så snøflata i 3D blir heil – før vart
        # breidda berre lagra der kvar posisjon kom (1 gong i sekundet), og i fart vart det mellomrom.
        pv=SURFX.get("prev")
        if pv and hdg is not None:
            try:
                ml=111320.0; mo=ml*math.cos(math.radians(lat))
                dd=math.hypot((lat-pv["lat"])*ml,(lon-pv["lon"])*mo); dt=now-pv["t"]
                lim=TR.prep_speed() if TR else 49/3.6
                if 0.75<=dd<=30 and 0<dt<=5 and dd<=max(dt,0.2)*lim:
                    n=int(dd/0.5)
                    for k in range(1,n):
                        f=k/n
                        sd=None if side is None or pv["side"] is None else pv["side"]+(side-pv["side"])*f
                        SURF.add_swath(pv["lat"]+(lat-pv["lat"])*f,pv["lon"]+(lon-pv["lon"])*f,hdg,w,
                                       pv["s"]+(det["surface"]-pv["s"])*f,TERR.height,test=test,side_slope=sd)
            except Exception as e:
                if now-LOGRATE.get("surffill",0)>60: LOGRATE["surffill"]=now; LOG.event(f"Snøflateminnet (fylling): {e}",err=True)
        c=SURF.add_swath(lat,lon,hdg,w,det["surface"],TERR.height,test=test,side_slope=side)   # v1.6.193: lagring i eigen tråd
        SURFX["prev"]={"lat":lat,"lon":lon,"t":now,"s":det["surface"],"side":side} if hdg is not None else None
        L=SURFX["chg"]; L.append((now,c)); del L[:-15]
        v=[x[1] for x in L if x[1] is not None and now-x[0]<5]
        if len(v)>=5:
            dz=sorted(a for a,_ in v)[len(v)//2]; ag=sorted(b for _,b in v)[len(v)//2]
            STATE["surf_change"]={"dz":round(dz,2),"ageH":round(ag/3600,1)}
        else: STATE["surf_change"]=None
        STATE["surf_last"]=None
    else:
        STATE["surf_change"]=None
        SURFX["prev"]=None   # inga gyldig måling: ikkje fyll over holet
        if ter is not None and now-SURFX["last_t"]>1:
            SURFX["last_t"]=now
            try: STATE["surf_last"]=SURF.at(lat,lon,TERR.height,test=test)
            except Exception: STATE["surf_last"]=None
        elif ter is None: STATE["surf_last"]=None

LOGRATE={}   # siste tid ei hending av same slag vart skriven i feltloggen (unngår tusenvis av like linjer)
PARSE_LOCK=threading.RLock()   # v1.6.208: RTK-motoren leverer no frå sin eigen tråd – éin posisjon om gongen
def parse_gga(line):
    with PARSE_LOCK: return _parse_gga(line)
def _parse_gga(line):
    try:
        p=line.strip().split(",")
        if len(p)<10 or not p[0].endswith("GGA"): return
        q=int(p[6] or 0)
        # GGA-kvalitet: 9 = SBAS/EGNOS (NovAtel-baserte mottakarar, t.d. GeoMax Zenith) – betre enn GPS, men ikkje RTK
        names={0:"NO FIX",1:"GPS",2:"DGPS",3:"PPS",4:"RTK FIX",5:"RTK FLOAT",6:"DR",7:"MANUELL",8:"SIMULERT",9:"SBAS"}
        fix=names.get(q,f"FIX {q}")
        prev=STATE.get("fix")
        if prev!=fix and prev not in (None,"NO DATA"):   # endring i fix-type til feltloggen (RTK FIX → FLOAT er ein feil)
            LOG.event(f"Fix: {prev} → {fix} ({p[7] or '?'} satellittar)",err=(prev=="RTK FIX"))
        alt=float(p[9]) if p[9] else None
        sep=float(p[11]) if len(p)>11 and p[11] else None
        # Alder på korreksjonane (s) og ID til basestasjonen som mottakaren brukar (GGA-felt 13 og 14): viser om
        # mottakaren faktisk brukar korreksjonane. Tomt = mottakaren brukar ingen.
        try: corr_age=float(p[13]) if len(p)>13 and p[13] else None
        except ValueError: corr_age=None
        base_id=(p[14].split("*")[0].strip() or None) if len(p)>14 else None
        lat,lon=nmea_coord(p[2],p[3],True), nmea_coord(p[4],p[5],False)
        v,h=_motion(lat,lon,fix); HEL.add_position(lat,lon,alt)
        # Hellingskorreksjon: finn punktet der maskina står (under midten) og høgda ned til snøflata
        cal=CFG; mlat,mlon=lat,lon; tilt={"src":"av"}; g=None
        gN=T.GEOID.n(lat,lon) if T.AVAILABLE else None   # Kartverket-geoiden der antenna er
        cal=dict(CFG,_N=gN)   # høgda er alltid NN2000 = ellipsoidisk − N (v1.6.95, berre geoide)
        if T.AVAILABLE and lat is not None and lon is not None:
            g,tilt=HEL.gradient(lat,lon,alt,h,v,TERR,CFG)
            tilt["ant"]=sorted(HEL.sentences)   # kva hellingsmeldingar antenna har sendt
            if g is not None:
                mlat,mlon,ant_v,shift=HL.correct(lat,lon,g,float(CFG.get("antZ",0)))
                cal=dict(cal,antZ=ant_v); tilt.update(shift=round(shift,2),dz=round(float(CFG.get("antZ",0))-ant_v,3))
        # Terrain Engine: terrenghøgd under maskina og snødjupne
        ter=TERR.height(mlat,mlon) if (mlat is not None and mlon is not None) else None
        depth,dstat,det=T.snow_depth(alt,sep,fix,ter,cal) if T.AVAILABLE else (None,"NO_ENGINE",{})
        pst=STATE.get("depth_status")
        if pst is not None and pst!=dstat:   # kvifor forsvann (eller kom) snødjupna – med tala i augneblinken
            LOG.event(f"Snødjupne-status: {pst} → {dstat} ({DEPTH_TXT.get(dstat,'OK') if dstat!='OK' else 'snødjupne blir vist'}); "
                      f"høgd {det.get('H')}, overflate {det.get('surface')}, terreng {det.get('terrain')}, rå {det.get('raw')}, "
                      f"lag {(ter or {}).get('name','-')}",err=dstat in ("NEGATIVE","NO_GEOID","NO_HEIGHT","NO_ENGINE"))
        update(last_gga=line.strip(), fix=fix,
               satellites=int(p[7] or 0), hdop=float(p[8]) if p[8] else None,
               altitude=alt, geoid_sep=sep, lat=lat, lon=lon, tilt=tilt, geoid_model=None if gN is None else round(gN,3),
               h_nn2000=None if (alt is None or gN is None) else round(alt+(sep or 0)-gN,3),
               h_ell=None if alt is None else round(alt+(sep or 0),3), corr_age=corr_age, base_id=base_id,
               terrain=ter, depth=None if depth is None else round(depth,3), depth_status=dstat, depth_detail=det)
        update(speed=round(v,2), course=None if h is None else round(h))
        # v1.6.193: posisjon og snødjupne er lagra over – tilleggsfunksjonane kjem etterpå, kvar for seg, så ein feil
        # i snøflateminnet eller tverrlinja aldri stoppar GNSS (før kasta ein slik feil heile posisjonen → «INGEN DATA»)
        for nm,fn in (("snøflateminnet",lambda: surf_upd(dstat,det,mlat,mlon,ter,h if v>=0.3 else None,g if tilt.get("src") in ("IMU","antenne") else None)),
                      ("tverrlinja",lambda: skjer_upd(dstat,det,mlat,mlon,g,h))):
            try: fn()
            except Exception as e:
                if time.time()-LOGRATE.get("x_"+nm,0)>300:
                    LOGRATE["x_"+nm]=time.time(); LOG.event(f"Feil i {nm} (posisjon og snødjupne går som vanleg): {e}{where(e)}",err=True)
        LOG.row(STATE,CFG)
    except Exception as e:
        update(last_error=f"GGA parse: {e}")
        if time.time()-LOGRATE.get("gga",0)>60: LOGRATE["gga"]=time.time(); LOG.event(f"Kunne ikkje tolke GGA: {e}{where(e)}",err=True)

def serial_explain(e,port):
    """Kort forklaring på norsk av kvifor mottakarporten ikkje opnar (vist under «Feil» og i Innst. › GNSS)."""
    low=str(e).lower(); port=port or "porten"
    bt=False
    try:
        from serial.tools import list_ports
        bt=any(p.device.upper()==str(port).upper() and "bluetooth" in (p.description or "").lower() for p in list_ports.comports())
    except Exception: pass
    if "socket://" in low or str(port).startswith("socket://"):
        return "Får ikkje kontakt med mottakaren over nettverket. Sjekk adresse og port."
    if "permission" in low or "access is denied" in low or "tilgang" in low or "errno 13" in low:
        return (f"{port} er oppteken av eit anna program – t.d. eit anna GNSS-program, ein nettlesarfane med "
                "seriell-/Bluetooth-tilkopling eller ein SNOWMAN som alt køyrer. Lukk det, så koplar SNOWMAN til av seg sjølv.")
    if "121" in low or "semaphore" in low or "semafor" in low or "timeout" in low or "tidsavbrot" in low:
        return "Tidsavbrot: mottakaren svarar ikkje på Bluetooth (av, for langt unna eller kopla til ei anna eining)."
    if "filenotfound" in low or "errno 2" in low or "finner ikke" in low or "cannot find" in low or "no such file" in low:
        if bt or str(port).upper().startswith("COM"):
            return (f"Windows får ikkje opna {port}. Med Bluetooth tyder det nesten alltid at PC-en ikkje får samband med mottakaren: "
                    "1) Sjå at mottakaren er på og nær PC-en. 2) Kople frå alt anna som brukar mottakaren over Bluetooth "
                    "(telefon, kontrollar, andre program) – han tek berre éi tilkopling om gongen. 3) Hjelper ikkje det: "
                    "fjern mottakaren i Windows › Bluetooth, par han på nytt og bruk den nye UTGÅANDE porten. "
                    "Med kabel: sjekk at USB-kabelen sit i og at portnamnet er rett. SNOWMAN prøver igjen av seg sjølv.")
        return f"Porten {port} finst ikkje. Sjekk kabel og portnamn."
    return ""

# ---------- RTK i SNOWMAN (v1.6.91): RTKLIB-motor, rådata frå mottakaren + basen frå NTRIP ----------
import rtkmotor as RM
MOTOR=[None]   # RtkMotor når RTKLIB reknar (rtk_mode «snowman», eller «unicore» som kontroll og reserve) og motoren er klar
RTK_MODES=("snowman","unicore","mottakar_sjolv")
def rtk_mode():
    """«snowman» (RTK i SNOWMAN, standard), «unicore» (v1.6.160: UM981 reknar RTK sjølv, SNOWMAN sender korreksjonane
    og RTKLIB reknar ved sida av som kontroll og reserve) eller «mottakar_sjolv» (mottakaren hentar korreksjonane sjølv
    med SIM/radio). Eldre val der SNOWMAN sende korreksjonar («mottakar»/«mottakar_send») blir «snowman»."""
    m=str(CFG.get("rtk_mode") or "snowman")
    return m if m in RTK_MODES else "snowman"
def rtk_snowman(): return rtk_mode()=="snowman"
def rtk_unicore(): return rtk_mode()=="unicore"
def motor_on(): return rtk_mode() in ("snowman","unicore")   # RTKLIB i SNOWMAN reknar (i «unicore» som kontroll)
class LesePort:
    """Mottakarporten – BERRE LESING, alltid (eigaren 2026-10-11: «SNOWMAN skal aldri sende noko til GPS-antenna. Berre
    ta imot.»). Alt som les går gjennom; all skriving blir stoppa, så ingen feil eller seinare endring kan sende noko."""
    def __init__(self,port): self._p=port
    def write(self,data): raise PermissionError("Berre lesing: SNOWMAN sender ingenting til mottakaren")
    def flush(self): pass
    def __getattr__(self,k): return getattr(self._p,k)
class SendePort(LesePort):
    """v1.6.160 – berre i modusen «unicore» (eigaren 2026-11-29: «Ok då prøver vi å la UM981 rekne sjølv»).
    Porten kan BERRE skrive heile RTCM 3-rammer med rett CRC – korreksjonane frå basen. Tekst, kommandoar, halve eller
    øydelagde rammer blir stoppa her (same vern som LesePort), så mottakaren aldri kan få ein kommando frå SNOWMAN.
    Skrivinga har tidsgrense (write_timeout), så ein port som heng aldri stoppar NTRIP-sambandet."""
    def __init__(self,port):
        super().__init__(port); self._lock=threading.Lock()
        self.bytes=0; self.frames=0; self.refused=0; self.errors=0; self.t=0.0; self.err=""
    def write(self,data):
        if not only_frames(data):
            self.refused+=1
            raise PermissionError("Berre heile RTCM 3-rammer med rett CRC kan sendast til mottakaren")
        with self._lock:
            try: n=self._p.write(data)
            except Exception as e:
                self.errors+=1; self.err=str(e)[:160]; raise
        self.bytes+=len(data); self.frames+=_nframes(data); self.t=time.time(); self.err=""
        return n
    def status(self):
        return {"bytes":self.bytes,"frames":self.frames,"refused":self.refused,"errors":self.errors,"err":self.err,
                "age":round(time.time()-self.t,1) if self.t else None}
def _nframes(data):
    i=n=0
    while i+3<=len(data): i+=(((data[i+1]&3)<<8)|data[i+2])+6; n+=1
    return n
def send_to_receiver(clean):
    """v1.6.160: korreksjonar frå NTRIP til UM981 (berre i «unicore»). Feil blir loggførte, men stoppar aldri NTRIP."""
    so=serial_obj
    if not isinstance(so,SendePort):
        return
    try:
        if so.is_open: so.write(clean)
    except Exception as e:
        if time.time()-LOGRATE.get("rxsend",0)>60:
            LOGRATE["rxsend"]=time.time(); LOG.event(f"Fekk ikkje sendt korreksjonar til mottakaren: {e}",err=True)
    STATE["rx_send"]=so.status()

# v1.6.160: kontroll i «unicore» – same epoke frå UM981 (GGA) og RTKLIB i SNOWMAN, begge med FIX, blir samanlikna.
AVVIK_H=0.05     # m horisontalt mellom UM981 og RTKLIB før det blir varsla
AVVIK_V=0.08     # m i høgd (høgda er alltid litt meir usikker enn grunnriss)
AVVIK_N=10       # så mange epokar på rad over grensa før det blir varsla (eitt hopp er ikkje nok)
KTRL={"rx":{},"m":{},"d":[],"over":0,"varsel":False,"n":0}
def _gga_pos(line):
    """(utc, lat, lon, ellipsoidehøgd, kvalitet) frå ei GGA-linje, eller None."""
    try:
        p=line.split("*")[0].split(",")
        lat,lon=nmea_coord(p[2],p[3],True),nmea_coord(p[4],p[5],False)
        h=float(p[9])+(float(p[11]) if p[11] else 0.0)
        return (round(float(p[1]),1),lat,lon,h,int(p[6] or 0))
    except Exception: return None
def ktrl_add(kind,line):
    """kind «rx» (UM981) eller «m» (RTKLIB). Berre FIX blir samanlikna, på same UTC-tid."""
    g=_gga_pos(line)
    if not g or g[4]!=4 or g[1] is None: return
    me,other=KTRL[kind],KTRL["m" if kind=="rx" else "rx"]
    me[g[0]]=g
    while len(me)>60: me.pop(next(iter(me)))   # v1.6.207: 60 (før 20) – UM981 på 10 Hz fyller 20 på 2 s
    o=other.get(g[0])
    if not o: return
    a,b=(g,o) if kind=="rx" else (o,g)   # a = UM981, b = RTKLIB
    dn=(a[1]-b[1])*111320.0; de=(a[2]-b[2])*111320.0*math.cos(math.radians(a[1])); dv=a[3]-b[3]
    dh=math.hypot(dn,de)
    KTRL["d"].append((dh,dv)); KTRL["d"]=KTRL["d"][-300:]; KTRL["n"]+=1
    over=dh>AVVIK_H or abs(dv)>AVVIK_V
    KTRL["over"]=KTRL["over"]+1 if over else 0
    if KTRL["over"]>=AVVIK_N and not KTRL["varsel"]:
        KTRL["varsel"]=True
        LOG.event(f"KONTROLL: UM981 og RTKLIB i SNOWMAN er ueinige i {KTRL['over']} epokar på rad – "
                  f"{dh*100:.1f} cm grunnriss, {dv*100:+.1f} cm høgd (grense {AVVIK_H*100:.0f}/{AVVIK_V*100:.0f} cm)",err=True)
    elif KTRL["varsel"] and KTRL["over"]==0:
        KTRL["varsel"]=False; LOG.event(f"KONTROLL: UM981 og RTKLIB er einige att ({dh*100:.1f} cm, {dv*100:+.1f} cm)")
    hs=sorted(x[0] for x in KTRL["d"]); vs=sorted(abs(x[1]) for x in KTRL["d"])
    STATE["rtk_kontroll"]={"n":KTRL["n"],"dh":round(dh*100,1),"dv":round(dv*100,1),"t":time.time(),
                           "dh_median":round(hs[len(hs)//2]*100,1),"dv_median":round(vs[len(vs)//2]*100,1),
                           "dh_maks":round(hs[-1]*100,1),"dv_maks":round(vs[-1]*100,1),"varsel":KTRL["varsel"],
                           "grense":[AVVIK_H*100,AVVIK_V*100]}
# v1.6.181: kor gammal posisjonen er når han kjem fram (PC-klokka − GGA-tida). Klokka på PC-en kan gå feil, så det som
# tel, er auken over det lågaste dei siste 10 minutta («forseinking i SNOWMAN»): veks han, heng tenesta etter mottakaren.
LAGHIST=collections.deque()
def gga_lag(line,ser=None):
    try:
        hh=line.split(",")[1]
        if len(hh)<6: return
        g=int(hh[:2])*3600+int(hh[2:4])*60+float(hh[4:])
        now=time.time(); lag=((now%86400)-g+43200)%86400-43200
        LAGHIST.append((now,lag))
        while LAGHIST and now-LAGHIST[0][0]>600: LAGHIST.popleft()
        base=min(x[1] for x in LAGHIST); ex=lag-base
        try: wait=ser.in_waiting if ser is not None else None
        except Exception: wait=None
        STATE.update(gga_lag=round(lag,2),gga_lag_excess=round(ex,2),rx_backlog=wait)
        if ex>2 and len(LAGHIST)>30 and now-LOGRATE.get("lag",0)>60:
            LOGRATE["lag"]=now
            LOG.event(f"Posisjonen kjem {ex:.1f} s seinare enn vanleg (alder {lag:.1f} s, {wait if wait is not None else '?'} byte ventar på porten) – "
                      "tenesta heng etter mottakaren",err=True)
    except Exception:
        pass
PROFIL_MEM={}   # v1.6.181: siste utrekna profil (nøkkel: posisjonstid, test, terrenggenerasjon)
def motor_solution(gga,info):
    """Løysing frå RTK-motoren → same veg som GGA frå mottakaren (snødjupne, kart, logg).
    I «unicore» (v1.6.160) er UM981 hovudkjelda: løysinga frå RTKLIB blir då samanlikna med UM981, og ho blir berre
    brukt som reserve når RTKLIB har FIX og UM981 ikkje har det (eller har slutta å sende posisjon)."""
    if rtk_unicore():
        ktrl_add("m",gga)
        rx_fix=STATE.get("rx_q")==4 and time.time()-(STATE.get("rx_q_t") or 0)<3
        if info.get("stat")==1 and not rx_fix:
            if STATE.get("rtk_src")!="snowman_reserve": LOG.event("UM981 har ikkje FIX – RTKLIB i SNOWMAN (FIX) tek over som reserve")
            update(rtk_src="snowman_reserve",rtk_ratio=round(info.get("ratio",0),1))
            if info.get("sd"): update(pos_sd=dict(info["sd"],src="RTK i SNOWMAN (reserve)",t=time.time()))
            parse_gga(gga)
        return
    update(rtk_src="snowman",rtk_ratio=round(info.get("ratio",0),1))
    if info.get("sd"): update(pos_sd=dict(info["sd"],src="RTK i SNOWMAN",t=time.time()))   # v1.6.157: ± cm på skjermen
    parse_gga(gga)
def motor_start():
    """Start RTK-motoren i bakgrunnen (installerer pyrtklib første gong). Kallast ved oppstart og når valet blir slått på."""
    if MOTOR[0] is not None or not motor_on() or MODUS[0]=="kontor": return
    def run():
        m=RM.RtkMotor(on_solution=motor_solution,log=LOG.event)
        update(rtk_motor="startar")
        # Avspeling av opptak / test: SNOWMAN_RTK_REFTIME="2005-04-02" (veke for RTCM-tid), SNOWMAN_RTK_NAVFILE=banefil (RINEX)
        rt=os.environ.get("SNOWMAN_RTK_REFTIME"); ref=tuple(int(x) for x in rt.split("-")) if rt else None
        if m.start(install=True,ref_time=ref):
            nf=os.environ.get("SNOWMAN_RTK_NAVFILE")
            if nf: update(rtk_nav=f"fil {Path(nf).name}: {m.load_nav(nf)} baner")
            MOTOR[0]=m; update(rtk_motor="klar"); LOG.event("RTK-motor i SNOWMAN klar (RTKLIB)")
            threading.Thread(target=motor_nav_loop,daemon=True).start()
        else:
            update(rtk_motor="feil: "+RM.LIB_ERR[:200]); LOG.event("RTK-motor: "+RM.LIB_ERR,err=True)
    threading.Thread(target=run,daemon=True).start()
def motor_nav_loop():
    """Satellittbaner når verken mottakar eller base sender dei: BRDC-fila frå BKG (IGS).
    Sjekkar kvart minutt om felles GPS-/GLONASS-satellittar manglar gyldig bane (GLONASS-baner gjeld berre ±30 min).
    I så fall: spør kjelda kvart 2. min om fila er ny, og last ho ned berre når ho er endra. Elles: kvar time (v1.6.102)."""
    last=0.0; n_prev=None
    while not STOP.is_set() and MOTOR[0] is not None:
        m=MOTOR[0]
        if m.stats.get("eph",0)<4:
            sd=m.stats.get("sats") or {}
            gammal=any(isinstance(v,dict) and v.get("bane",0)<v.get("felles",0) for k,v in sd.items() if k in ("GPS","GLONASS"))
            every=120 if gammal else 3600
            if time.time()-last>=every or n_prev is None:
                last=time.time()
                try:
                    path=RM.fetch_brdc(DATA/"brdc",ua=WX.ua,max_age=0 if gammal else 3600)
                    if path:
                        bl=RM.BRDC_LAST
                        if bl.get("changed") or n_prev is None:
                            n_prev=m.load_nav(str(path))
                        rt=""
                        try:
                            if bl.get("remote"):
                                import email.utils
                                rt=time.strftime("%H:%M",time.localtime(email.utils.parsedate_to_datetime(bl["remote"]).timestamp()))
                        except Exception: pass
                        update(rtk_nav=f"BRDC-fil {path.name}: {n_prev} baner"+(f" · fila hos BKG sist endra {rt}" if rt else "")
                               +(f" · sjekka {time.strftime('%H:%M')}" if gammal else ""))
                except Exception as e: update(rtk_nav=f"BRDC-fil: {e}")
        STOP.wait(60)

# ---------- Opptak av rådata (v1.6.104): mottakar + base, til feilsøking av RTK i ettertid ----------
# Fil: data/opptak/opptak-ÅÅÅÅMMDD-TTMMSS.bin. Kvar post: tid (double, s), kind (b"R" mottakar / b"B" base), lengd (uint32), byte.
# Inneheld berre GNSS-data (RTCM/NMEA frå mottakaren og RTCM frå casteren) – ingen passord.
import struct
OPPTAK={"until":0.0,"path":None,"n":{"R":0,"B":0},"bytes":0,"start":None}
_opptak_lock=threading.Lock()
def opptak_write(kind,data):
    if not data or time.time()>OPPTAK["until"] or not OPPTAK["path"]: return
    try:
        with _opptak_lock, open(OPPTAK["path"],"ab") as f:
            f.write(struct.pack("<dcI",time.time(),kind.encode(),len(data))+bytes(data))
        OPPTAK["n"][kind]+=1; OPPTAK["bytes"]+=len(data)
    except Exception as e: LOG.event(f"Opptak: {e}",err=True); OPPTAK["until"]=0.0
def opptak_start(sek):
    sek=max(10,min(int(sek or 300),3600))
    d=DATA/"opptak"; d.mkdir(parents=True,exist_ok=True)
    OPPTAK.update(path=str(d/time.strftime("opptak-%Y%m%d-%H%M%S.bin")),until=time.time()+sek,n={"R":0,"B":0},bytes=0,start=time.time())
    LOG.event(f"Opptak av rådata starta ({sek} s): {Path(OPPTAK['path']).name}")
    return opptak_status()
def opptak_status():
    left=max(0.0,OPPTAK["until"]-time.time())
    return {"ok":True,"active":left>0,"left":round(left),"file":Path(OPPTAK["path"]).name if OPPTAK["path"] else None,
            "mottakar_bitar":OPPTAK["n"]["R"],"base_bitar":OPPTAK["n"]["B"],"bytes":OPPTAK["bytes"]}
def opptak_zip():
    """Siste opptak + status (motor, RTCM, oppsett utan passord/brukarnamn) i éi zip-fil."""
    import io, zipfile
    if not OPPTAK["path"] or not Path(OPPTAK["path"]).exists(): raise FileNotFoundError("Ingen opptak endå")
    st=dict(STATE); st["motor"]=MOTOR[0].status() if MOTOR[0] is not None else None
    cfg={k:v for k,v in CFG.items() if k not in ("password","username")}
    meta={"versjon":VERSION,"laga":time.strftime("%Y-%m-%d %H:%M:%S"),"opptak":opptak_status(),"oppsett":cfg,
          "status":{k:st.get(k) for k in ("fix","rtk_mode","rtk_nav","rtcm","motor","satellites","hdop")}}
    bio=io.BytesIO()
    with zipfile.ZipFile(bio,"w",zipfile.ZIP_DEFLATED) as z:
        z.write(OPPTAK["path"],Path(OPPTAK["path"]).name)
        z.writestr("status.json",json.dumps(meta,ensure_ascii=False,indent=1,default=str))
    return bio.getvalue(),Path(OPPTAK["path"]).stem+".zip"

SERIAL_REOPEN=threading.Event()   # «LAGRE / KOPLE TIL» eller døyande samband: lukk porten og opne han på nytt
SERIAL_IDLE=15.0                   # s utan data frå mottakaren før porten blir opna på nytt (mottakarar sender minst 1 Hz)
SERIAL_JUNK=30.0                   # v1.6.126: s med bytes, men utan gyldig NMEA eller RTCM-rådata, før porten blir opna på nytt

# ---------- Automatisk portval for Bluetooth (v1.6.113) ----------
# Felttest 29.10 med R12i: Windows laga nye utgåande Bluetooth-portar etter brot og ny paring (COM9 → COM8 → COM4, og
# COM4 forsvann og kom att). SNOWMAN lytta då på ein port som ikkje lenger var mottakaren. No: når vald port ikkje finst,
# eller det ikkje har kome data på to vakthund-periodar (ca. 30 s), lyttar SNOWMAN kort på dei andre Bluetooth-portane
# og byter til den som sender – rådata (RTCM) først når RTK blir rekna i SNOWMAN, elles NMEA. Berre lesing: ingenting
# blir sendt til nokon port. Kan slåast av med "auto_port": false. Kvart byte blir skrive i feltloggen.
AUTOPORT={"last_try":0.0,"last":None,"scanning":False}
AUTOPORT_MIN_S=45.0                # minst så lenge mellom kvar leiting
def _rtcm_frames(b):
    """Talet på heile RTCM 3-rammer med rett CRC i b."""
    from rtcm import crc24q
    n=i=0
    while True:
        i=b.find(0xD3,i)
        if i<0 or i+6>len(b): return n
        ln=((b[i+1]&3)<<8)|b[i+2]
        if not (b[i+1]&0xFC) and ln and i+ln+6<=len(b) and crc24q(b[i:i+ln+3])==int.from_bytes(b[i+ln+3:i+ln+6],"big"):
            n+=1; i+=ln+6
        else: i+=1
def _probe_port(dev,sek=5.0):
    """Lytt på ein port (berre lesing). Returnerer (rtcm-rammer, nmea-linjer, byte) eller None om han ikkje opnar."""
    import serial
    try:
        sp=serial.serial_for_url(dev, baudrate=int(CFG["baud"]), timeout=.2, do_not_open=True)
        for k in ("rtscts","xonxoff","dsrdtr","dtr","rts"):
            try: setattr(sp,k,False)
            except Exception: pass
        sp.open()
    except Exception: return None
    got=b""; t=time.time()
    try:
        while time.time()-t<sek and len(got)<30000 and not STOP.is_set():
            got+=sp.read(4096)
    except Exception: pass
    finally:
        try: sp.close()
        except Exception: pass
    return _rtcm_frames(got), got.count(b"$G"), len(got)
def bt_ports():
    try:
        from serial.tools import list_ports
        return [(p.device,p.description or "",p.hwid or "") for p in list_ports.comports()]
    except Exception: return []
def _is_bt(desc,hwid): return "bluetooth" in f"{desc} {hwid}".lower() or "BTHENUM" in str(hwid).upper()
def autoport_try(why):
    """Finn porten som sender. Returnerer ny port (og lagrar han) eller None."""
    cur=str(CFG.get("serial_port") or "")
    if not CFG.get("auto_port",True) or REAL_PORT[0] is not None or cur.startswith("socket://") or STATE.get("simulated"): return None
    if time.time()-AUTOPORT["last_try"]<AUTOPORT_MIN_S: return None
    ports=bt_ports(); here={d.upper():(desc,hw) for d,desc,hw in ports}
    cinfo=here.get(cur.upper())
    if cinfo is not None and not _is_bt(*cinfo): return None        # kabel/USB: ikkje rør
    cand=[d for d,desc,hw in ports if _is_bt(desc,hw) and d.upper()!=cur.upper()]
    AUTOPORT["last_try"]=time.time()
    if not cand: return None
    AUTOPORT["scanning"]=True; update(autoport_scan=time.time())
    LOG.event(f"Automatisk portval: {why} – lyttar på {', '.join(cand)}")
    best=None
    try:
        for d in cand:
            r=_probe_port(d)
            if not r: continue
            frames,nmea,nb=r
            score=(frames*10+nmea) if motor_on() else (nmea*10+frames)
            if (frames>=2 or nmea>=2) and (best is None or score>best[1]): best=(d,score,frames,nmea)
    finally: AUTOPORT["scanning"]=False
    if not best:
        LOG.event("Automatisk portval: ingen Bluetooth-port sender data",err=True); return None
    d,_,frames,nmea=best
    desc=next((x for dd,x,_ in ports if dd==d),"")
    AUTOPORT["last"]={"fra":cur,"til":d,"tid":time.time(),"kvifor":why,"rtcm":frames,"nmea":nmea,"namn":desc}
    CFG["serial_port"]=d; save_cfg()
    update(serial_autoport=AUTOPORT["last"])
    LOG.event(f"Automatisk portval: bytte frå {cur or '–'} til {d} ({desc}) – {frames} RTCM-rammer, {nmea} NMEA-linjer")
    return d

def serial_loop():
    global serial_obj
    while not STOP.is_set():
        try:
            if not CFG["serial_port"]:
                if STATE.get("serial_connected"): update(serial_connected=False)
                time.sleep(1); continue
            try:
                import serial
            except ImportError:
                update(last_error="pyserial manglar. Køyr INSTALLER-WINDOWS.bat (Windows) eller start-snowman.sh (Linux).")
                time.sleep(3); continue
            # serial_for_url: vanleg port (COM3, /dev/ttyUSB0) eller simulator over TCP (socket://127.0.0.1:7777)
            # write_timeout: skriving til ein Bluetooth-port som har mista sambandet skal ikkje kunne henge for alltid
            # BERRE LESING: DTR/RTS av før opning, ingen flytkontroll – mottakaren får verken data eller styresignal frå SNOWMAN
            send=rtk_unicore()   # v1.6.160: berre i «unicore» kan porten skrive – og då berre RTCM-rammer (SendePort)
            sp=serial.serial_for_url(CFG["serial_port"], baudrate=int(CFG["baud"]), timeout=.2, do_not_open=True)
            if send:
                try: sp.write_timeout=0.5
                except Exception: pass
            for k in ("rtscts","xonxoff","dsrdtr","dtr","rts"):
                try: setattr(sp,k,False)
                except Exception: pass
            sp.open()
            # v1.6.217: større mottaksbuffer i Windows (standard 4 KB – feltloggen 10.12 viste 4070 byte i kø og NMEA med
            # feil sjekksum når tenesta låg etter). Påverkar berre lesinga; ingenting blir sendt til mottakaren.
            try: sp.set_buffer_size(rx_size=262144)
            except Exception: pass
            serial_obj=SendePort(sp) if send else LesePort(sp)
            update(serial_connected=True, port=CFG["serial_port"], baud=int(CFG["baud"]), last_error="", serial_readonly=not send)
            if send: STATE["rx_send"]=serial_obj.status()
            LOG.event(f"Mottakar tilkopla: {CFG['serial_port']} @ {CFG['baud']} – "
                      +("UM981 reknar RTK: SNOWMAN sender berre korreksjonane (RTCM med rett CRC)" if send else "berre lesing"))
            buf=b""; opened=(CFG["serial_port"],int(CFG["baud"]),send); bad_n=0; gnss_lost=False
            SERIAL_REOPEN.clear(); last_rx=time.time()
            # v1.6.126: 20.11 på Fjellsætra kom USB-kortet attende etter eit brot (COM3 forsvann i 13 s) og sende bytes,
            # men verken posisjon (GGA) eller rådata i 4 min – til føraren tok USB-kabelen ut og inn. Vakthunden over såg
            # bytes og trudde alt var i orden. No: kjem det bytes, men ingenting gyldig på SERIAL_JUNK s, blir porten opna på
            # nytt, og dei siste bytane blir skrivne i loggen (hex) så vi ser kva som kom.
            t_open=time.time(); last_good=t_open; junk=b""
            rover_t0=(MOTOR[0].stats.get("rover_time") or 0) if MOTOR[0] is not None else 0
            while not STOP.is_set() and serial_obj.is_open:
                if (CFG["serial_port"],int(CFG["baud"]),rtk_unicore())!=opened:   # endra i oppsettet (også RTK-valet): opne på nytt
                    LOG.event("Mottakaroppsett endra – opnar porten på nytt"); serial_obj.close()
                    update(serial_connected=False); serial_obj=None; break
                if SERIAL_REOPEN.is_set():   # LAGRE / KOPLE TIL, eller NTRIP får ikkje skrive til porten
                    SERIAL_REOPEN.clear(); LOG.event("Opnar mottakarporten på nytt (kople til på nytt)")
                    serial_obj.close(); update(serial_connected=False); serial_obj=None; break
                # Vakthund (v1.6.86): når mottakaren startar på nytt eller går utanfor rekkjevidd, døyr Bluetooth-sambandet
                # utan at Windows lukkar porten – då kjem det aldri meir data. Opne porten på nytt etter SERIAL_IDLE s stille.
                if time.time()-last_rx>SERIAL_IDLE:
                    LOG.event(f"Ingen data frå mottakaren på {SERIAL_IDLE:.0f} s – opnar porten på nytt",err=True)
                    STATE["serial_silent_run"]=STATE.get("serial_silent_run",0)+1
                    update(serial_reopens=STATE.get("serial_reopens",0)+1,serial_reopen_time=time.time())
                    update(serial_connected=False,last_error=f"Serial: ingen data frå mottakaren på {SERIAL_IDLE:.0f} s – koplar til på nytt "
                           "(mottakaren av, starta på nytt eller utanfor rekkjevidd?)")
                    try: serial_obj.close()
                    except Exception: pass
                    serial_obj=None; time.sleep(1)
                    if STATE.get("serial_silent_run",0)>=2: autoport_try(f"ingen data på {CFG['serial_port']}")
                    break
                # v1.6.208 (eigaren: «heng framleis etter»): les det som ligg klart med ein gong. read(4096) venta til
                # tidsgrensa (0,2 s) før han gav frå seg data, så posisjonane kom i klumpar og opptil 0,2 s seint.
                try: nw=serial_obj.in_waiting
                except Exception: nw=0
                b=serial_obj.read(min(nw,65536) if nw else 1)
                if b: last_rx=time.time(); STATE["serial_silent_run"]=0; junk=(junk+b)[-48:]
                if MOTOR[0] is not None and (MOTOR[0].stats.get("rover_time") or 0)>rover_t0:
                    rover_t0=MOTOR[0].stats["rover_time"]; last_good=time.time()   # gyldige RTCM-rådata frå mottakaren
                if time.time()-last_good>SERIAL_JUNK and time.time()-last_rx<2:
                    LOG.event(f"Mottakaren sender bytes, men ingen gyldig posisjon eller rådata på {SERIAL_JUNK:.0f} s – "
                              f"opnar porten på nytt. Siste bytes: {junk.hex(' ')}",err=True)
                    update(serial_reopens=STATE.get("serial_reopens",0)+1,serial_reopen_time=time.time(),serial_connected=False,
                           last_error=f"Serial: berre ugyldige data frå mottakaren på {SERIAL_JUNK:.0f} s – koplar til på nytt")
                    try: serial_obj.close()
                    except Exception: pass
                    serial_obj=None; time.sleep(1); break
                ga=time.time()-(STATE.get("gga_time") or time.time())
                if ga>5 and not gnss_lost:
                    gnss_lost=True; LOG.event(f"Mottakaren har slutta å sende posisjon (ingen GGA på {ga:.0f} s)",err=True)
                elif gnss_lost and ga<1:
                    gnss_lost=False; LOG.event("Posisjon frå mottakaren er tilbake")
                if b: opptak_write("R",b)
                if b and motor_on() and MOTOR[0] is not None:
                    b=MOTOR[0].rover_bytes(b,asynk=True)   # RTCM-rådata til RTK-motoren (eigen tråd frå v1.6.208 – RTKLIB
                                                           # skal aldri halde att posisjonane); teksten (NMEA) går vidare som før
                if b:
                    buf+=b
                    while b"\n" in buf:
                        raw,buf=buf.split(b"\n",1)
                        line=raw.decode("ascii","ignore").strip()
                        if line: LOG.raw(line)
                        if line.startswith("$"):
                            ok=nmea_check(line)
                            # Feil sjekksum = bitfeil i overføringa: linja blir forkasta (ingen feil høgd inn i snødjupna,
                            # ingen øydelagd GGA til casteren). Linjer utan sjekksum (nokre eldre mottakarar) blir godtekne og talde.
                            if ok is False:
                                update(nmea_bad=STATE.get("nmea_bad",0)+1); bad_n+=1
                                if time.time()-LOGRATE.get("cs",0)>60:
                                    LOGRATE["cs"]=time.time(); LOG.event(f"NMEA med feil sjekksum forkasta: {bad_n} sidan sist",err=True); bad_n=0
                                continue
                            if ok is None: update(nmea_nock=STATE.get("nmea_nock",0)+1)
                            last_good=time.time()
                        if line.startswith("$") and "GGA" in line:
                            STATE["rx_gga"]=line   # GGA frå mottakaren, uredigert – blir send slik til casteren (NTRIP)
                            gga_lag(line,serial_obj)
                            m=MOTOR[0] if motor_on() else None
                            if m is not None:
                                try: m.hdop=float(line.split(",")[8] or 0) or None
                                except Exception: pass
                            if rtk_unicore():
                                # v1.6.160: UM981 reknar RTK – posisjonen hans er hovudkjelda. RTKLIB (FIX) er reserve når
                                # UM981 ikkje har FIX. Kvaliteten, korreksjonsalderen og base-ID-en til UM981 blir lagra for seg.
                                g=_gga_pos(line); q=g[4] if g else 0
                                pp=line.split("*")[0].split(",")
                                STATE.update(rx_q=q,rx_q_t=time.time(),rx_corr_age=(pp[13] if len(pp)>13 else "") or None,
                                             rx_base_id=(pp[14].strip() if len(pp)>14 else "") or None)
                                ktrl_add("rx",line)
                                reserve=(q!=4 and m is not None and m.stats.get("last_stat")==1
                                         and time.time()-(m.stats.get("last_sol") or 0)<2)
                                if not reserve:
                                    if STATE.get("rtk_src")=="snowman_reserve" and q==4: LOG.event("UM981 har FIX att – posisjonen kjem frå UM981")
                                    update(rtk_src="mottakar"); parse_gga(line)
                            # I SNOWMAN-modus er posisjonen frå RTK-motoren; GGA frå mottakaren blir berre brukt når motoren
                            # ikkje har hatt løysing på 3 s (kart og status held fram, men utan RTK frå mottakaren).
                            elif m is None or not m.stats.get("last_sol") or time.time()-m.stats["last_sol"]>3:
                                update(rtk_src="mottakar"); parse_gga(line)
                        elif line.startswith("$") and line[3:6]=="GST": parse_gst(line)   # v1.6.157: nøyaktigheit frå mottakaren
                        elif line.startswith("$") or line.startswith("#INSPVAXA"): HEL.feed(line)   # hellingsmålar i antenna/IMU, om ho har
                        elif line and line.isprintable(): update(rx_text=line[:120],rx_time=time.time())   # svar på kommandoar o.l. (t.d. «<OK»)
                else: time.sleep(.02)
            update(serial_connected=False)   # løkka slutta (port lukka/endra) – aldri «TILKOPLA» utan open port
        except Exception as e:
            why=serial_explain(e,CFG.get("serial_port"))
            update(serial_connected=False,last_error=f"Serial: {e}"+(f" – {why}" if why else ""))
            # same feil kvart 2. sekund skal ikkje fylle feltloggen: skriv han når han endrar seg, elles kvart 5. min
            msg=str(e)
            if msg!=LOGRATE.get("serr_msg") or time.time()-LOGRATE.get("serr",0)>300:
                LOGRATE["serr_msg"]=msg; LOGRATE["serr"]=time.time()
                LOG.event(f"Mottakar-feil: {e}{'' if isinstance(e,OSError) else where(e)}"+(f" – {why}" if why else ""),err=True)
            try:
                if serial_obj: serial_obj.close()
            except: pass
            serial_obj=None; time.sleep(2)
            low=msg.lower()
            if any(k in low for k in ("finnes ikke","finst ikkje","does not exist","could not open port","filenotfound","cannot find")):
                autoport_try(f"{CFG.get('serial_port')} finst ikkje")

def rtk_hint(st):
    """Kvifor manglar RTK FIX? Kort vurdering på norsk (detaljane står i 🔍 FEILSØK RTK). SNOWMAN sender aldri noko til
    mottakaren: RTK blir rekna i SNOWMAN, eller mottakaren hentar korreksjonane sjølv."""
    fix=st.get("fix") or ""
    if fix=="RTK FIX" or fix=="SIMULERT": return ""
    if rtk_mode()=="mottakar_sjolv":
        if not st.get("serial_connected"): return "Mottakaren er ikkje tilkopla – sjå «Feil»."
        if fix=="RTK FLOAT": return "Mottakaren reknar seg fram mot FIX – vent 1–3 min med fri sikt."
        return (f"Mottakaren står i {fix or 'ukjend'}: han hentar korreksjonane sjølv, og dei kjem ikkje fram. Sjekk på mottakaren "
                "(t.d. Zenith: 192.168.10.1): RTK Data Source = GSM/GPRS (SIM-kort, caster, mountpoint, konto) eller UHF (radio frå basen), "
                "og Status Info › Datalink Status. SNOWMAN sender aldri noko til mottakaren.")
    if rtk_unicore():   # v1.6.160: UM981 reknar RTK sjølv, SNOWMAN sender korreksjonane
        if not st.get("serial_connected"): return "Mottakaren er ikkje tilkopla – sjå «Feil»."
        if not st.get("ntrip_connected"): return "UM981 reknar RTK: ventar på korreksjonar frå NTRIP."
        rs=st.get("rx_send") or {}
        if rs.get("errors") and rs.get("err"): return f"UM981 reknar RTK: får ikkje sendt korreksjonane til kortet ({rs['err']})."
        if not rs.get("frames"): return "UM981 reknar RTK: ingen korreksjonar sendt til kortet endå."
        if st.get("rtk_src")=="snowman_reserve": return "UM981 har ikkje FIX – posisjonen kjem frå RTKLIB i SNOWMAN (reserve)."
        if not st.get("rx_corr_age"): return ("UM981 får korreksjonane, men brukar dei ikkje (tomt korreksjonsfelt i GGA). "
                                              "Sjå at kortet står i MODE ROVER, og 🔍 FEILSØK RTK.")
        if fix=="RTK FLOAT": return "UM981 reknar seg fram mot FIX – vent med fri sikt."
        return f"UM981 reknar RTK: status {fix or 'ukjend'}. Vent med fri sikt."
    if rtk_snowman():   # RTK blir rekna i SNOWMAN – sjå 🔍 FEILSØK RTK for alle stega
        m=st.get("motor") or {}
        if not m: return "RTK i SNOWMAN: motoren startar ("+str(st.get("rtk_motor") or "…")+")."
        if not m.get("rover_obs"): return ("RTK i SNOWMAN: mottakaren sender ikkje rådata (RTCM 3 MSM/1004/1012 eller u-blox UBX RAWX) – berre GGA. "
                                           "Slå på rådata-utgang på mottakaren, på same port som SNOWMAN les.")
        td=m.get("tdiff")
        if td is not None and abs(td)>30: return f"RTK i SNOWMAN: basen og mottakaren har {td:.0f} s ulik tid – basedataa blir ikkje brukte. Sjå 🔍 FEILSØK RTK."
        if not m.get("base_obs"): return "RTK i SNOWMAN: ingen basedata frå NTRIP endå."
        if m.get("eph",0)<4 and not m.get("eph_file"): return ("RTK i SNOWMAN: manglar satellittbaner. Slå på baner (RTCM 1019/1020/1042/1046 "
                                                               "eller UBX RXM-SFRBX) i rådata frå mottakaren, eller bruk eit mountpoint som sender dei.")
        return f"RTK i SNOWMAN: motoren reknar ({m.get('last_name')}, ratio {m.get('last_ratio')}). Vent med fri sikt."
    return ""

def ntrip_key():
    """Innstillingane som avgjer NTRIP-sambandet – endrar dei seg, blir det kopla opp på nytt med ein gong."""
    return tuple(str(CFG.get(k) or "") for k in ("caster","caster_port","mountpoint","username","password","ntrip_version"))

def ntrip_loop():
    """Hentar korreksjonar frå casteren til RTK-motoren i SNOWMAN (i «unicore» også til UM981), og sender GGA frå mottakaren
    uredigert til casteren.
    Vakthund (v1.6.41): kjem det ingen data på CFG["ntrip_timeout"] sekund, blir sambandet kopla opp på nytt
    (mobilnettet kan «henge» utan at sambandet blir lukka – då ville SNOWMAN elles vente i det uendelege)."""
    global ntrip_sock
    last_rtcm_log=0
    while not STOP.is_set():
        stream=None
        try:
            if not (CFG["caster"] and CFG["mountpoint"]) or rtk_mode()=="mottakar_sjolv":
                # «Mottakaren hentar korreksjonane sjølv»: SNOWMAN koplar ikkje til casteren (same konto kan ikkje vere
                # innlogga to stader samstundes)
                if STATE.get("ntrip_connected"): update(ntrip_connected=False)
                time.sleep(1); continue
            gga=STATE.get("rx_gga") or STATE.get("last_gga") or None   # uredigert GGA frå mottakaren
            stream=NK.open_stream(CFG["caster"],CFG["caster_port"],CFG["mountpoint"],CFG["username"],CFG["password"],
                                  str(CFG.get("ntrip_version") or "auto"),VERSION,gga)
            ntrip_sock=stream; RTCM.reset()
            update(ntrip_connected=True,ntrip_proto=stream.proto,ntrip_wait=0,caster=CFG["caster"],mountpoint=CFG["mountpoint"],last_error="")
            LOG.event(f"NTRIP tilkopla ({stream.proto}): {CFG['caster']} / {CFG['mountpoint']}")
            nkey=lambda:(CFG["caster"],CFG["caster_port"],CFG["mountpoint"],CFG["username"],CFG["password"],CFG.get("ntrip_version")); opened=nkey()
            last_data=time.time(); last_gga_sent=0
            while not STOP.is_set():
                if nkey()!=opened: raise ConnectionError("NTRIP-oppsettet er endra – koplar til på nytt")
                if rtk_mode()=="mottakar_sjolv": raise ConnectionError("Mottakaren hentar korreksjonane sjølv – NTRIP i SNOWMAN er kopla frå")
                now=time.time()
                gga=STATE.get("rx_gga") or STATE.get("last_gga","")   # uredigert GGA frå mottakaren til casteren
                if gga and now-last_gga_sent>=float(CFG["gga_interval"]):
                    stream.send_gga(gga); last_gga_sent=now
                data=stream.read(4096)
                if not data:
                    wait=now-last_data; tmo=max(5.0,float(CFG.get("ntrip_timeout") or 20))
                    update(ntrip_wait=round(wait),rtcm=RTCM.status(STATE.get("lat"),STATE.get("lon"),STATE["bytes_rtcm"]))
                    if wait>tmo: raise ConnectionError(f"Ingen korreksjonar på {wait:.0f} s – koplar til på nytt")
                    continue
                last_data=now
                opptak_write("B",data)
                clean=RTCM.feed(data)   # berre heile RTCM-rammer med rett CRC – til RTK-motoren (og i «unicore» til UM981)
                if clean and rtk_unicore(): send_to_receiver(clean)   # v1.6.160: først til UM981, så til kontrollmotoren
                if clean and motor_on() and MOTOR[0] is not None:
                    MOTOR[0].base_feed(clean)
                if now-last_rtcm_log>=60 and RTCM.frames:
                    st=RTCM.status(STATE.get("lat"),STATE.get("lon"),STATE["bytes_rtcm"]); last_rtcm_log=now
                    LOG.event(f"RTCM: {st['frames']} rammer, {st['crcErr']} CRC-feil, typar {','.join(st['types'])}, base {st['station']} {st.get('baseKm','?')} km – {st['verdict']}")
                update(bytes_rtcm=STATE["bytes_rtcm"]+len(data),ntrip_wait=0,rtcm=RTCM.status(STATE.get("lat"),STATE.get("lon"),STATE["bytes_rtcm"]+len(data)))
        except Exception as e:
            update(ntrip_connected=False,last_error=f"NTRIP: {e}")
            LOG.event(f"NTRIP-feil: {e}{'' if isinstance(e,(OSError,NK.NtripError)) else where(e)}",err=True)
            if stream: stream.close()
            ntrip_sock=None
            # v1.6.156: feil passord → vent 90 s, så SNOWMAN ikkje sperrar seg ute sjølv (SNOWMAN Base sperrar etter
            # 10 feil på 10 min). Ventinga sluttar med ein gong NTRIP-innstillingane blir endra (rett passord lagra).
            code=e.code if isinstance(e,NK.NtripError) else None
            wait=90 if code=="auth" else 10 if code=="mount" else 3
            key=ntrip_key(); t0=time.time()
            while time.time()-t0<wait and not STOP.is_set() and ntrip_key()==key:
                time.sleep(0.5)

# v1.6.129: framdrift for terrenganalyse (opplasting og lesing av store filer) – førarskjermen spør kvart sekund
TPROG={"active":False}
def tprog(phase=None,done=0,total=0,**kw):
    if phase is None: TPROG.clear(); TPROG["active"]=False; return
    if not TPROG.get("active"): TPROG.pop("finished",None); TPROG.pop("result",None)
    if TPROG.get("phase")!=phase: TPROG.update(phase_t0=time.time())
    TPROG.update(active=True,phase=phase,done=int(done),total=int(total),t=time.time(),**kw)
def tprog_cb(phase):
    """Framdrift frå punktsky.py: progress(gjort, totalt, ny_fase=None)."""
    def cb(done,total,new_phase=None):
        tprog(new_phase or (TPROG.get("phase") if new_phase is None and TPROG.get("phase") else phase),done,total,file=TPROG.get("file",""))
    return cb
TERR_EXT=(".tif",".tiff",".dtm",".las",".laz",".xyz",".csv",".txt",".pxy")
def tprog_done(name,r):
    """v1.6.130: resultatet blir verande i tenesta til førarskjermen har vist det – også om føraren gjekk ut av
    Terreng-fana, lukka innstillingane eller lasta sida på nytt medan analysen gjekk."""
    TPROG.clear(); TPROG.update(active=False,finished=True,file=name,result=r,t=time.time())
def terr_hints():
    """v1.6.131: kjende stader for å finne UTM-sona til ei fil utan koordinatsystem: maskina no / sist kjende posisjon,
    og midten av kvart terrenglag i biblioteket. Før vart berre GNSS-posisjonen no brukt, så same fila som gjekk
    gjennom på Fjellsætra, vart avvist heime («Fila manglar koordinatsystem», 20.11)."""
    out=[]
    try:
        a,b,_=stad()
        if a is not None: out.append((a,b))
    except Exception: pass
    try:
        for m in (TERR.listing() if T.AVAILABLE else []):
            out.append(tuple(T.utm_inverse(m["x0"]+m["nx"]*m["dx"]/2,m["y0"]-m["ny"]*m["dy"]/2,m["zone"])))
    except Exception: pass
    return out
def terr_path_job(p,hint):
    try:
        r=TERR.analyse(p,p.name,hint=hint,progress=tprog_cb("Les punkta"),keep_source=True)
    except Exception as e:
        r={"ok":False,"errors":[str(e)],"warnings":[],"info":{}}
    LOG.event(f"Terrenganalyse ferdig: {p.name} – {'OK' if r.get('ok') or r.get('big') else 'feil: '+'; '.join(r.get('errors') or [])[:200]}")
    tprog_done(p.name,r)

class API(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def headers_ok(self, code=200, typ="application/json"):
        self.send_response(code); self.send_header("Content-Type",typ)
        if typ.startswith("text/html") or typ=="application/json":
            self.send_header("Cache-Control","no-cache")   # ny versjon blir alltid vist etter oppdatering
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Access-Control-Allow-Headers","Content-Type")
        self.send_header("Access-Control-Allow-Methods","GET,POST,OPTIONS"); self.end_headers()
    def do_OPTIONS(self): self.headers_ok(204)
    def origin_ok(self):
        """Endringar (POST) blir berre godtekne frå SNOWMAN sine eigne sider på denne PC-en.
        Utan dette kunne ei anna nettside i nettlesaren på PC-en endre t.d. caster medan passordet står lagra,
        slik at innlogginga vart send til ein annan server. Førespurnader utan Origin (ikkje frå nettlesar) er OK."""
        o=self.headers.get("Origin")
        if not o: return True
        try:
            u=urllib.parse.urlparse(o); port=self.server.server_address[1]
            return u.scheme=="http" and u.hostname in ("127.0.0.1","localhost","::1") and (u.port or 80)==port
        except Exception: return False
    def do_GET(self):
        u=urllib.parse.urlparse(self.path)
        if u.path=="/api/opptak":   # status for opptak av rådata
            self.headers_ok(); self.wfile.write(json.dumps(opptak_status()).encode()); return
        if u.path=="/api/opptak.zip":   # last ned siste opptak (rådata + status, utan passord)
            try:
                data,name=opptak_zip()
                self.send_response(200); self.send_header("Content-Type","application/zip")
                self.send_header("Content-Disposition",f'attachment; filename="{name}"'); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if u.path=="/api/status":
            st=dict(STATE); gt=st.get("gga_time"); st["gga_age"]=None if not gt else round(time.time()-gt,1)
            st["rtk_mode"]=rtk_mode()
            if MOTOR[0] is not None: st["motor"]=MOTOR[0].status()
            if isinstance(serial_obj,SendePort): st["rx_send"]=serial_obj.status()   # v1.6.160: alder rekna no
            ps=st.get("pos_sd"); st["pos_sd_age"]=None if not ps else round(time.time()-ps.get("t",0),1)
            try: st["rtk_hint"]=rtk_hint(st)
            except Exception: st["rtk_hint"]=""
            self.headers_ok(); self.wfile.write(json.dumps(st).encode()); return
        if u.path=="/":
            p=Path(__file__).with_name("driver.html")
            self.headers_ok(200,"text/html; charset=utf-8"); self.wfile.write(p.read_bytes()); return
        if u.path=="/api/terrain/progress":   # v1.6.129: framdrift for terrenganalysen
            self.headers_ok(); self.wfile.write(json.dumps(dict(TPROG,now=time.time())).encode()); return
        if u.path=="/api/terrain":
            self.headers_ok(); self.wfile.write(json.dumps({"available":T.AVAILABLE,"error":T.IMPORT_ERROR,
                "types":T.TYPES,"layers":TERR.listing() if T.AVAILABLE else [],
                "calibration":dict({k:CFG[k] for k in ("antZ","zOff","heightMode","calibrated","tiltMode","tiltFlipPitch","tiltFlipRoll")},heightOld=HEIGHT_OLD[0]),
                "tiltSentences":sorted(HEL.sentences)}).encode()); return
        if u.path=="/api/log":
            r=LOG.status(); r.update(ok=True,logs=LOG.listing(),always=bool(O.system_cfg().get("logAlways")))
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/log/events":   # hendingar og feil i ein logg (Innst. › System › Feltlogg › Hendingar)
            try: r={"ok":True,"events":LOG.events_of(urllib.parse.parse_qs(u.query)["name"][0])}
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/log/download-day":   # alle loggane frå éin dag i éi zip
            try:
                day=urllib.parse.parse_qs(u.query)["day"][0]; data=LOG.zip_day(day)
                self.send_response(200); self.send_header("Content-Type","application/zip")
                self.send_header("Content-Disposition",f'attachment; filename="snowman-loggar-{day}.zip"'); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if u.path=="/api/log/download":   # zip med begge filene i ein logg
            try:
                name=urllib.parse.parse_qs(u.query)["name"][0]; data=LOG.zip(name)
                self.send_response(200); self.send_header("Content-Type","application/zip")
                self.send_header("Content-Disposition",f'attachment; filename="{name}.zip"'); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if u.path=="/api/window":   # kiosk/vanleg: styrt av oppstartsprogrammet om det køyrer
            try: st=json.loads((DATA/"launcher.json").read_text())
            except Exception: st={}
            self.headers_ok(); self.wfile.write(json.dumps({"launcher":bool(st.get("browser")),"mode":st.get("mode","window"),"system":system_cfg()}).encode()); return
        if u.path=="/api/config":   # NTRIP/GNSS-oppsettet: noverande verdiar til skjemaet (passordet blir aldri sendt)
            c={k:CFG.get(k,"") for k in ("serial_port","baud","caster","caster_port","mountpoint","username","rtk_mode","ntrip_version","ntrip_timeout")}
            c["rtk_mode"]=rtk_mode()
            c["password"]="***" if CFG.get("password") else ""
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"config":c,"simulert":REAL_PORT[0] is not None}).encode()); return
        if u.path=="/api/ntrip/sourcetable":   # lista over mountpoints på casteren (HENT MOUNTPOINTS på NTRIP-sida)
            q=urllib.parse.parse_qs(u.query)
            caster=(q.get("caster",[""])[0] or CFG["caster"]).strip(); port=q.get("port",[""])[0] or CFG["caster_port"]
            same=caster==CFG["caster"]   # brukarnamn/passord blir berre sende til casteren dei er lagra for
            try:
                if not caster: raise ValueError("Skriv inn caster først")
                r=NK.fetch_sourcetable(caster,int(port),CFG["username"] if same else "",CFG["password"] if same else "",VERSION,STATE.get("lat"),STATE.get("lon"))
                r["ok"]=True
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/ports":   # seriellportar på PC-en (USB, Bluetooth …) med skildring
            try:
                from serial.tools import list_ports
                r=[{"port":p.device,"desc":p.description or "","hwid":p.hwid or ""} for p in sorted(list_ports.comports(),key=lambda p:p.device)]
            except Exception: r=[]
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"ports":r}).encode()); return
        if u.path=="/api/oppdatering":   # v1.6.216: er det ein ny godkjend versjon? (føraren vel sjølv HENT NO)
            VARSEL.fra_office(getattr(KONTOR,"snowdeep_stabil",None))
            r=VARSEL.status() if MODUS[0]!="kontor" else {"ok":True,"ny":False,"kanal":"office"}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/tilbake-info":   # v1.6.193: kva «Gå tilbake» går til, og kva oppdateringskanal maskina følgjer
            import start_snowman as SS
            git=(Path(__file__).resolve().parent.parent.parent/".git").exists()
            r={"ok":True,"forrige":SS.forrige_versjon(),"reserve":SS.TILBAKE_VER,"kanal":"git" if git else SS.kanal()}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/ui-config":
            d,_=read_json_safe(UI_CFG)   # v1.6.193: øydelagd fil → reservekopien
            self.headers_ok(); self.wfile.write(json.dumps(d or {}).encode()); return
        if u.path=="/api/control":
            r=KON.listing(CFG,STATE); r.update(ok=True,simTruth=sim_truth(),fix=STATE.get("fix"),depth=STATE.get("depth"),
                raw=(STATE.get("depth_detail") or {}).get("raw"),depth_status=STATE.get("depth_status"),zOff=CFG["zOff"],calibrated=CFG["calibrated"])
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path in ("/api/fuel","/api/report","/api/report/days"):
            try:
                if FUEL is None: raise RuntimeError("Drivstoff og rapport krev numpy: "+TRA_ERR)
                q=urllib.parse.parse_qs(u.query); date=q.get("date",[None])[0]
                if u.path=="/api/fuel": r={"ok":True,"fuel":FUEL.computed(),"summary":FUEL.summary()}
                elif u.path=="/api/report/days": r={"ok":True,"days":FUEL.days()}
                else: r=FUEL.report(date,maps=q.get("maps",["0"])[0]=="1"); r["ok"]=True
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/report/export":
            r={"ok":True,**report_cfg(),**EXPORT}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/report/pdf":   # rapporten som PDF: samandrag, kart, trasear, økter og drivstoff
            try:
                import pdfrapport as PR
                date=urllib.parse.parse_qs(u.query).get("date",[None])[0]
                try: uc=(lambda d:d.get("cfg",d))(json.loads(UI_CFG.read_text("utf-8")))
                except Exception: uc={}
                rep=FUEL.pdf_report(date); data=PR.build(rep,uc.get("mname",""),uc.get("bounds")); name="snowman-rapport-"+rep["date"]+".pdf"
                self.send_response(200); self.send_header("Content-Type","application/pdf")
                self.send_header("Content-Disposition",f'attachment; filename="{name}"'); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(500); self.wfile.write(json.dumps({"ok":False,"error":f"PDF: {e}{where(e)}"}).encode())
            return
        if u.path=="/api/report/csv":   # rapporten som CSV (Excel)
            try:
                date=urllib.parse.parse_qs(u.query).get("date",[None])[0]
                data=FUEL.report_csv(date).encode("utf-8"); name="snowman-rapport-"+(date or time.strftime("%Y-%m-%d"))+".csv"
                self.send_response(200); self.send_header("Content-Type","text/csv; charset=utf-8")
                self.send_header("Content-Disposition",f'attachment; filename="{name}"'); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if u.path.startswith("/api/kontormodus/k/"): return kontor_proxy(self,u)
        if u.path=="/api/kontormodus/kart":   # v1.6.138: maskinene og delte målingar til kartet i kontormodus
            q=urllib.parse.parse_qs(u.query)
            try:
                r={"ok":True,"maskiner":kontor_lokal("/api/v1/maskiner",timeout=5).get("maskiner",[])}
                if q.get("maalingar"):
                    m=kontor_lokal("/api/v1/maalingar?etter="+str(int(q.get("etter",["0"])[0]))+"&maks=20000",timeout=15)
                    r.update(maalingar=[[x["lat"],x["lon"],x["djupne"],x["t"]] for x in m.get("maalingar",[])],siste=m.get("siste"))
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/kontormodus":   # v1.6.138: status i kontormodus (pakke og maskiner frå SNOWMAN Office)
            r={"ok":True,"modus":MODUS[0]}
            if MODUS[0]=="kontor":
                try:
                    r["pakke"]=kontor_lokal("/api/v1/anleggspakke").get("pakke")
                    r["maskiner"]=kontor_lokal("/api/v1/maskiner").get("maskiner",[])
                    if "oppdatering" in u.query:   # v1.6.140: varsel om ny versjon (Office og kartet)
                        st=kontor_lokal("/api/status"); r["oppdatering"]=dict(st.get("oppdatering") or {},kontor=st.get("versjon"))
                    r["kontakt"]=True
                except Exception as e: r.update(kontakt=False,feil=str(e))
                r["lag"]=[{"id":m["id"],"name":m["name"],"active":m.get("active")} for m in (TERR.listing() if T.AVAILABLE else [])]
                r["tal"]={"trasear":len(TRA.listing()) if TRA else 0,"hindringar":len(OBJ.listing()) if OBJ else 0,
                          "kontrollpunkt":len(KON.data.get("points",[]))}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/kontor":   # v1.6.137: kopling til SNOWMAN Office (passordet blir aldri sendt)
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,**KONTOR.status(CFG),"pass":"***" if CFG.get("kontor_pass") else ""}).encode()); return
        if u.path=="/api/objekt":
            r={"ok":True,"styrt":kontor_styrt(),"objekt":OBJ.listing(),"types":{k:{"name":v[0],"radius":v[1],"sym":v[2]} for k,v in TR.OBJ_TYPES.items()}} if OBJ else {"ok":False,"error":TRA_ERR}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/surface/cells":   # v1.6.110: lagra snøoverflate rundt maskina (snøflata i 3D)
            q=urllib.parse.parse_qs(u.query); test=bool(STATE.get("simulated"))
            try:
                f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null") else d
                r={"ok":True,"test":test,"cells":SURF.cells_near(f("lat"),f("lon"),min(f("half",150.0),200.0),test=test,
                                                                  max_age_h=f("maxh",24.0*SF.KEEP_DAYS))}
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path in ("/api/surface/area","/api/surface/summary"):   # v1.6.192: tidlegare spor i kartet og på Flate-knappen
            q=urllib.parse.parse_qs(u.query); test=bool(STATE.get("simulated"))
            try:
                f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null") else d
                if u.path.endswith("area"):
                    # v1.6.217: fra/til = «Siste trakking» (berre den siste trakkinga, ikkje alt som er køyrt etterpå)
                    r=SURF.area(f("s"),f("w"),f("n"),f("e"),test=test,max_age_h=min(f("maxh",24.0),24.0*SF.KEEP_DAYS),
                                fra=f("fra"),til=f("til"))
                else:
                    r=SURF.summary([3,5,10,15,24,48,72],test=test,before=f("before")); l=r.get("last")
                    if l and T.AVAILABLE:
                        try: l["terrain"]=TERR.height(l["lat"],l["lon"]) is not None
                        except Exception: l["terrain"]=False
                r.update(ok=True,test=test)
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path in ("/api/surface/ahead","/api/surface/status"):   # estimat framfor maskina frå tidlegare snøoverflate
            q=urllib.parse.parse_qs(u.query); test=bool(STATE.get("simulated"))
            try:
                if u.path.endswith("status"): r=dict(SURF.stats(test),ok=True,test=test)
                else:
                    f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null") else d
                    r=SURF.ahead(f("lat"),f("lon"),f("hdg"),f("w",5.0),TERR.height,test=test,max_age_h=f("maxh",72.0))
                    r.update(ok=True,test=test)
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/weather":   # vêr og snøproduksjon (Vêr-knappen) – varsel frå MET, eller DEMO
            q=urllib.parse.parse_qs(u.query)
            f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null","undefined") else d
            try:
                demo=q.get("demo",["0"])[0]=="1"; lat,lon,psrc,palt,pname=wx_where(f("lat"),f("lon"),demo)
                if demo and lat is None: lat,lon,psrc=62.3905,6.5810,"demo"
                if lat is None or lon is None: r={"ok":False,"error":"Ingen posisjon: GNSS er av, og det finst korkje sist kjende posisjon eller terrengmodell. Vel ein stad (📍 Stad), kopla til GNSS eller legg inn ein terrengmodell."}
                else:
                    alt,src=wx_alt(lat,lon,palt if pname else f("alt"),chosen=bool(pname))
                    r=WX.forecast(lat,lon,alt,{"good":f("good"),"marg":f("marg"),"wind":f("wind")},demo=demo); r["altSrc"]=src; r["posSrc"]=psrc
                r["place"]=pname; r["placeLat"]=lat; r["placeLon"]=lon
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/weather/obs":   # «MÅLT NO» i Vêr: siste målingar frå næraste vêrstasjonar (MET Frost), eller DEMO
            q=urllib.parse.parse_qs(u.query)
            f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null","undefined") else d
            try:
                FROST.cid=(CFG.get("frost_client_id") or "").strip() or FR.CLIENT_ID
                demo=q.get("demo",["0"])[0]=="1"; lat,lon,psrc,palt,pname=wx_where(f("lat"),f("lon"),demo)
                if demo and lat is None: lat,lon=62.3905,6.5810
                if lat is None or lon is None: r={"ok":False,"error":"Ingen posisjon (GNSS av, ingen terrengmodell, ingen vald stad).","stations":[]}
                else:
                    alt,_src=wx_alt(lat,lon,palt if pname else f("alt"),chosen=bool(pname))
                    fixed=re.sub(r"[^A-Za-z0-9,]","",CFG.get("frost_stations") or "") or None
                    r=FROST.observations(lat,lon,alt,fixed,demo=demo); r["alt"]=None if alt is None else round(alt)
                    for st in r.get("stations",[]):   # våttemperatur der stasjonen måler luftfukt
                        if st.get("temp") is not None and st.get("rh") is not None: st["tw"]=round(VER.wetbulb(st["temp"],st["rh"]),1)
            except Exception as e: r={"ok":False,"error":str(e),"stations":[]}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/snowmap":   # Vêr › Snøkart: ESTIMAT av snøendring i den gjeldande terrengmodellen
            q=urllib.parse.parse_qs(u.query)
            try: r=snowmap_response(q)
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/nettest":   # Vêr › Test samband: MET og Frost, med forklaring på norsk
            try:
                import nett
                r=dict(nett.test(WX.ua,(CFG.get("frost_client_id") or "").strip() or FR.CLIENT_ID),ok=True)
                lat,lon,psrc,_a,pname=wx_where(); r["pos"]={"lat":lat,"lon":lon,"src":pname or psrc}
                LOG.event("Samband-test: "+", ".join(f"{t['name']} {'OK' if t['ok'] else 'FEIL'}" for t in r["tests"]))
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/terrain/centre":   # midten av den gjeldande terrengmodellen (når GNSS manglar)
            c=terrain_centre() if T.AVAILABLE else None
            ms=sorted((m for m in TERR.listing() if m.get("active") and m.get("type")=="barmark"),key=lambda m:-m["priority"]) if T.AVAILABLE else []
            r={"ok":True,"lat":c[0],"lon":c[1],"name":ms[0]["name"]} if c else {"ok":False}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/ver/stad":   # Vêr › Stad: vald stad, lagra stader, terrengmodellar og staden til maskina
            w=wx_places(); a,b,c=stad()
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,**w,"terreng":wx_terrain_places(),"auto":{"lat":a,"lon":b,"src":c}},ensure_ascii=False).encode()); return
        if u.path=="/api/ver/stadsok":   # Vêr › Stad: søk i stadnamn (Kartverket) – krev nett
            q=urllib.parse.parse_qs(u.query)
            try: r=wx_search(q.get("q",[""])[0])
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r,ensure_ascii=False).encode()); return
        if u.path=="/api/opningstid":   # AI › Opningstider
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"cfg":OPEN.cfg,"upcoming":OPEN.upcoming(days=21)}).encode()); return
        if u.path=="/api/ai/eksport":   # opplæringspakke til ein framtidig sentral SNOWMAN-AI (berre lokal nedlasting)
            try:
                import zipfile, io, hashlib
                test=bool(STATE.get("simulated")); J=ai_journal(test)
                site=AIPROF.d["sites"]; sid=hashlib.sha256(json.dumps(sorted(site)).encode()).hexdigest()[:12] if site else "ukjend"
                buf=io.BytesIO()
                with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
                    z.writestr("LES-MEG.txt","SNOWMAN – opplæringspakke for lokal AI (anonymisert).\nInneheld læringsloggen (hendingar per prepareringsdøgn, utan posisjonar, trasénamn og talt tekst), "
                               "områdeprofilen utan namn og koordinatar, og statistikk. Ingen førarnamn, ingen lyd, ingen rå GNSS-spor.\n"
                               "Pakka blir IKKJE sendt automatisk. Ho er laga for ein framtidig sentral SNOWMAN-AI, og skal berre delast etter avtale med anlegget.\n")
                    anon=lambda e: {k:(v.split("|")[0] if k=="day" and isinstance(v,str) else v) for k,v in e.items() if k not in ("text","cells","trase")}|({"textLen":len(e.get("text",""))} if "text" in e else {})|({"cellCount":len(e["cells"])} if "cells" in e else {})
                    z.writestr("laering.jsonl","\n".join(json.dumps(anon(e),ensure_ascii=False) for e in J.ev))
                    z.writestr("profil.json",json.dumps({"site":sid,"test":test,"version":VERSION,
                        "profiles":[{k:v for k,v in p_.items() if k not in ("name","lat","lon","stations")} for p_ in site.values()]},ensure_ascii=False,indent=1))
                    names=[t["name"] for t in (TRA.listing() if TRA else [])]
                    def scrub(x):
                        for nm in names: x=x.replace(nm,"[trasé]")
                        return re.sub(r"«[^»]*»","«…»",x)
                    fd=[{k:(scrub(v) if isinstance(v,str) else v) for k,v in f_.items()} for f_ in AI.findings(J.ev)]
                    z.writestr("statistikk.json",json.dumps({"journal":J.stats(),"findings":fd},ensure_ascii=False,indent=1))
                data=buf.getvalue()
                self.send_response(200); self.send_header("Content-Type","application/zip")
                self.send_header("Content-Disposition",f'attachment; filename="snowman-ai-opplaering-{time.strftime("%Y%m%d")}{"-TEST" if test else ""}.zip"')
                self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.headers_ok(500); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if u.path=="/api/ai":   # AI-knappen: lokale preparéringsråd
            q=urllib.parse.parse_qs(u.query)
            try: r=ai_response(q)
            except Exception as e:
                import traceback; traceback.print_exc(); r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/history/coverage":   # trakka område i ein periode eller for éi økt (Historikk › TRAKKA OMRÅDE)
            q=urllib.parse.parse_qs(u.query); per=q.get("period",["day"])[0]; now=time.time()
            try:
                if TRA is None: raise RuntimeError("Trakka område krev numpy: "+TRA_ERR)
                ids=None; since=0
                if per=="session": ids={q.get("id",[""])[0]}
                elif per=="day": since=TR.prep_day_start()
                elif per=="all": since=0
                else: since=now-{"24h":1,"3d":3,"7d":7,"30d":30}.get(per,1)*86400
                r=TRA.coverage(since,None,ids,q.get("test",["0"])[0]=="1"); r["ok"]=True
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path in ("/api/trasear","/api/trasear/status"):
            try:
                if TRA is None: raise RuntimeError("Trasear krev numpy: "+TRA_ERR)
                if u.path=="/api/trasear": r={"ok":True,"styrt":kontor_styrt(),"styrt_txt":STYRT_TXT if kontor_styrt() else "","trasear":TRA.listing(),"levels":TR.LEVELS,"kinds":TR.KINDS,"dayStartHour":TR.DAY_START_HOUR}
                else:
                    q=urllib.parse.parse_qs(u.query)
                    since=TR.prep_day_start(date=q["date"][0]) if q.get("date") else (float(q["since"][0])/1000 if q.get("since") else None)
                    until=since+86400 if q.get("date") else None
                    r=TRA.status(since,until,with_map=q.get("map",["0"])[0]=="1"); r["ok"]=True
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/terrain/overview":   # v1.6.137: heile terrenglaget grovt i 3D (oversikt, ikkje under køyring)
            q=urllib.parse.parse_qs(u.query)
            try:
                if not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                ms=sorted((m for m in TERR.listing() if m.get("active") and m.get("type")=="barmark"),key=lambda m:-m["priority"])
                lid=q.get("id",[""])[0]; m=None
                if lid: m=next((x for x in TERR.listing() if x["id"]==lid),None)
                elif "lat" in q:   # laget under maskina
                    hh=TERR.height(float(q["lat"][0]),float(q["lon"][0]))
                    if hh: m=next((x for x in ms if x["id"]==hh["layer"]),None)
                m=m or (ms[0] if ms else None)
                if not m: raise ValueError("Ingen aktive terrenglag")
                w,hgt=m["nx"]*m["dx"],m["ny"]*m["dy"]
                lat,lon=T.utm_inverse(m["x0"]+w/2,m["y0"]-hgt/2,m["zone"])
                half=min(3000.0,max(w,hgt)/2+10)
                step=next((s_ for s_ in (1,2,3,4,5,6,8,10,15,20) if 2*half/s_<=620),20)   # maks ca. 620 × 620 punkt
                step=max(step,float(m["res"]))
                P=TERR.patch(lat,lon,half,step)
                if P is None: raise ValueError("Ingen data")
                r={"ok":True,"id":m["id"],"name":m["name"],"lat0":P["lat0"],"lon0":P["lon0"],"half":P["half"],"step":P["step"],
                   "n":P["n"],"layers":P["layers"],"res":m["res"],"h":base64.b64encode(P["h"].astype("<f4").tobytes()).decode()}
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/terrain/patch":   # terrengutsnitt rundt maskina til 3D-visinga
            q=urllib.parse.parse_qs(u.query)
            try:
                half=min(400.0,max(20.0,float(q.get("half",["150"])[0]))); step=min(5.0,max(0.5,float(q.get("step",["1"])[0])))
                P=TERR.patch(float(q["lat"][0]),float(q["lon"][0]),half,step) if T.AVAILABLE else None
                r={"ok":False} if P is None else {"ok":True,"lat0":P["lat0"],"lon0":P["lon0"],"half":P["half"],"step":P["step"],"n":P["n"],
                   "layers":P["layers"],"h":base64.b64encode(P["h"].astype("<f4").tobytes()).decode()}
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/profil":   # v1.6.157: profil frå sida – lengdesnitt og tverrsnitt gjennom maskina
            mp=STATE.get("mplan") or {}; test=bool(STATE.get("simulated"))
            try:
                if not T.AVAILABLE or mp.get("lat") is None or time.time()-mp.get("t",0)>5: r={"ok":False,"error":"Ingen posisjon"}
                else:
                    # v1.6.181: rekna éin gong per ny posisjon (førarskjermen spør kvart 0,3 s) – sjå PROFIL_MEM
                    k=(mp.get("t"),test,TERR.gen)
                    if PROFIL_MEM.get("k")!=k:
                        PROFIL_MEM.update(k=k,pr=SK_.profil(TERR,lambda la,lo:SURF.at(la,lo,TERR.height,test=test),mp["lat"],mp["lon"],
                                                            mp.get("hdg"),mp.get("surface"),mp.get("g")))
                    pr=PROFIL_MEM["pr"]
                    # v1.6.174: alder og fart, så førarskjermen kan flytte profilet jamt mellom oppdateringane
                    r={"ok":pr is not None,"profil":pr,"depth":STATE.get("depth"),"test":test,
                       "age":round(time.time()-mp.get("t",0),2),"spd":float(STATE.get("speed") or 0.0),
                       "bladeX":float(ui_cfg().get("bladeX") or BLADE_X_STD),"bladeXstd":not ui_cfg().get("bladeX"),
                       "error":None if pr else "Manglar kurs eller terrengmodell"}
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/terrain/height":
            q=urllib.parse.parse_qs(u.query)
            try: r=TERR.height(float(q["lat"][0]),float(q["lon"][0]))
            except Exception as e: r={"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/hud/stream":   # HUD-straum (Server-Sent Events): ny melding med éin gong ny posisjon kjem
            self.send_response(200); self.send_header("Content-Type","text/event-stream")
            self.send_header("Cache-Control","no-cache"); self.send_header("Access-Control-Allow-Origin","*"); self.end_headers()
            try: self.connection.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)   # send kvar melding med éin gong (ingen Nagle-venting)
            except OSError: pass
            try:
                while not STOP.is_set():
                    self.wfile.write(b"data: "+json.dumps(hud_state()).encode()+b"\n\n"); self.wfile.flush()
                    with HUD_TICK: HUD_TICK.wait(1.0)   # ny GNSS-posisjon (5 Hz), elles kvart sekund
            except (BrokenPipeError,ConnectionResetError,OSError): pass
            return
        if u.path=="/api/hud":
            self.headers_ok(); self.wfile.write(json.dumps(hud_state()).encode()); return
        if u.path=="/leiar":   # driftsleiar-vising (mobil): berre lesing
            self.headers_ok(200,"text/html; charset=utf-8"); self.wfile.write((HERE/"leiar.html").read_bytes()); return
        if u.path=="/api/leiar":
            try: r=leiar_state()
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r,ensure_ascii=False).encode()); return
        if u.path=="/api/leiar/dag":
            try: r=leiar_dag(urllib.parse.parse_qs(u.query).get("date",[None])[0])
            except Exception as e: r={"ok":False,"error":str(e)}
            self.headers_ok(); self.wfile.write(json.dumps(r,ensure_ascii=False).encode()); return
        if u.path=="/api/info":
            self.headers_ok(); self.wfile.write(json.dumps({"lan_ip":lan_ip(),"hud_lan":HUDLAN["srv"] is not None,
                "hud_port":HUD_PORT,"hud_url":f"http://{lan_ip()}:{HUD_PORT}/hud","leiar_url":f"http://{lan_ip()}:{HUD_PORT}/leiar"}).encode()); return
        if u.path=="/hud":
            p=Path(__file__).with_name("hud.html")
            self.headers_ok(200,"text/html; charset=utf-8"); self.wfile.write(p.read_bytes()); return
        if u.path=="/tastatur.js":   # tastatur på skjermen (alle sider)
            self.headers_ok(200,"application/javascript"); self.wfile.write((HERE/"tastatur.js").read_bytes()); return
        if u.path=="/feilsok":   # RTK-feilsøkar (Innst. › GNSS › FEILSØK RTK)
            self.headers_ok(200,"text/html; charset=utf-8"); self.wfile.write(Path(__file__).with_name("feilsok.html").read_bytes()); return
        if u.path=="/api/rtksjekk":   # alle stega frå port til RTK FIX – utan passord/brukarnamn
            try:
                import rtksjekk as RS
                try:
                    from serial.tools import list_ports
                    ports=[{"port":p.device,"desc":p.description or ""} for p in list_ports.comports()]
                except Exception: ports=[]
                st=dict(STATE); st["rtk_mode"]=rtk_mode()
                if MOTOR[0] is not None: st["motor"]=MOTOR[0].status()
                if isinstance(serial_obj,SendePort): st["rx_send"]=serial_obj.status()
                net=None if st.get("ntrip_connected") else RS.net_check(str(CFG.get("caster") or ""),CFG.get("caster_port") or 2101)
                cfg={k:CFG.get(k) for k in ("serial_port","baud","caster","caster_port","mountpoint")}
                r=RS.check(st,cfg,ports,net); r["report"]=RS.report(r,"v"+VERSION); r["ok_api"]=True
            except Exception as e: r={"ok_api":False,"error":f"{e}{where(e)}"}
            self.headers_ok(); self.wfile.write(json.dumps(r,ensure_ascii=False).encode()); return
        if u.path=="/ntrip":
            p=Path(__file__).with_name("ntrip.html")
            self.headers_ok(200,"text/html; charset=utf-8"); self.wfile.write(p.read_bytes()); return
        m=re.fullmatch(r"/vendor/vaersymbol/([a-z_]{3,40})\.svg",u.path)
        if m and (HERE/"vendor"/"vaersymbol"/(m.group(1)+".svg")).is_file():   # vêrsymbol frå MET (MIT), til vêr-overlayet
            self.headers_ok(200,"image/svg+xml"); self.wfile.write((HERE/"vendor"/"vaersymbol"/(m.group(1)+".svg")).read_bytes()); return
        if u.path.startswith("/vendor/") and u.path[8:] in VENDOR:
            self.headers_ok(200,VENDOR[u.path[8:]]); self.wfile.write((HERE/"vendor"/u.path[8:]).read_bytes()); return
        m=re.fullmatch(r"/ortho/([0-9a-f\-]{10,40})/(\d{1,2})/(\d{1,8})/(\d{1,8})\.webp",u.path)
        if m:   # v1.6.219: fliser frå fargelaget – berre ferdige filer, ingen utrekning
            f=ORTO.flis(m[1],m[2],m[3],m[4])
            if f:
                self.send_response(200); self.send_header("Content-Type","image/webp")
                self.send_header("Cache-Control","max-age=604800"); self.end_headers()
                self.wfile.write(f.read_bytes()); return
            self.send_response(404); self.send_header("Cache-Control","max-age=3600"); self.end_headers(); return
        if u.path=="/api/ortho":   # v1.6.219: fargelaga og importen som går
            st=ORTO.status()
            r={"ok":OF.AVAILABLE,"error":OF.IMPORT_ERROR or None,"layers":ORTO.listing(),"job":st}
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        m=re.fullmatch(r"/tiles/(\d{1,2})/(\d{1,8})/(\d{1,8})",u.path)
        if m:  # lokale kartfliser for offline drift: data/tiles/{z}/{x}/{y}.png|.jpg
            for ext,typ in ((".png","image/png"),(".jpg","image/jpeg"),(".jpeg","image/jpeg"),(".webp","image/webp")):
                f=DATA/"tiles"/m[1]/m[2]/(m[3]+ext)
                if f.exists():
                    self.send_response(200); self.send_header("Content-Type",typ)
                    self.send_header("Cache-Control","max-age=86400"); self.end_headers()
                    self.wfile.write(f.read_bytes()); return
            self.send_response(404); self.end_headers(); return
        if u.path=="/api/sessions":
            out=[]
            for f in sorted(SESS.glob("*.json")):
                try:
                    d=json.loads(f.read_text("utf-8")); pts=d.get("points",[])
                    out.append({k:d.get(k) for k in ("id","date","start","end","durationMs","demo","distance","machine","width")}|{"n":len(pts)})
                except Exception: pass
            self.headers_ok(); self.wfile.write(json.dumps(out).encode()); return
        if u.path=="/api/session":
            sid=urllib.parse.parse_qs(u.query).get("id",[""])[0]
            f=SESS/f"{safe_id(sid)}.json"
            if sid and f.exists(): self.headers_ok(); self.wfile.write(f.read_bytes()); return
        self.headers_ok(404); self.wfile.write(b'{"error":"not found"}')
    def do_POST(self):
        global CFG
        if not self.origin_ok():
            LOG.event(f"Avvist endring frå framand nettside: {self.headers.get('Origin')} {self.path}",err=True)
            self.headers_ok(403); self.wfile.write(json.dumps({"ok":False,"error":"Endringar er berre tillatne frå SNOWMAN sjølv"}).encode()); return
        n=int(self.headers.get("Content-Length","0"))
        u=urllib.parse.urlparse(self.path)
        if u.path in ("/api/terrain/analyse","/api/terrain/analyse_path") and TPROG.get("active"):
            self.headers_ok(409); self.wfile.write(json.dumps({"ok":False,"errors":[f"Ein annan terrenganalyse går alt ({TPROG.get('file','')}). "
                "Vent til ho er ferdig."],"warnings":[],"info":{}}).encode()); return
        if u.path=="/api/terrain/progress/clear":   # førarskjermen har vist resultatet
            if not TPROG.get("active"): tprog()
            self.headers_ok(); self.wfile.write(b'{"ok":true}'); return
        if u.path=="/api/ortho/analyse":   # v1.6.219: opplasta fargefil – straumd til disk, ventar på import
            name=urllib.parse.parse_qs(u.query).get("file",["opplasting.tif"])[0]
            tmp=DATA/"upload"; tmp.mkdir(parents=True,exist_ok=True)
            for k,v in list(ORTO_VENT.items()):   # rydd opplastingar som aldri vart importerte (over 1 time)
                if time.time()-v["t"]>3600:
                    try: Path(v["fil"]).unlink()
                    except Exception: pass
                    ORTO_VENT.pop(k,None)
            tok=uuid4hex(); f=tmp/("orto_"+tok+Path(name).suffix.lower())
            try:
                left=n
                with open(f,"wb") as out:
                    while left>0:
                        b=self.rfile.read(min(1<<20,left))
                        if not b: break
                        out.write(b); left-=len(b)
                r=OF.analyse(f); r["info"]["fil"]=name
                if r["ok"]: ORTO_VENT[tok]={"fil":str(f),"namn":name,"t":time.time()}; r["token"]=tok
                else: f.unlink()
            except Exception as e:
                r={"ok":False,"errors":[str(e)],"warnings":[],"info":{}}
                try: f.unlink()
                except Exception: pass
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if u.path=="/api/terrain/analyse":  # filopplasting blir straumd til disk
            name=urllib.parse.parse_qs(u.query).get("file",["opplasting"])[0]
            tmp=DATA/"upload"; tmp.mkdir(parents=True,exist_ok=True)
            f=tmp/(uuid4hex()+Path(name).suffix.lower())
            try:
                left=n; tprog("Tek imot fila",0,n,file=name); last=0
                with open(f,"wb") as out:
                    while left>0:
                        b=self.rfile.read(min(1<<20,left))
                        if not b: break
                        out.write(b); left-=len(b)
                        if time.time()-last>0.5: tprog("Tek imot fila",n-left,n,file=name); last=time.time()
                if not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                tprog("Les punkta",0,n,file=name)
                r=TERR.analyse(f,name,hint=terr_hints(),progress=tprog_cb("Les punkta"))
            except Exception as e:
                r={"ok":False,"errors":[str(e)],"warnings":[],"info":{}}
            finally:
                try: f.unlink()
                except Exception: pass
            tprog_done(name,r)
            try: self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception: pass   # sida er lukka – resultatet ligg i TPROG til ho spør
            return
        if u.path=="/api/terrain/analyse_path":   # v1.6.129: les fila der ho ligg på PC-en – ingen kopi, aldri sletta
            r=None
            try:
                d=json.loads(self.rfile.read(n) or b"{}")
                p=Path(str(d.get("path","")).strip().strip('"').strip("'"))
                if not str(p) or not p.is_file(): raise ValueError(f"Fann inga fil på «{p}». Sjekk stien (t.d. D:\\Mappe\\fil.pxy).")
                if p.suffix.lower() not in TERR_EXT: raise ValueError(f"Filtypen {p.suffix or '(ingen)'} blir ikkje godteken her.")
                if not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                LOG.event(f"Terrenganalyse frå sti: {p} ({p.stat().st_size/1e9:.2f} GB)")
                tprog("Les punkta",0,p.stat().st_size,file=p.name)
                # v1.6.130: analysen går i bakgrunnen i tenesta – førarskjermen kan gå ut av Terreng, lukke innstillingane
                # eller lastast på nytt utan at analysen stoppar
                threading.Thread(target=terr_path_job,args=(p,terr_hints()),daemon=True).start()
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"job":True,"file":p.name}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"errors":[str(e)],"warnings":[],"info":{}}).encode())
            return
        body=self.rfile.read(n)
        if self.path=="/api/opptak":   # start opptak av rådata: {"sek": 300}
            try:
                d=json.loads(body or b"{}"); r=opptak_start(d.get("sek",300))
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/config":
            try:
                d=json.loads(body or b"{}"); before=dict(CFG)
                for k in CFG:
                    if k in d and not (k=="password" and re.fullmatch(r"\*{3,}|•{3,}",str(d[k]))): CFG[k]=d[k]
                log_changes("NTRIP/mottakar",before,CFG,("serial_port","baud","caster","caster_port","mountpoint","username","password",
                            "ntrip_version","ntrip_timeout","gga_interval","rtk_mode"))
                save_cfg(); update(last_error="")
                if "serial_port" in d: SERIAL_REOPEN.set()   # LAGRE / KOPLE TIL: kople alltid til mottakaren på nytt
                if motor_on(): motor_start()
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"config":{**CFG,"password":"***" if CFG["password"] else ""}}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/session":
            try:
                d=json.loads(body or b"{}"); sid=safe_id(d.get("id",""))
                if not sid: raise ValueError("manglar id")
                SESS.mkdir(parents=True,exist_ok=True)
                tmp=SESS/f"{sid}.tmp"; tmp.write_text(json.dumps(d),"utf-8"); tmp.replace(SESS/f"{sid}.json")
                if d.get("final"): threading.Thread(target=export_now,daemon=True).start()   # prep stoppa: lagre rapporten no
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/report/export":   # innstillingar for automatisk lagring, og «lagre no»
            try:
                d=json.loads(body or b"{}")
                if "on" in d: O.save_system(reportExport=bool(d["on"]))
                if d.get("dir") is not None:
                    p=str(d["dir"]).strip()
                    if p:
                        Path(p).expanduser().mkdir(parents=True,exist_ok=True)
                        p=str(Path(p).expanduser())
                    O.save_system(reportDir=p)
                if d.get("now") or "dir" in d or d.get("on"): export_now()
                r={"ok":True,**report_cfg(),**EXPORT}
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":"Kunne ikkje bruke mappa: "+str(e)}).encode())
            return
        if self.path=="/api/kontor/forslag":   # v1.6.136: forslag frå føraren til kontoret (trasé, merknad), med posisjon
            try:
                d=json.loads(body or b"{}"); tekst=str(d.get("tekst") or "").strip()[:500]
                if not tekst: raise ValueError("Skriv kva forslaget gjeld.")
                if not CFG.get("kontor_on"): raise ValueError("Slå på koplinga til SNOWMAN Office først.")
                typ=d.get("type") if d.get("type") in ("trase","merknad","anna") else "merknad"
                f={"type":"anna" if typ=="trase" else typ,"tekst":("Trasé: " if typ=="trase" and not tekst.lower().startswith("tras") else "")+tekst}
                if STATE.get("lat") is not None and not STATE.get("simulated"): f.update(lat=STATE["lat"],lon=STATE["lon"])
                ok=KONTOR.forslag(CFG,f); LOG.event(f"Førar: forslag til kontoret – {'sendt' if ok else 'i kø'}")
                r={"ok":True,"sendt":ok,**KONTOR.status(CFG)}
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path.startswith("/api/kontormodus/k/"): return kontor_proxy(self,urllib.parse.urlparse(self.path),body or b"{}")
        if self.path=="/api/kontormodus/publiser":   # v1.6.138: «Publiser til maskinene» (berre kontormodus)
            try:
                if MODUS[0]!="kontor": raise ValueError("Publisering er berre for kontormodus (SNOWMAN Office).")
                d=json.loads(body or b"{}")
                r=kontor_publiser(d.get("merknad",""),bool(d.get("terreng",True)))
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"pakke":r.get("pakke")}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path in ("/api/kontor/ta-i-bruk","/api/kontor/terreng","/api/kontor/angre","/api/kontor/slett"):
            # v1.6.154: ny anleggspakke blir teken i bruk, angra eller sletta av føraren – berre når prepareringa er stoppa
            try:
                kva=self.path.rsplit("/",1)[1]
                kontor_prep_stopp({"angre":"Anleggspakka blir ikkje angra","slett":"Anleggspakka blir ikkje sletta"}.get(kva,"Ny anleggspakke blir ikkje teken i bruk"))
                inst=(lambda m,b: TERR.install_from_package(m,b)) if T.AVAILABLE else None
                if kva in ("ta-i-bruk","terreng"): r=KONTOR.ta_i_bruk(kontor_apply,inst,KK_FILER)
                elif kva=="angre": r=KONTOR.angre(kontor_restore,(lambda f,t: TERR.restore_office(f,t)) if T.AVAILABLE else None,KK_FILER)
                else: r=KONTOR.slett(kontor_restore,(lambda t: TERR.remove_office(t)) if T.AVAILABLE else None,KK_FILER)
                LOG.event("Førar: "+r["melding"]); kontor_meld()
                self.headers_ok(); self.wfile.write(json.dumps({**r,**KONTOR.status(CFG),"ok":True}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e),**KONTOR.status(CFG)}).encode())
            return
        if self.path in ("/api/kontor/config","/api/kontor/hent"):   # v1.6.137: kopling til SNOWMAN Office
            try:
                d=json.loads(body or b"{}")
                if self.path.endswith("config"):
                    before=dict(CFG)
                    for k in ("kontor_on","kontor_host","kontor_port","kontor_user","kontor_pass","kontor_maskinnamn",
                              "kontor_host_ute","kontor_port_ute","kontor_sanntid"):
                        if k not in d: continue
                        v=d[k]
                        if k=="kontor_pass" and re.fullmatch(r"\*{3,}|•{3,}",str(v)): continue
                        if k in ("kontor_on","kontor_sanntid"): v=bool(v)
                        elif k in ("kontor_port","kontor_port_ute"):
                            v=int(v or (8790 if k=="kontor_port" else 8791))
                            if not 1<=v<=65535: raise ValueError("Ugyldig port.")
                        else: v=str(v).strip()[:120]
                        CFG[k]=v
                    log_changes("SNOWMAN Office",before,CFG,("kontor_on","kontor_host","kontor_port","kontor_maskinnamn",
                                "kontor_host_ute","kontor_port_ute","kontor_sanntid"))
                    if before.get("kontor_user")!=CFG["kontor_user"] or before.get("kontor_pass")!=CFG["kontor_pass"]:
                        LOG.event("Innstilling endra (SNOWMAN Office): innlogging endra")
                    save_cfg(); r={"ok":True}
                else:
                    if not CFG.get("kontor_on"): raise KK.Feil("Slå på koplinga til SNOWMAN Office først.")
                    r=KONTOR.fetch(CFG,kontor_apply,force=bool(d.get("force")))   # v1.6.154: lastar ned – føraren tek i bruk
                r.update({**KONTOR.status(CFG),"ok":True,"pass":"***" if CFG.get("kontor_pass") else ""})
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e),**KONTOR.status(CFG)}).encode())
            return
        if self.path in ("/api/objekt/save","/api/objekt/delete"):
            try:
                if OBJ is None: raise RuntimeError("Hindringar krev numpy: "+TRA_ERR)
                d=json.loads(body or b"{}")
                if self.path.endswith("save") and not d.get("id") and not d.get("laga_av"):   # v1.6.153: kven la ho inn
                    d["laga_av"]="Office" if MODUS[0]=="kontor" else ((CFG.get("kontor_maskinnamn") or "").strip() or socket.gethostname())
                if kontor_styrt():   # v1.6.136: ny hindring lokalt med éin gong + forslag; hindringar frå kontoret er låste
                    old=OBJ.get(d.get("id")) if d.get("id") else None
                    if old and not old.get("lokal"):
                        raise ValueError("Hindringa kjem frå kontoret og kan berre endrast eller slettast på kontorsida. Send eit forslag om ho er feil.")
                    if self.path.endswith("save"): d["lokal"]=True
                r={"ok":True,"objekt":OBJ.save(d)} if self.path.endswith("save") else (OBJ.delete(d["id"]) or {"ok":True})
                if kontor_styrt() and self.path.endswith("save") and not d.get("id"):
                    o=r["objekt"]; tn=TR.OBJ_TYPES.get(o["type"],("Hindring",))[0]
                    r["sendt"]=KONTOR.forslag(CFG,{"type":"hindring","lat":o["lat"],"lon":o["lng"],"id":o["id"],
                        "objekt":{k:o.get(k) for k in ("type","name","radius","note")},
                        "tekst":f"Ny hindring: {o['name']} ({tn}, radius {o['radius']} m)"+(f" – {o['note']}" if o.get("note") else "")})
                    LOG.event(f"Førar: ny lokal hindring «{o['name']}» – {'sendt til kontoret' if r['sendt'] else 'i kø til kontoret'}")
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path in ("/api/fuel/add","/api/fuel/delete"):
            try:
                if FUEL is None: raise RuntimeError("Drivstoff krev numpy: "+TRA_ERR)
                d=json.loads(body or b"{}")
                if self.path=="/api/fuel/add":
                    r={"ok":True,"fill":FUEL.add(d)}; LOG.event(f"Førar: drivstoff registrert – {d.get('litres')} l, timeteljar {d.get('hours') or '-'}")
                else: FUEL.delete(d["id"]); r={"ok":True}
                r.update(fuel=FUEL.computed(),summary=FUEL.summary())
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path.startswith("/api/trasear/"):
            try:
                if TRA is None: raise RuntimeError("Trasear krev numpy: "+TRA_ERR)
                d=json.loads(body or b"{}"); a=self.path[13:]
                if a in ("save","delete") and kontor_styrt(): raise ValueError(STYRT_TXT)
                if a=="save": r={"ok":True,"trase":TRA.save(d)}
                elif a=="delete": TRA.delete(d["id"]); r={"ok":True}
                elif a=="from-terrain":   # yttergrensa til eit terrenglag – blir ikkje lagra før føraren har sett på ho
                    if not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                    m=TERR.layers.get(d.get("layer"))
                    if not m: raise ValueError("Fann ikkje terrenglaget.")
                    poly=TR.outline_from_layer(TERR._grid(m["id"]),m,T.utm_inverse,float(d.get("tol",2.0)))
                    r={"ok":True,"poly":poly,"area":round(TR.poly_area_m2(poly)),"name":m["name"]}
                else: raise ValueError("Ukjend trasé-handling")
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path.startswith("/api/control/"):
            try:
                d=json.loads(body or b"{}"); a=self.path[13:]
                if a=="check":
                    c=KON.add_check(STATE,CFG,d.get("known"),d.get("note",""),sim_truth()); r={"ok":True,"check":c}
                    LOG.event(f"Førar: kontrollmåling – kjend {c.get('known')} m, SNOWMAN rå {c.get('raw')} m, avvik "
                              f"{None if c.get('raw') is None else round(c['raw']-float(c['known']),3)} m ({c.get('layerName') or '-'})")
                elif a=="check/delete": KON.delete_check(d["id"]); r={"ok":True}
                elif a in ("point","point/delete") and kontor_styrt(): raise ValueError(STYRT_TXT)
                elif a=="point": r={"ok":True,"point":KON.add_point(d.get("name"),d.get("E"),d.get("N"),d.get("zone",32),d.get("h"))}
                elif a=="point/delete": KON.delete_point(d["id"]); r={"ok":True}
                elif a=="apply-offset":
                    z,m=KON.apply_offset(CFG); save_cfg(); r={"ok":True,"zOff":z,"change":m}
                    LOG.event(f"Førar: høgdekorreksjon justert til {z} m (endring {m} m) frå kontrollmålingar")
                else: raise ValueError("Ukjend kontroll-handling")
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path.startswith("/api/ortho/"):   # v1.6.219: terrengfargar (dronefoto/ortofoto)
            try:
                d=json.loads(body or b"{}"); a=self.path[len("/api/ortho/"):]
                if not OF.AVAILABLE: raise RuntimeError(OF.IMPORT_ERROR)
                if a=="analyse_path":
                    p=Path(str(d.get("path","")).strip().strip('"').strip("'"))
                    if not str(p) or not p.is_file(): raise ValueError(f"Fann inga fil på «{p}». Sjekk stien.")
                    if p.suffix.lower() not in (".tif",".tiff"): raise ValueError("Fargelag må vere GeoTIFF (.tif/.tiff).")
                    r=OF.analyse(p); r["path"]=str(p)
                elif a=="import":
                    dN=max(-50.0,min(50.0,float(d.get("dN") or 0))); dE=max(-50.0,min(50.0,float(d.get("dE") or 0)))
                    namn=" ".join(str(d.get("name","")).split())[:60]
                    if d.get("token"):
                        v=ORTO_VENT.pop(d["token"],None)
                        if not v: raise ValueError("Opplastinga er for gammal – analyser fila på nytt.")
                        lid=ORTO.start(v["fil"],namn or Path(v["namn"]).stem,dN,dE,slett_kjelde=True,kjeldenamn=v["namn"])
                    else:
                        p=Path(str(d.get("path","")).strip().strip('"').strip("'"))
                        if not p.is_file(): raise ValueError(f"Fann inga fil på «{p}».")
                        lid=ORTO.start(p,namn or p.stem,dN,dE)
                    r={"ok":True,"id":lid}
                elif a=="update":
                    nm=d.get("name")
                    if nm is not None:
                        nm=" ".join(str(nm).split())[:60]
                        if not nm: raise ValueError("Namnet kan ikkje vere tomt")
                    r={"ok":True,"layer":ORTO.update(d["id"],namn=nm,aktiv=d.get("active"))}
                    LOG.event(f"Fargelag {d['id']}: "+", ".join(f"{k}={v}" for k,v in (("namn",nm),("aktiv",d.get("active"))) if v is not None))
                elif a=="delete":
                    ORTO.delete(d["id"]); r={"ok":True}
                elif a=="avbryt":
                    r={"ok":ORTO.avbryt()}
                elif a=="rydd":
                    ORTO.rydd_feil(); r={"ok":True}
                else: raise ValueError("Ukjend handling")
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"errors":[str(e)],"error":str(e),"warnings":[],"info":{}}).encode())
            return
        if self.path=="/api/terrain/crop":   # utsnitt av ei stor fil (Kartverket DTM1 o.l.)
            try:
                if not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                d=json.loads(body or b"{}")
                r=TERR.crop(d.get("bigToken"),d["lat"],d["lon"],d.get("half",2000))
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"errors":[str(e)],"warnings":[],"info":{}}).encode())
            return
        if self.path in ("/api/terrain/import","/api/terrain/update","/api/terrain/delete","/api/calibration","/api/terrain/degrove"):
            try:
                d=json.loads(body or b"{}")
                if self.path=="/api/calibration":
                    before=dict(CFG); ks=("antZ","zOff","calibrated","tiltMode","tiltFlipPitch","tiltFlipRoll")   # høgdeval finst ikkje lenger: alltid geoide
                    for k in ks:
                        if k in d: CFG[k]=d[k]
                    log_changes("kalibrering",before,CFG,ks)
                    if d.get("calibrated"): HEIGHT_OLD[0]=None   # ny kalibrering lagra med geoide
                    save_cfg(); r={"ok":True}
                elif not T.AVAILABLE: raise RuntimeError(T.IMPORT_ERROR)
                elif self.path=="/api/terrain/import":
                    r={"ok":True,"layer":TERR.import_pending(d.get("token"),d.get("name","").strip(),d.get("type","barmark"),
                        d.get("priority"),d.get("replace") or None,d.get("source",""),bool(d.get("vdatumConfirmed")),
                        d.get("heights") if d.get("heights") in ("nn2000","ell") else None)}
                elif self.path=="/api/terrain/update":
                    nm=d.get("name")
                    if nm is not None:   # v1.6.127: nytt namn frå førarskjermen
                        nm=" ".join(str(nm).split())[:60]
                        if not nm: raise ValueError("Namnet kan ikkje vere tomt")
                        old=TERR.layers.get(d["id"],{}).get("name")
                        if old!=nm: LOG.event(f"Terrenglag fekk nytt namn: «{old}» → «{nm}»")
                    r={"ok":True,"layer":TERR.update(d["id"],name=nm,active=d.get("active"),priority=d.get("priority"))}
                elif self.path=="/api/terrain/degrove":   # v1.6.134: fjern tre og bygg; v1.6.135: eigne område
                    lid=d["id"]; nm=TERR.layers.get(lid,{}).get("name"); KN={"fjern":"fjern tre her","jamn":"jamn ut heilt","vern":"vern"}
                    if d.get("undo"):
                        r={"ok":True,"layer":TERR.degrove_undo(lid)}
                        LOG.event(f"Terrenglag «{nm}»: jamninga er angra – originalen er tilbake")
                    else:
                        dg=TERR.layers[lid].get("degrove") or {}
                        areas=list(dg.get("areas",[])); what=[]
                        if d.get("add"):
                            a=d["add"]; k=a.get("kind"); poly=a.get("poly") or []
                            if k not in KN: raise ValueError("Ukjend type område")
                            if not (3<=len(poly)<=500): raise ValueError("Området må ha 3–500 hjørne")
                            poly=[[float(p[0]),float(p[1])] for p in poly]
                            areas.append({"id":uuid4hex()[:8],"kind":k,"poly":poly}); what.append("nytt område: "+KN[k])
                        if d.get("remove"):
                            k=next((x["kind"] for x in areas if x["id"]==d["remove"]),None)
                            areas=[x for x in areas if x["id"]!=d["remove"]]; what.append("sletta område: "+KN.get(k,"?"))
                        whole=d.get("whole")
                        if whole is not None: what.append("heile laget: "+("på" if whole else "av"))
                        t0=time.time(); m=TERR.degrove(lid,whole=whole,areas=areas); g=m.get("degrove")
                        if g: LOG.event(f"Terrenglag «{nm}»: {', '.join(what) or 'jamna ut'} – {g['frac']} % av rutene endra, "
                                        f"største endring {g['maxdiff']} m ({time.time()-t0:.1f} s)")
                        else: LOG.event(f"Terrenglag «{nm}»: {', '.join(what)} – ingen jamning att, originalen er tilbake")
                        r={"ok":True,"layer":m}
                else:
                    TERR.delete(d["id"]); r={"ok":True}
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/log/client":   # frå førarskjermen: JavaScript-feil, handlingar og skjerm/3D-info
            try:
                d=json.loads(body or b"{}"); kind=d.get("kind"); txt=str(d.get("text",""))[:600]
                if kind=="error":
                    n=LOGRATE.get("js_n",0) if time.time()-LOGRATE.get("js_t",0)<60 else 0
                    if n==0: LOGRATE["js_t"]=time.time()
                    LOGRATE["js_n"]=n+1
                    if n<20: LOG.event("Førarskjerm-feil: "+txt,err=True)   # maks 20 per minutt
                elif kind=="action": LOG.event("Førar: "+txt)
                elif kind=="info":
                    if txt!=STATE.get("client_info"):
                        update(client_info=txt)
                        if LOG.active(): LOG.event("Skjerm/3D: "+txt)
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/log":
            try:
                d=json.loads(body or b"{}"); a=d.get("action")
                if a=="start": start_log(f"SNOWMAN v{VERSION}, port {CFG['serial_port'] or '-'}, antZ {CFG['antZ']}, zOff {CFG['zOff']}, høgd via geoiden")
                elif a=="stop": LOG.stop()
                elif a=="delete": LOG.delete_all()
                if "always" in d: O.save_system(logAlways=bool(d["always"]))
                r=LOG.status(); r.update(ok=True,logs=LOG.listing(),always=bool(O.system_cfg().get("logAlways")))
                self.headers_ok(); self.wfile.write(json.dumps(r).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/window":   # «Vanleg skjerm» / «Kioskmodus»: oppstartsprogrammet byter vindauge
            try:
                m=json.loads(body or b"{}").get("mode")
                if m not in ("kiosk","window"): raise ValueError("Ukjend modus")
                if not (DATA/"launcher.json").exists(): raise ValueError("SNOWMAN er ikkje starta med oppstartsprogrammet")
                (DATA/"window-request.txt").write_text(m)
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/system":   # Innst. › System: kiosk ved oppstart (autostart kjem i steg 3)
            try:
                d=json.loads(body or b"{}"); msg=""
                if "kiosk" in d: O.save_system(kiosk=bool(d["kiosk"]))
                if "autostart" in d:
                    ok,msg=O.autostart_set(bool(d["autostart"]))
                    if not ok: raise ValueError(msg)
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"system":system_cfg(),"message":msg}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/ver/stad":   # Vêr › Stad: vel, lagre, slett eller tilbake til automatisk (maskina)
            try:
                w=wx_place_set(json.loads(body or b"{}"))
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,**w},ensure_ascii=False).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/opningstid":   # lagre opningstider (AI › Opningstider)
            try:
                before=json.dumps(OPEN.cfg,ensure_ascii=False); c=OPEN.save(json.loads(body or b"{}"))
                if json.dumps(c,ensure_ascii=False)!=before: LOG.event("Opningstider endra (AI)")
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"cfg":c,"upcoming":OPEN.upcoming(days=21)}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path in ("/api/ai/feedback","/api/ai/voice"):   # føraren: nyttig/ikkje nyttig, og talekommandoar (lokalt)
            try:
                d=json.loads(body or b"{}"); test=bool(STATE.get("simulated")) or bool(d.get("demo"))
                if AI is None: raise ValueError("Lokal AI er ikkje tilgjengeleg")
                if self.path.endswith("feedback"):
                    ai_journal(test).add("feedback",{"sec":str(d.get("sec"))[:8],"val":1 if d.get("val",0)>0 else -1})
                else:
                    ai_journal(test).add("voice",{"text":str(d.get("text",""))[:120],"intent":str(d.get("intent"))[:20],"ok":bool(d.get("ok"))})
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/ui-config":
            try:
                d=json.loads(body or b"{}")
                if not isinstance(d,dict) or len(body)>300000: raise ValueError("Ugyldige innstillingar")
                try:
                    old=json.loads(UI_CFG.read_text("utf-8")); oc=old.get("cfg",old); nc=d.get("cfg",d)
                    log_changes("førarskjerm",oc,nc,("mname","machine","blade","bladeN","tiller","tillerN","target","tol","bounds","northUp",
                                "detail3d","snow3d","snow3dMode","targetColors","estOn","bgOn","viewMode","demoD","antX","antY","antN","ant2X","ant2Y","bladeX","bigBtn","profilOn","surfMem","surfH","kbMode","teleOn","wxGood","wxMarg","wxWind","aiOpen","aiGunRate","voiceOn","voiceProactive"))
                except Exception: pass
                write_atomic(UI_CFG,json.dumps(d,ensure_ascii=False,indent=1),bak=True)
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/oppdatering/sjekk":   # v1.6.216: sjekk no (t.d. når prepareringa blir stoppa) – høgst kvart 10. min
            if MODUS[0]=="kontor":
                self.headers_ok(); self.wfile.write(b'{"ok":true,"ny":false}'); return
            VARSEL.fra_office(getattr(KONTOR,"snowdeep_stabil",None))
            r=VARSEL.sjekk()
            self.headers_ok(); self.wfile.write(json.dumps(r).encode()); return
        if self.path=="/api/update" and MODUS[0]=="kontor":   # v1.6.140: i kontormodus oppdaterer SNOWMAN Office begge
            try:
                d=kontor_lokal("/api/v1/oppdater",{},timeout=600)
                self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"output":d.get("tekst",""),"changed":bool(d.get("endra")),"version":VERSION,"kontor":True}).encode())
            except Exception as e:
                self.headers_ok(502); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/update":   # Innst. › System › Hent siste versjon (same som menyval 5)
            import io, contextlib, start_snowman as SS
            buf=io.StringIO(); old=VERSION
            with contextlib.redirect_stdout(buf): SS.oppdater()
            new=SS.version()
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"output":buf.getvalue().strip(),"changed":new!=old,"version":new}).encode()); return
        if self.path=="/api/tilbake":   # v1.6.157: Innst. › System › Gå tilbake til førre versjon (same som menyval 7)
            if MODUS[0]=="kontor":
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":"Ikkje i kontormodus"}).encode()); return
            import io, contextlib, start_snowman as SS
            buf=io.StringIO(); old=VERSION
            with contextlib.redirect_stdout(buf): SS.tilbake()
            new=SS.version(); LOG.event(f"Gå tilbake til førre versjon: v{old} → v{new}")
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"output":buf.getvalue().strip(),"changed":new!=old,"version":new}).encode()); return
        if self.path=="/api/restart":
            RESTART[0]=True; save_cfg()
            self.headers_ok(); self.wfile.write(b'{"ok":true}')
            threading.Thread(target=lambda:(time.sleep(0.5),SERVER[0] and SERVER[0].shutdown()),daemon=True).start(); return
        if self.path=="/api/surface/clear":   # gløym tidlegare snøoverflate (t.d. etter mykje nysnø)
            test=bool(STATE.get("simulated")); n=SURF.stats(test).get("cells",0); SURF.clear(test=test)
            LOG.event(f"Snøflateminne sletta ({n} ruter{' – test' if test else ''})")
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True,"cleared":n}).encode()); return
        if self.path=="/api/shutdown":   # «Avslutt SNOWMAN» frå førarskjermen (berre frå denne PC-en)
            save_cfg()
            self.headers_ok(); self.wfile.write(json.dumps({"ok":True}).encode())
            def stop():
                time.sleep(0.5)
                if SERVER[0]: SERVER[0].shutdown()
            threading.Thread(target=stop,daemon=True).start()
            return
        if self.path=="/api/hudlan":
            try:
                on=bool(json.loads(body or b"{}").get("enable")); err=set_hud_lan(on); CFG["hudLan"]=on and not err; save_cfg()
                self.headers_ok(); self.wfile.write(json.dumps({"ok":not err,"error":err,"hud_lan":HUDLAN["srv"] is not None,
                    "hud_url":f"http://{lan_ip()}:{HUD_PORT}/hud","leiar_url":f"http://{lan_ip()}:{HUD_PORT}/leiar","lan_ip":lan_ip()}).encode())
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/hud":
            try:
                d=json.loads(body or b"{}"); d["t"]=time.time(); HUD.clear(); HUD.update(d)
                with HUD_TICK: HUD_TICK.notify_all()   # demo/preparering frå førarskjermen: send til HUD med éin gong
                self.headers_ok(); self.wfile.write(b'{"ok":true}')
            except Exception as e:
                self.headers_ok(400); self.wfile.write(json.dumps({"ok":False,"error":str(e)}).encode())
            return
        if self.path=="/api/sessions/clear":
            for f in SESS.glob("*.json"): f.unlink()
            self.headers_ok(); self.wfile.write(b'{"ok":true}'); return
        self.headers_ok(404); self.wfile.write(b'{"error":"not found"}')

def uuid4hex():
    import uuid; return uuid.uuid4().hex

def safe_id(x): return re.sub(r"[^A-Za-z0-9_-]","",str(x))[:64]

# --- HUD på mobil/eiga eining: eigen, avgrensa port på lokalnettet. Berre HUD-sida og HUD-data – ingen styring. ---
HUD_PORT=8766
HUDLAN={"srv":None}
def lan_ip():
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(("10.255.255.255",1)); ip=s.getsockname()[0]; s.close(); return ip
    except Exception: return "127.0.0.1"

class HUDOnly(API):
    # Berre lesing: HUD, driftsleiar-visinga (/leiar) med dagsrapport og kart. Ingen innstillingar, ingen styring.
    OPEN=("/","/hud","/api/hud","/api/hud/stream","/vendor/snowman-icon.png","/leiar","/api/leiar","/api/leiar/dag",
          "/api/report/days","/api/report/pdf","/api/report/csv","/vendor/leaflet.js","/vendor/leaflet.css")
    def do_GET(self):
        u=urllib.parse.urlparse(self.path)
        if u.path in self.OPEN or re.fullmatch(r"/tiles/\d{1,2}/\d{1,8}/\d{1,8}",u.path):
            if u.path=="/": self.path="/hud"
            return API.do_GET(self)
        self.send_response(403); self.end_headers()
    def do_POST(self):
        self.send_response(403); self.end_headers()

class EigenPort(http.server.ThreadingHTTPServer):
    """På Windows let SO_REUSEADDR to program opne same port – då svarar tilfeldig det eine (v1.6.146: Snowdeep opna
    Office). Her får ein feil i staden når porten er oppteken."""
    allow_reuse_address = os.name != "nt"
    daemon_threads = True

def set_hud_lan(on):
    """Start/stopp HUD-porten. Returnerer feiltekst eller ''."""
    if on and HUDLAN["srv"] is None:
        try:
            srv=EigenPort(("0.0.0.0",HUD_PORT),HUDOnly)
        except OSError as e:
            return f"Kunne ikkje opne port {HUD_PORT}: {e}"
        HUDLAN["srv"]=srv; threading.Thread(target=srv.serve_forever,daemon=True).start()
        print(f"HUD på mobil (same nett): http://{lan_ip()}:{HUD_PORT}/hud")
    elif not on and HUDLAN["srv"] is not None:
        srv=HUDLAN["srv"]; HUDLAN["srv"]=None; threading.Thread(target=srv.shutdown,daemon=True).start()
    return ""

# --- Automatisk lagring av rapportar (Innst. › Rapport). Synkroniseringsprogram lastar opp når PC-en har nett. ---
EXPORT={"last":None,"error":"","files":[],"written":0}
def report_cfg():
    s=O.system_cfg()
    return {"on":s.get("reportExport",True),"dir":s.get("reportDir") or str(DS.default_report_dir())} if FUEL else {"on":False,"dir":""}
LASTPOS=DATA/"sist-posisjon.json"
WXPLACE=DATA/"ver-stad.json"   # Vêr › Stad: vald stad og lagra stader (høyrer til anlegget, ikkje i git)
def wx_places():
    try: d=json.loads(WXPLACE.read_text("utf-8"))
    except Exception: d={}
    return {"valt":d.get("valt"),"lagra":d.get("lagra") or []}
def wx_place_ok(p):
    """Rydd ein stad frå klienten: namn, lat, lon (innanfor rimelege grenser), valfri høgd og kjelde."""
    try:
        lat,lon=float(p["lat"]),float(p["lon"])
        if not (-90<=lat<=90 and -180<=lon<=180): return None
        alt=p.get("alt"); alt=None if alt in (None,"") else float(alt)
        if alt is not None and not (-500<=alt<=9000): alt=None
        name=re.sub(r"\s+"," ",str(p.get("name") or "")).strip()[:60] or f"{lat:.4f}, {lon:.4f}"
        return {"name":name,"lat":round(lat,5),"lon":round(lon,5),"alt":alt,"src":str(p.get("src") or "")[:40]}
    except Exception: return None
def wx_place_set(d):
    """Vel/lagre/slett stad for Vêr. d: {action: vel|auto|lagre|slett, place|name}."""
    w=wx_places(); a=d.get("action")
    if a=="auto": w["valt"]=None
    elif a=="slett":
        w["lagra"]=[x for x in w["lagra"] if x.get("name")!=d.get("name")]
        if w["valt"] and w["valt"].get("name")==d.get("name"): w["valt"]=None
    elif a in ("vel","lagre"):
        p=wx_place_ok(d.get("place") or {})
        if not p: raise ValueError("Ugyldig stad (treng namn, breidd og lengd).")
        w["lagra"]=[p]+[x for x in w["lagra"] if x.get("name")!=p["name"]][:19]   # nyaste først, høgst 20
        if a=="vel": w["valt"]=p
    else: raise ValueError("Ukjend handling")
    write_atomic(WXPLACE,json.dumps(w,ensure_ascii=False,indent=1))
    LOG.event("Vêr: stad "+(("valt «"+w["valt"]["name"]+"»") if w["valt"] else "automatisk (maskina)")+f" ({a})")
    return w
def wx_where(lat=None,lon=None,demo=False):
    """Staden for Vêr-overlayet: vald stad (Vêr › Stad) går føre maskina. Returnerer (lat, lon, kjelde, høgd|None, namn|None)."""
    v=None if demo else wx_places()["valt"]
    if v: return v["lat"],v["lon"],"vald stad",v.get("alt"),v["name"]
    a,b,c=stad(lat,lon)
    return a,b,c,None,None
def wx_alt(lat,lon,alt=None,chosen=False):
    """Høgd for Vêr: oppgitt → terrengmodellen → (berre for maskina) GNSS. Ein vald stad utanfor terrengmodellen
    får høgda frå MET sin eigen høgdemodell (None) – aldri GNSS-høgda til maskina som står ein annan stad."""
    if alt is not None: return alt,"oppgitt for staden"
    if chosen:
        try:
            h=TERR.height(lat,lon) if T.AVAILABLE else None
            if h: return h["h"],"terrengmodell «"+h["name"]+"»"
        except Exception: pass
        return None,"høgdemodellen til MET"
    return terrain_alt(lat,lon)
def wx_terrain_places():
    """Midten av kvart aktive barmark-lag i terrengbiblioteket – ferdige stader å velje i Vêr."""
    out=[]
    try:
        for m in (TERR.listing() if T.AVAILABLE else []):
            if m.get("active") and m.get("type")=="barmark":
                la,lo=T.utm_inverse(m["x0"]+m["nx"]*m["dx"]/2,m["y0"]-m["ny"]*m["dy"]/2,m["zone"])
                out.append({"name":m.get("name") or "terrengmodell","lat":round(la,5),"lon":round(lo,5),"src":"terrengmodell"})
    except Exception: pass
    return out
STADNAMN_URL="https://ws.geonorge.no/stedsnavn/v1/navn"
def wx_search(text):
    """Søk i stadnamn frå Kartverket (Sentralt stadnamnregister, CC BY 4.0). Krev nett."""
    import nett
    text=(text or "").strip()[:60]
    if len(text)<2: return {"ok":False,"error":"Skriv minst to bokstavar."}
    q=urllib.parse.urlencode({"sok":text,"fuzzy":"true","utkoordsys":"4258","treffPerSide":"12","side":"1"})
    req=urllib.request.Request(STADNAMN_URL+"?"+q,headers={"User-Agent":WX.ua,"Accept":"application/json"})
    try:
        with nett.urlopen(req,timeout=8) as r: js=json.loads(r.read().decode("utf-8"))
    except Exception as e:
        return {"ok":False,"error":"Stadnamnsøket krev nett. "+nett.explain(e)+" Utan nett: vel ein lagra stad, ein terrengmodell, midten av kartet eller skriv inn koordinatar.","detail":str(e)[:200]}
    out=[]
    for n in js.get("navn") or []:
        rp=n.get("representasjonspunkt") or {}
        if rp.get("nord") is None or rp.get("øst") is None: continue
        kom=", ".join(k.get("kommunenavn","") for k in (n.get("kommuner") or []) if k.get("kommunenavn"))
        nm=n.get("skrivemåte") or ((n.get("stedsnavn") or [{}])[0] or {}).get("skrivemåte") or text   # /navn eller /sted
        out.append({"name":nm,"lat":round(float(rp["nord"]),5),"lon":round(float(rp["øst"]),5),
                    "type":n.get("navneobjekttype") or "","kommune":kom,"src":"stadnamn"})
    return {"ok":True,"hits":out,"attr":"Stadnamn: Kartverket (CC BY 4.0)"}
def stad(lat=None,lon=None):
    """Staden Vêr, Frost, snøkart og AI gjeld for: oppgitt → GNSS → sist kjende GNSS-posisjon → midten av terrengmodellen.
    Returnerer (lat, lon, kjelde) – lat er None om ingenting finst."""
    if lat is not None and lon is not None: return lat,lon,"oppgitt"
    if STATE.get("lat") is not None and STATE.get("lon") is not None:
        try:
            if time.time()-getattr(stad,"_saved",0)>300:   # hugs posisjonen (høgst kvart 5. min)
                stad._saved=time.time(); write_atomic(LASTPOS,json.dumps({"lat":STATE["lat"],"lon":STATE["lon"],"t":int(time.time())}))
        except Exception: pass
        return STATE["lat"],STATE["lon"],"GNSS"
    try:
        d=json.loads(LASTPOS.read_text("utf-8")); return d["lat"],d["lon"],"sist kjende posisjon ("+time.strftime("%d.%m. kl. %H:%M",time.localtime(d["t"]))+")"
    except Exception: pass
    c=terrain_centre() if T.AVAILABLE else None
    if c: return c[0],c[1],"midten av terrengmodellen"
    return None,None,None
def terrain_alt(lat,lon,alt=None):
    """Høgda alle Vêr-funksjonane brukar: frå den gjeldande terrengmodellen (aktive barmark-lag), elles GNSS."""
    if alt is not None: return alt,"oppgitt"
    try:
        h=TERR.height(lat,lon) if T.AVAILABLE else None
        if h: return h["h"],"terrengmodell «"+h["name"]+"»"
    except Exception: pass
    a=STATE.get("altitude")
    return a,("GNSS-høgd" if a is not None else None)
def terrain_centre():
    """Midten av det høgast prioriterte aktive barmark-laget (når maskina står utanfor terrengmodellen)."""
    ms=sorted((m for m in TERR.listing() if m.get("active") and m.get("type")=="barmark"),key=lambda m:-m["priority"]) if T.AVAILABLE else []
    if not ms: return None
    m=ms[0]
    return T.utm_inverse(m["x0"]+m["nx"]*m["dx"]/2,m["y0"]-m["ny"]*m["dy"]/2,m["zone"])
SNOW_LEARN={}   # test/ekte → snokart.Learn (lærer kvar det kjem meir eller mindre snø)
def snow_learn(test):
    if test not in SNOW_LEARN: SNOW_LEARN[test]=SK.Learn(DATA/("snokart-laering-test.json" if test else "snokart-laering.json"))
    return SNOW_LEARN[test]
def _grid_utm(P,lat0,lon0,z):
    """UTM-koordinatane (sone z) til midten av kvar rute i snøkartet – same lineære tilnærming som TerrainLibrary.patch."""
    np=SK.np
    n,step,half=P["n"],P["step"],P["half"]
    xs=-half+np.arange(n)*step; X,Y=np.meshgrid(xs,-xs)
    mlat,mlon=111320.0,111320.0*math.cos(math.radians(lat0))
    E0,N0=T.utm_forward(lat0,lon0,z); Ex,Nx=T.utm_forward(lat0,lon0+10/mlon,z); Ey,Ny=T.utm_forward(lat0+10/mlat,lon0,z)
    return E0+(Ex-E0)/10*X+(Ey-E0)/10*Y, N0+(Nx-N0)/10*X+(Ny-N0)/10*Y, X, Y
def _production(P,lat0,lon0,X,Y,R=60.0):
    """Ruter innan R m frå snøkanon eller hydrant (anleggsobjekt): her kan det vere produsert snø."""
    np=SK.np
    m=np.zeros(X.shape,dtype=bool); pts=[]
    if not OBJ: return m,pts
    mlat,mlon=111320.0,111320.0*math.cos(math.radians(lat0))
    for o in OBJ.listing():
        if o.get("type") not in ("snokanon","hydrant"): continue
        x,y=(float(o["lng"])-lon0)*mlon,(float(o["lat"])-lat0)*mlat
        if abs(x)>P["half"]+R or abs(y)>P["half"]+R: continue
        m|=(X-x)**2+(Y-y)**2<=R*R; pts.append([round(x,1),round(y,1),o.get("type")])
    return m,pts
try: import ai as AI; AIPROF=AI.Profiles(DATA/"ai-profil.json")
except Exception: AI=AIPROF=None   # lokal AI krev numpy (same som snøkartet)
import opningstid as OT
OPEN=OT.Opningstid(DATA/"opningstid.json")   # opningstider (helg, kveld, skoleferiar, heilagdagar, manuelle unntak)
AIJ={}
def ai_journal(test):
    """Læringsloggen til den lokale AI-en (test og ekte for seg)."""
    if test not in AIJ: AIJ[test]=AI.Journal(DATA/("ai-laering-test.jsonl" if test else "ai-laering.jsonl"))
    return AIJ[test]
def _bin(lat,lon,size):
    z=SF.zone_of(lon); E,N=T.utm_forward(lat,lon,z); return f"{z},{int(E//size)},{int(N//size)}"
def _ui_cfg():
    try: return (lambda d:d.get("cfg",d))(json.loads(UI_CFG.read_text("utf-8")))
    except Exception: return {}
def ai_response(q):
    """AI-knappen: fem preparéringsråd frå lokal AI (snøkart, trasear, RTK, vêr). Alt er forslag og ESTIMAT."""
    if AI is None or SK is None or not T.AVAILABLE: return {"ok":False,"error":"Lokal AI krev terrengmotoren (numpy)."}
    np=SK.np
    demo=q.get("demo",["0"])[0]=="1"; test=bool(STATE.get("simulated")) or demo
    uc=_ui_cfg(); tgt0=float(uc.get("target",0.8)); tol=float(uc.get("tol",0.1)); openh=float(uc.get("aiOpen",10)); gun=float(uc.get("aiGunRate",AI.GUN_RATE))
    tras=[t for t in (TRA.listing() if TRA else []) if t.get("kind")=="trase"]
    f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null","undefined") else d
    if tras:
        la=[p[0] for t in tras for p in t["poly"]]; lo=[p[1] for t in tras for p in t["poly"]]
        clat,clon=(min(la)+max(la))/2,(min(lo)+max(lo))/2
        half=min(1500.0,max(300.0,max((max(la)-min(la))*111320,(max(lo)-min(lo))*111320*math.cos(math.radians(clat)))/2+80))
    else:
        clat,clon,_ps=stad(f("lat"),f("lon")); half=600.0
    qq={"half":[str(half)],"demo":["1" if demo else "0"],"cal":["1"],"learn":["1"],"stop":["0"]}
    if clat is not None: qq.update(lat=[str(clat)],lon=[str(clon)])
    ctx=snow_compute(qq)
    if not ctx.get("ok"):   # utan varsel eller terreng: vis likevel opningstider og nye funn
        J=ai_journal(test); nx=OPEN.next_opening()
        return dict(ctx,ok=False,findings=AI.findings(J.ev),journal=J.stats(),
                    opening={"next":[int(nx[0].timestamp()*1000),int(nx[1].timestamp()*1000),nx[2]] if nx else None,"upcoming":OPEN.upcoming(days=14)})
    R=ctx["R"]; P=R["P"]; n,step,half=P["n"],P["step"],P["half"]; lat0,lon0=P["lat0"],P["lon0"]; H=P["h"]
    now_ms=ctx["fc"][0]["t"]
    mlat,mlon=111320.0,111320.0*math.cos(math.radians(lat0))
    xs=-half+np.arange(n)*step; X,Y=np.meshgrid(xs,-xs)
    ll=lambda r,c: [round(lat0+(half-r*step)/mlat,7),round(lon0+(-half+c*step)/mlon,7)]
    Tn=snow_total(ctx,0); T24=snow_total(ctx,24)
    tgt=np.full((n,n),np.nan); tid=np.full((n,n),-1,dtype=int)
    for i,t in enumerate(tras):
        a=np.asarray(t["poly"],float); m=TR.inside_mask((a[:,1]-lon0)*mlon,(a[:,0]-lat0)*mlat,X,Y)
        tgt[m]=t["target"] if t.get("target") is not None else tgt0; tid[m]=i
    if not tras: tgt[:]=tgt0
    st=(TRA.status(with_map=True)["status"] if TRA else {})
    key="pctTest" if test else "pct"
    tinfo=[dict(id=t["id"],name=t["name"],area=t.get("area"),last=(st.get(t["id"]) or {}).get("last"),pct=(st.get(t["id"]) or {}).get(key,0)) for t in tras]
    out={"ok":True,"estimate":True,"demo":ctx["demo"],"test":test,"now":now_ms,"target":tgt0,"tol":tol,"trasear":len(tras),
         "measured":R["M"]["n"],"cal":R["cal"],"pfac":R["pfac"],"learn":{k:v for k,v in R["learn"].items() if k!="prodPts"}}
    # 1 tidspunkt
    nx=OPEN.next_opening()
    op_ms=nx[0].timestamp()*1000 if nx else None
    out["opening"]={"next":[int(nx[0].timestamp()*1000),int(nx[1].timestamp()*1000),nx[2]] if nx else None,"upcoming":OPEN.upcoming(days=14)}
    out["timing"]=AI.timing(ctx["fc"],tinfo,time.time()*1000,openh,op_ms) if tras else {"trasear":[],"opening":op_ms,"scores":[{"t":x["t"],"s":x["score"]} for x in AI.hour_scores(ctx["fc"])[:30]]}
    # objekt (hydrant/kanon) til næraste-avstand
    objs=[o for o in (OBJ.listing() if OBJ else []) if o.get("type") in ("snokanon","hydrant")]
    def nearest(la_,lo_):
        b=None
        for o in objs:
            d=TR.Local(la_,lo_); x,y=d.xy(np.array([float(o["lat"])]),np.array([float(o["lng"])]))
            dist=float(math.hypot(x[0],y[0]))
            if b is None or dist<b["dist"]: b={"name":o.get("name") or TR.OBJ_TYPES[o["type"]][0],"type":o["type"],"dist":round(dist),"lat":float(o["lat"]),"lon":float(o["lng"])}
        return b
    # 5 snøproduksjon: underskot etter venta nysnø dei neste 24 t
    d24,_=AI.deficit_surplus(T24,tgt,tol); dnow,snow_=AI.deficit_surplus(Tn,tgt,tol)
    labD,defc=AI.clusters(np.nan_to_num(d24)>0.05,d24,step,H,tile_m=80)   # område med minst 5 cm for lite, delt i 80 m-rutar
    lim={"good":float(uc.get("wxGood",-5)),"marg":float(uc.get("wxMarg",-2)),"wind":float(uc.get("wxWind",12))}
    prod=[]
    for c in sorted(defc,key=lambda c:-c["vol"])[:15]:
        la_,lo_=ll(c["r"],c["c"]); m=labD==c["k"]
        now_def=float(np.nansum(np.maximum(dnow[m],0)))*step*step
        w=AI.windows_at(ctx["fc"],c["z"]-ctx["z0"],lim,VER.wetbulb,VER.classify,VER.windows)
        ti=int(np.bincount(tid[m][tid[m]>=0]).argmax()) if (tid[m]>=0).any() else -1
        prod.append({"lat":la_,"lon":lo_,"area":c["area"],"vol":c["vol"],"mean":c["mean"],"max":c["max"],"z":c["z"],
                     "water":round(c["vol"]*AI.SNOW_WATER),"gunHours":round(c["vol"]/max(gun,1),1),
                     "naturalHelp":round(100*(1-c["vol"]/now_def)) if now_def>c["vol"] else 0,
                     "trase":tras[ti]["name"] if ti>=0 else None,"near":nearest(la_,lo_),"window":w[0] if w else None})
    cls=np.zeros((n,n),dtype=np.uint8); dd=np.nan_to_num(d24)
    cls[dd>0]=1; cls[dd>0.2]=2; cls[dd>0.4]=3
    out["production"]={"areas":prod,"totalVol":int(sum(c["vol"] for c in defc)),"totalArea":int(sum(c["area"] for c in defc)),
                       "gunRate":gun,"grid":base64.b64encode(cls.tobytes()).decode(),"n":n,
                       "bounds":[[lat0-(half+step/2)/mlat,lon0-(half+step/2)/mlon],[lat0+(half+step/2)/mlat,lon0+(half+step/2)/mlon]]}
    # 2 snøflytting: overskot → underskot i same trasé (no-situasjonen)
    _,defn=AI.clusters(np.nan_to_num(dnow)>0.05,dnow,step,H,tile_m=60); _,surn=AI.clusters(np.nan_to_num(snow_)>0.05,snow_,step,H,tile_m=60)
    tidof=lambda c: int(tid[int(round(c["r"])),int(round(c["c"]))])
    mv=AI.snow_moves(defn,surn,step,{c["k"]:tidof(c) for c in defn},{c["k"]:tidof(c) for c in surn})
    out["moves"]=[{"from":ll(m_["from"]["r"],m_["from"]["c"]),"to":ll(m_["to"]["r"],m_["to"]["c"]),"vol":m_["vol"],"dist":m_["dist"],"dz":m_["dz"],
                   "trase":tras[tidof(m_["to"])]["name"] if tras and tidof(m_["to"])>=0 else None,"surplus":m_["from"]["mean"],"deficit":m_["to"]["mean"]} for m_ in mv[:10]]
    # 3 hol og 4 kvalitet per trasé
    hol,qual=[],[]
    for i,t in enumerate(tras):
        s_=st.get(t["id"]) or {}; mp=s_.get("map")
        hs=[]
        if mp:
            hs,_m=AI.holes(base64.b64decode(mp["all" if test else "real"]),mp["W"],mp["H"],mp["cell"],s_.get(key,0))
            for h in hs:
                hol.append({"trase":t["name"],"area":h["area"],"len":h["len"],"lat":round(mp["lat0"]+(mp["y0"]+h["y"])/mp["my"],7),"lon":round(mp["lon0"]+(mp["x0"]+h["x"])/mp["mx"],7)})
        a=np.asarray(t["poly"],float)
        qq_=AI.quality(s_.get(key,0),len(hs),Tn[tid==i] if (tid==i).any() else None,t["target"] if t.get("target") is not None else tgt0,tol)
        qq_.update(name=t["name"],pct=s_.get(key,0),lat=float(a[:,0].mean()),lon=float(a[:,1].mean()),holes=len(hs))
        qual.append(qq_)
    out["holes"]=hol; out["quality"]=sorted(qual,key=lambda x:x["score"])
    out["coverTest"]=test
    # læringslogg: kva som går igjen (éi registrering per prepareringsdøgn) → nye funn
    J=ai_journal(test); day=time.strftime("%Y-%m-%d",time.localtime(TR.prep_day_start()))
    if prod: J.add("deficit",{"cells":sorted({_bin(a["lat"],a["lon"],40) for a in prod}),"vol":out["production"]["totalVol"]},day=day,unique=True)
    for tn in {h["trase"] for h in hol}:
        J.add("holes",{"trase":tn,"cells":sorted({_bin(h["lat"],h["lon"],20) for h in hol if h["trase"]==tn})},day=day+"|"+tn,unique=True)
    if R["cal"].get("n",0)>=10: J.add("cal",{k:R["cal"].get(k) for k in ("n","mae","bias","factor")},day=day,unique=True)
    out["findings"]=AI.findings(J.ev); out["journal"]=J.stats()
    # områdeprofil: lærer staden automatisk
    site=AIPROF.site(lat0,lon0,float(np.nanmin(H)),float(np.nanmax(H)),(ctx["HI"] or {}).get("stations"),test)
    AIPROF.learn(site,ctx["hist"]); out["profile"]=AI.Profiles.summary(site)
    return out
SNOW_HIST_H=72   # timar vêrhistorikk (Frost) i snøkartet – målingar eldre enn dette får berre endringa sidan då
SNOW_STOPS=(0,6,12,24,48)
def _snow_measured(P,lat0,lon0,test):
    """Målt snødjupne frå snøflate-minnet på rutenettet til snøkartet: djupne (m), tid (s), endring sidan førre besøk (m)
    og tida for førre besøk – snitt per rute. Berre målingar av same slag (test/ekte) som SNOWMAN køyrer no."""
    np=SK.np
    n,step,half=P["n"],P["step"],P["half"]
    sm=SURF.samples(test=test)
    out={"n":0}
    if not sm: return out
    A=np.array([(z,e,nn,S,t,ps if ps is not None else np.nan,pt if pt is not None else np.nan) for z,e,nn,S,t,ps,pt in sm],dtype=np.float64)
    X=np.full(len(A),np.nan); Y=np.full(len(A),np.nan)
    mlat,mlon=111320.0,111320.0*math.cos(math.radians(lat0))
    for z in set(A[:,0].astype(int)):
        E0,N0=T.utm_forward(lat0,lon0,z); Ex,Nx=T.utm_forward(lat0,lon0+10/mlon,z); Ey,Ny=T.utm_forward(lat0+10/mlat,lon0,z)
        J=np.array([[(Ex-E0)/10,(Ey-E0)/10],[(Nx-N0)/10,(Ny-N0)/10]]); Ji=np.linalg.inv(J)
        m=A[:,0]==z; dE,dN=A[m,1]-E0,A[m,2]-N0
        X[m]=Ji[0,0]*dE+Ji[0,1]*dN; Y[m]=Ji[1,0]*dE+Ji[1,1]*dN
    c=(X+half)/step; r=(half-Y)/step
    ins=np.isfinite(c)&(c>=0)&(r>=0)&(c<=n-1)&(r<=n-1)
    if not ins.any(): return out
    A,c,r=A[ins],c[ins],r[ins]
    H=P["h"]; c0=np.clip(np.floor(c).astype(int),0,n-2); r0=np.clip(np.floor(r).astype(int),0,n-2); fc=c-c0; fr=r-r0
    ter=(H[r0,c0]*(1-fc)*(1-fr)+H[r0,c0+1]*fc*(1-fr)+H[r0+1,c0]*(1-fc)*fr+H[r0+1,c0+1]*fc*fr)   # terreng der målinga er
    dep=A[:,3]-ter
    ok=np.isfinite(dep)
    ci=np.clip(np.round(c).astype(int),0,n-1)[ok]; ri=np.clip(np.round(r).astype(int),0,n-1)[ok]; A,dep=A[ok],dep[ok]
    lin=ri*n+ci
    cnt=np.bincount(lin,minlength=n*n).astype(float)
    D=np.bincount(lin,dep,minlength=n*n)/np.maximum(cnt,1)
    Tm=np.zeros(n*n); np.maximum.at(Tm,lin,A[:,4])
    hp=np.isfinite(A[:,5])
    cp=np.bincount(lin[hp],minlength=n*n).astype(float)
    dS=np.bincount(lin[hp],(A[hp,3]-A[hp,5]),minlength=n*n)/np.maximum(cp,1)
    Tp=np.bincount(lin[hp],A[hp,6],minlength=n*n)/np.maximum(cp,1)
    has=cnt>0
    # fyll mellom spora: snitt av målte ruter innan ca. 12 m (som snøflate-minnet gjer framfor maskina)
    k=max(1,int(round(12.0/step)))
    hm=has.reshape(n,n).astype(float); Dg=np.where(has,D,0.0).reshape(n,n); Tg=np.where(has,Tm,0.0).reshape(n,n)
    cntb=SK._box(hm,k); fill=(cntb>0)&~has.reshape(n,n)
    Dg=np.where(has.reshape(n,n),Dg,np.where(fill,SK._box(Dg,k)/np.maximum(cntb,1e-9),0.0))
    Tg=np.where(has.reshape(n,n),Tg,np.where(fill,SK._box(Tg,k)/np.maximum(cntb,1e-9),0.0))
    has2=has.reshape(n,n)|fill
    D=Dg.reshape(-1); Tm=Tg.reshape(-1); has=has2.reshape(-1)
    out.update(n=int(has.sum()),D=np.where(has,D,np.nan).reshape(n,n),T=np.where(has,Tm,np.nan).reshape(n,n),
               dS=np.where(cp>0,dS,np.nan).reshape(n,n),Tp=np.where(cp>0,Tp,np.nan).reshape(n,n),
               newest=float(A[:,4].max()),oldest=float(A[:,4].min()))
    return out
def snowmap_response(q):
    ctx=snow_compute(q)
    if not ctx.get("ok"): return ctx
    return snowmap_encode(ctx,q)
def snow_total(ctx,stop):
    """Estimert totaldjupne (cm) ved stoppet (0 = no, 6/12/24/48 t fram) – NaN der det ikkje er målt."""
    np=SK.np; R=ctx["R"]; M,run=R["M"],R["run"]
    if not M["n"]: return np.full(R["P"]["h"].shape,np.nan)
    cap=run["caps"]["t"]; S=run["snaps"]; ks=ctx["stops"][stop]
    return np.where(np.isfinite(M["D"])&np.isfinite(cap["w"]),np.maximum(0.0,M["D"]*100.0+(S[ks]["w"]-cap["w"])),np.nan)
def snow_compute(q):
    f=lambda k,d=None: float(q[k][0]) if k in q and q[k][0] not in ("","null","undefined") else d
    if not T.AVAILABLE or SK is None: return {"ok":False,"error":"Terrengmotoren er ikkje tilgjengeleg (numpy manglar)."}
    np=SK.np
    # v1.6.173 (eigaren: «ønsker å vise eit større utsnitt»): opp til ±5 km. Rutenettet er framleis om lag 300 × 300
    # (steg = half/150), så utrekninga tek like lang tid – rutene blir større (±5 km: 33 m).
    half=min(5000.0,max(150.0,f("half",600.0))); stop=int(f("stop",0)); stop=stop if stop in SNOW_STOPS else 0
    loose=min(50.0,max(0.0,f("loose",0.0))); demo=q.get("demo",["0"])[0]=="1"; usecal=q.get("cal",["0"])[0]=="1"; uselearn=q.get("learn",["0"])[0]=="1"
    test=bool(STATE.get("simulated")) or demo
    lat,lon,_ps=stad(f("lat"),f("lon")); centred="maskina" if _ps in ("GNSS","oppgitt") else (_ps or "maskina")
    if lat is None or TERR.height(lat,lon) is None:
        c=terrain_centre()
        if c is None: return {"ok":False,"error":"Ingen aktiv terrengmodell (barmark). Snøkartet byggjer på den gjeldande terrengmodellen – legg inn eller slå på eit lag under Innst. › Terreng."}
        lat,lon=c; centred="terrengmodellen"
    g=50.0   # fest midten til eit 50 m-rutenett, så utrekninga kan gjenbrukast medan maskina køyrer
    lat=round(lat*111320/g)*g/111320; mx=111320*math.cos(math.radians(lat)); lon=round(lon*mx/g)*g/mx
    step=max(1.0,round(half/150.0,1))
    z0,altsrc=terrain_alt(lat,lon)
    if z0 is None: return {"ok":False,"error":"Fann ikkje høgda i terrengmodellen."}
    W=WX.forecast(lat,lon,z0,demo=demo)
    if not W.get("ok"): return {"ok":False,"error":W.get("error","Ingen vêrdata"),"detail":W.get("detail")}
    now=time.time()
    fc=[h for h in W["hours"] if h["t"]>=now*1000-3600000][:48]
    if not fc: return {"ok":False,"error":"Varselet har ingen timar framover."}
    try:
        FROST.cid=(CFG.get("frost_client_id") or "").strip() or FR.CLIENT_ID
        fixed=re.sub(r"[^A-Za-z0-9,]","",CFG.get("frost_stations") or "") or None
        HI=FROST.history(lat,lon,z0,SNOW_HIST_H,fixed,demo=demo,now=now)
    except Exception as e: HI={"ok":False,"error":str(e),"hours":[]}
    hist=[h for h in HI.get("hours",[]) if h["t"]<fc[0]["t"]]
    for h in hist: h["tw"]=round(VER.wetbulb(h["temp"],h.get("rh") or 90.0),1)
    line=hist+fc; know=len(hist); t_line0=line[0]["t"]/1000
    stops={s:min(len(line),know+s) for s in SNOW_STOPS}
    layers=tuple(m["id"]+str(m.get("priority")) for m in TERR.listing() if m.get("active"))
    ck=(round(lat,6),round(lon,6),half,loose,demo,test,usecal,uselearn,W.get("updated") or W.get("age_min"),fc[0]["t"],len(hist),layers,int((SURF.stats(test).get("newest") or 0)//600))
    c=SNOWMAP_CACHE.get(ck)   # inntil 3 utrekningar (snøkart og AI kan ha ulike utsnitt)
    if c and time.time()-c[1]<600: R=c[2]
    else:
        P=TERR.patch(lat,lon,half,step)
        if P is None: return {"ok":False,"error":"Terrengmodellen dekkjer ikkje området."}
        M=_snow_measured(P,lat,lon,test)
        n=P["n"]
        it=np.full((n,n),-1,dtype=int); ip=np.full((n,n),-1,dtype=int)
        if M["n"]:
            tt=M["T"]; okm=np.isfinite(tt)
            it[okm]=np.clip(np.floor((tt[okm]-t_line0)/3600).astype(int)+1,0,know)        # tilstanden like etter målinga
            tp=M["Tp"]; okp=np.isfinite(tp)&(tp>=t_line0)
            ip[okp]=np.clip(np.floor((tp[okp]-t_line0)/3600).astype(int)+1,0,know)
            ip[it<=ip]=-1
        key=(round(lat,6),round(lon,6),half,step,layers)
        run=SNOWMAP.run(P,line,z0,loose,key=key,stops=list(stops.values())+[0],capture={"t":it,"p":ip})
        z=SF.zone_of(lon); GE,GN,GX,GY=_grid_utm(P,lat,lon,z)
        prod,prodpts=_production(P,lat,lon,GX,GY)
        cal={"n":0}; lr={"added":0,"rejected":0}
        if M["n"] and (ip>=0).any():
            ds=run["caps"]["t"]["s"]-run["caps"]["p"]["s"]
            cal=SK.calibration(ds,M["dS"]*100.0,(ip>=0)&~prod)
            a_,r_=snow_learn(test).update(z,GE,GN,100.0*ds/SK.RHO_GROOMED,M["dS"]*100.0,M["T"],(ip>=0)&~prod)   # lær kvar det kjem snø
            lr={"added":a_,"rejected":r_}
        spat=snow_learn(test).factor(z,GE,GN)
        used=1.0
        if (usecal and cal.get("factor")) or (uselearn and np.isfinite(spat).any()):
            used=cal["factor"] if usecal and cal.get("factor") else 1.0
            run=SNOWMAP.run(P,line,z0,loose,key=key,pfac=used,stops=list(stops.values())+[0],capture={"t":it,"p":ip},
                            spatial=spat if uselearn else None)
        lr.update(snow_learn(test).stats()); lr["cells"]=int(np.isfinite(spat).sum()); lr["prodCells"]=int(prod.sum()); lr["prodPts"]=prodpts
        R={"P":P,"M":M,"run":run,"cal":cal,"pfac":used,"it":it,"learn":lr,"spat":spat}
        SNOWMAP_CACHE[ck]=(ck,time.time(),R)
        while len(SNOWMAP_CACHE)>3: SNOWMAP_CACHE.pop(min(SNOWMAP_CACHE,key=lambda k:SNOWMAP_CACHE[k][1]))
    return {"ok":True,"R":R,"stops":stops,"line":line,"know":know,"hist":hist,"HI":HI,"W":W,"fc":fc,"test":test,"demo":demo,
            "lat":lat,"lon":lon,"half":half,"step":step,"z0":z0,"altsrc":altsrc,"centred":centred,"usecal":usecal,"uselearn":uselearn,"loose":loose,"now":now}
def snowmap_encode(ctx,q):
    np=SK.np
    stop=int(float(q.get("stop",["0"])[0] or 0)); stop=stop if stop in SNOW_STOPS else 0
    R,stops,line,know,hist,HI,W,fc,test=ctx["R"],ctx["stops"],ctx["line"],ctx["know"],ctx["hist"],ctx["HI"],ctx["W"],ctx["fc"],ctx["test"]
    half,step,z0,altsrc,centred,usecal,uselearn,loose,now=ctx["half"],ctx["step"],ctx["z0"],ctx["altsrc"],ctx["centred"],ctx["usecal"],ctx["uselearn"],ctx["loose"],ctx["now"]
    P,M,run,ok=R["P"],R["M"],R["run"],R["run"]["ok"]
    S=run["snaps"]; ks=stops[stop]; kn=stops[0]
    if stop==0:   # sidan sist målt (eller sidan starten på historikken der det ikkje er målt)
        cap=run["caps"]["t"]; has=np.isfinite(cap["w"])
        rw=np.where(has,cap["w"],S[0]["w"]); rn=np.where(has,cap["n"],S[0]["n"])
        a,b=0,know
    else:
        rw,rn=S[kn]["w"],S[kn]["n"]; a,b=kn,ks
    cw,cn=S[ks]["w"]-rw,S[ks]["n"]-rn
    tot=np.full(cw.shape,np.nan); age=np.full(cw.shape,255,dtype=np.uint8); tstat={}
    if M["n"]:
        cap=run["caps"]["t"]
        tot=np.where(np.isfinite(M["D"])&np.isfinite(cap["w"]),np.maximum(0.0,M["D"]*100.0+(S[ks]["w"]-cap["w"])),np.nan)
        ah=(now-M["T"])/3600.0
        age=np.where(np.isfinite(ah),np.clip(np.round(ah),0,254),255).astype(np.uint8)
        v=tot[np.isfinite(tot)]
        if v.size: tstat={"n":int(v.size),"mean":round(float(v.mean()),1),"p10":round(float(np.percentile(v,10)),1),"p90":round(float(np.percentile(v,90)),1),
                          "min":round(float(v.min()),1),"max":round(float(v.max()),1)}
    hs=SK.hour_stats(line,a,b,run["driftHours"]); hs.update(SK.field_stats(cw,cn,ok))
    enc=lambda a_: base64.b64encode(np.where(np.isfinite(a_),np.clip(np.round(a_*10),-32000,32000),-32768).astype("<i2").tobytes()).decode()
    H=P["h"]
    return {"ok":True,"estimate":True,"demo":W.get("demo",False),"test":test,"offline":W.get("offline",False),"age_min":W.get("age_min"),
       "lat0":P["lat0"],"lon0":P["lon0"],"half":half,"step":step,"n":P["n"],"layers":P["layers"],"centred":centred,
       "z0":round(z0),"altSrc":altsrc,"zmin":round(float(np.nanmin(H))),"zmax":round(float(np.nanmax(H))),
       "stop":stop,"from":line[a]["t"] if a<len(line) else None,"to":(line[b-1]["t"]+3600000) if 0<b<=len(line) else None,
       "now":fc[0]["t"],"histFrom":line[0]["t"] if hist else None,"histHours":len(hist),
       "hist":{"ok":HI.get("ok",False),"error":HI.get("error"),"stations":HI.get("stations"),"missing":HI.get("missing"),"demo":HI.get("demo",False)},
       "loose":loose,"stats":hs,"total":tstat,"measured":{"n":M["n"],"newest":M.get("newest"),"oldest":M.get("oldest")},
       "cal":R["cal"],"pfac":R["pfac"],"usecal":usecal,"uselearn":uselearn,"learn":R["learn"],"secs":run["secs"],
       "spat":enc(R["spat"]*10.0),
       "hill":base64.b64encode(SK.hillshade(H,step).tobytes()).decode(),
       "with":enc(cw),"without":enc(cn),"tot":enc(tot),"age":base64.b64encode(age.tobytes()).decode(),
       "z":base64.b64encode(np.where(np.isfinite(H),H,-9999).astype("<f4").tobytes()).decode(),
       "attr":"Varsel: MET Norway (CC BY 4.0) · Målingar: MET Frost · Terreng: "+", ".join(P["layers"])}
def ui_bounds():
    """Snøintervalla frå førarskjermen (Innst. › Snødjupne), til fargane i PDF-rapporten."""
    try: return (lambda d:d.get("cfg",d))(json.loads(UI_CFG.read_text("utf-8"))).get("bounds")
    except Exception: return None
def ui_machine():
    try: return json.loads(UI_CFG.read_text("utf-8")).get("mname","")
    except Exception: return ""
def export_now():
    c=report_cfg()
    if not (FUEL and c["on"]): return
    try:
        n,files=DS.export_reports(FUEL,c["dir"],ui_machine(),bounds=ui_bounds())
        EXPORT.update(last=time.strftime("%Y-%m-%d %H:%M"),error="",files=files,written=EXPORT["written"]+n)
    except Exception as e:
        EXPORT.update(last=time.strftime("%Y-%m-%d %H:%M"),error=str(e))
def export_loop():
    time.sleep(20)
    while not STOP.is_set():
        export_now()
        STOP.wait(300)   # kvart 5. minutt (og når prep blir stoppa)

def main():
    # v1.6.217: kortare byte mellom trådar (standard 5 ms). Tråden som les mottakaren slepp då raskare til når
    # nettlesar-førespurnader reknar (feltlogg 10.12.2026: hol på 1–5 s i posisjonane under køyring).
    try: sys.setswitchinterval(0.002)
    except Exception: pass
    ap=argparse.ArgumentParser()
    ap.add_argument("--http-port",type=int,default=8765)
    ap.add_argument("--lan",action="store_true",help="Slå på HUD for mobil/eiga eining i same nett (port 8766, berre HUD)")
    ap.add_argument("--serial",help="Seriellport for GNSS, t.d. COM3 eller /dev/ttyUSB0")
    ap.add_argument("--simulert",action="store_true",help="Mottakaren er simulatoren: alt blir merka som TEST/simulert")
    ap.add_argument("--kontor",action="store_true",help="Office-modus (SNOWMAN Office): utan GNSS, NTRIP og RTK")
    a=ap.parse_args()
    if a.kontor: MODUS[0]="kontor"
    STATE["modus"]=MODUS[0]
    load_cfg()
    for m in CFG_NOTE: LOG.event("Innstillingar: "+m,err=True)
    SURF.start_saver()   # v1.6.193: snøflateminnet blir lagra i eigen tråd kvart 30. sekund   # v1.6.193: straumbrot – reservekopien vart brukt
    STATE["simulated"]=a.simulert
    if a.serial:
        if a.simulert: REAL_PORT[0]=CFG["serial_port"]; CFG["serial_port"]=a.serial   # berre for denne økta
        else: CFG["serial_port"]=a.serial; save_cfg()
    if MODUS[0]=="kontor":   # kontoret: ingen mottakar, ingen korreksjonar, ingen RTK – berre kart, terreng og anlegg
        STATE.update(fix="KONTOR",last_error="")
    else:
        threading.Thread(target=serial_loop,daemon=True).start()
        threading.Thread(target=ntrip_loop,daemon=True).start()
        motor_start()
        VARSEL.start()
    threading.Thread(target=export_loop,daemon=True).start()
    threading.Thread(target=kontor_live_loop,daemon=True).start()
    print(f"SNOWMAN Snowdeep v{VERSION} køyrer: http://127.0.0.1:{a.http_port}"+(" (OFFICE-MODUS)" if MODUS[0]=="kontor" else ""))
    if a.lan or CFG.get("hudLan"): set_hud_lan(True)
    # Hovudtenesta (styring, innstillingar) er berre tilgjengeleg på denne PC-en.
    if O.system_cfg().get("logAlways"): start_log(f"Starta automatisk. SNOWMAN v{VERSION}")
    try:
        SERVER[0]=EigenPort(("127.0.0.1",a.http_port),API)
    except OSError as e:
        print(f"\nPort {a.http_port} er oppteken av eit anna program ({e}). SNOWMAN Snowdeep kan ikkje starte.\n"
              "Køyrer SNOWMAN Office på same PC: oppdater Office (frå 1.3.3 brukar kartet hans port 8770).")
        STOP.set(); sys.exit(2)
    try: SERVER[0].serve_forever()
    except KeyboardInterrupt: pass
    finally:
        STOP.set(); save_cfg(); LOG.stop()
        try: SURF.save(force=True)
        except Exception: pass
        try:
            if serial_obj: serial_obj.close()   # frigjer COM-porten til GNSS-mottakaren
        except Exception: pass
        print("SNOWMAN-tenesta er avslutta.")
    if RESTART[0]: sys.exit(3)   # oppstartsprogrammet startar tenesta og vindauget på nytt

if __name__=="__main__": main()
