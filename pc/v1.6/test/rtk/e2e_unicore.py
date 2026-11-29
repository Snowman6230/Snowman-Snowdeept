"""v1.6.160 – «I UM981»: heile vegen gjennom SNOWMAN med ein falsk UM981 og ein falsk caster.

Den falske UM981 sender rådata (rover.rtcm3, MSM7) og GGA, og tek vare på ALT han får frå SNOWMAN.
Casteren sender base.rtcm3 med tekst innimellom (som «Server:»-linjer) – teksten skal aldri nå kortet.

Stega:
  1 UM981 har ikkje FIX (GGA-kvalitet 1) → RTKLIB i SNOWMAN får FIX og tek over som reserve.
  2 UM981 får FIX på same posisjon som RTKLIB → posisjonen kjem frå UM981, kontrollen seier «einige».
  3 UM981 hoppar 20 cm nordover → kontrollen varslar.
  4 Alt kortet fekk, er heile RTCM-rammer med rett CRC; ingen tekst frå casteren kom fram.
  5 Valet «I SNOWMAN» → porten blir berre lesing att, og kortet får ikkje fleire byte.

Bruk:  python3 e2e_unicore.py   (krev rtklib/test/data/rinex og pyrtklib, som e2e_kjelder.py)
"""
import json
import math
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from rtcm import _bits, only_frames   # noqa: E402
from testubx import rtcm_frames        # noqa: E402

CASTER, RX, HTTP = 2298, 7798, 8798
STEG = 0.3          # s mellom epokane (dataa har 30 s)
LEAP = 13           # GPS − UTC i 2005
os.chdir(HERE)
base = [f for f in rtcm_frames(open("base.rtcm3", "rb").read()) if _bits(f[3:], 0, 12) != 1019]
rov = rtcm_frames(open("rover.rtcm3", "rb").read())
bep, cur = [], []
for f in base:
    cur.append(f)
    if _bits(f[3:], 0, 12) == 1077:
        bep.append(b"".join(cur))
        cur = []
START = [None]
FAKE = {"q": 1, "pos": None, "dn": 0.0}     # det testen styrer: GGA-kvalitet, posisjon (lat, lon, ellh) og hopp nordover (m)
GOT = bytearray()                           # alt den falske UM981 har fått


def k_now():
    return int((time.time() - START[0]) / STEG) if START[0] else -1


def gga(tow_ms):
    """GGA for epoka med denne GPS-tida. Før posisjonen er kjend: om lag rett stad, kvalitet 1."""
    s = (tow_ms / 1000.0 - LEAP) % 86400
    hh, mm, ss = int(s // 3600), int(s % 3600 // 60), s % 60
    if FAKE["pos"]:
        lat, lon, h = FAKE["pos"]
        lat += FAKE["dn"] / 111320.0
    else:
        lat, lon, h = 35.160875, 139.613838, 70.0
    q = FAKE["q"] if FAKE["pos"] else 1
    la, lo = abs(lat), abs(lon)
    body = ("GNGGA,%02d%02d%05.2f,%02d%011.8f,%s,%03d%011.8f,%s,%d,24,0.6,%.4f,M,0.000,M,%s,%s" % (
        hh, mm, ss, int(la), (la - int(la)) * 60, "N" if lat >= 0 else "S", int(lo), (lo - int(lo)) * 60,
        "E" if lon >= 0 else "W", q, h, "1.0" if q in (4, 5) else "", "0980" if q in (4, 5) else ""))
    cs = 0
    for ch in body:
        cs ^= ord(ch)
    return ("$" + body + "*%02X\r\n" % cs).encode()


def caster():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", CASTER))
    srv.listen(5)
    while True:
        c, _ = srv.accept()
        c.recv(4096)
        c.sendall(b"ICY 200 OK\r\nServer: Test Caster\r\nDate: i dag\r\n\r\n")
        sent = -1
        try:
            while True:
                if START[0] is None:
                    START[0] = time.time()
                k = k_now()
                if k != sent and 0 <= k < len(bep):
                    c.sendall(bep[k] + b"Server: tekst som aldri skal til kortet\r\n")
                    sent = k
                time.sleep(0.02)
        except Exception:
            c.close()


def um981():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", RX))
    srv.listen(5)
    while True:
        c, _ = srv.accept()
        c.settimeout(0.01)
        sent = -1
        try:
            while True:
                try:
                    d = c.recv(65536)
                    if not d:
                        break
                    GOT.extend(d)
                except socket.timeout:
                    pass
                k = k_now()
                if k != sent and 0 <= k < len(rov):
                    f = rov[k]
                    c.sendall(f + gga(_bits(f[3:], 24, 30)))
                    sent = k
        except Exception:
            pass
        c.close()


def status():
    return json.load(urllib.request.urlopen(f"http://127.0.0.1:{HTTP}/api/status", timeout=3))


def wait(cond, sek, what):
    t = time.time() + sek
    while time.time() < t:
        time.sleep(0.3)
        try:
            st = status()
        except Exception:
            continue
        if cond(st):
            return st
    raise AssertionError(f"Tidsavbrot: {what} – siste status: fix {st.get('fix')}, src {st.get('rtk_src')}, "
                         f"kontroll {st.get('rtk_kontroll')}, send {st.get('rx_send')}")


def nmea_pos(line):
    p = line.split("*")[0].split(",")
    lat = int(p[2][:2]) + float(p[2][2:]) / 60
    lon = int(p[4][:3]) + float(p[4][3:]) / 60
    return lat, lon, float(p[9]) + float(p[11] or 0)


def main():
    work = tempfile.mkdtemp(prefix="snowman-e2e-unicore-")
    app = os.path.join(work, "v1.6")
    shutil.copytree(os.path.join(HERE, "..", ".."), app, ignore=shutil.ignore_patterns("data", ".venv", "test", "__pycache__"))
    os.makedirs(os.path.join(app, "data"))
    json.dump({"serial_port": f"socket://127.0.0.1:{RX}", "caster": "127.0.0.1", "caster_port": CASTER, "mountpoint": "TEST",
               "username": "", "password": "", "rtk_mode": "unicore"}, open(os.path.join(app, "snowman-config.local.json"), "w"))
    threading.Thread(target=caster, daemon=True).start()
    threading.Thread(target=um981, daemon=True).start()
    env = dict(os.environ, SNOWMAN_RTK_REFTIME="2005-04-02",
               SNOWMAN_RTK_NAVFILE=os.path.join(HERE, "rtklib/test/data/rinex/07590920.05n"))
    p = subprocess.Popen([sys.executable, "snowman_pc.py", "--http-port", str(HTTP)], cwd=app, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    res, ok = {}, False
    try:
        # 1 Reserve: UM981 utan FIX, RTKLIB med FIX
        st = wait(lambda s: s.get("rtk_src") == "snowman_reserve" and s.get("fix") == "RTK FIX", 60, "RTKLIB som reserve")
        FAKE["pos"] = nmea_pos(st["last_gga"])
        res["1 reserve"] = f"OK – RTKLIB-posisjon {FAKE['pos'][0]:.7f} {FAKE['pos'][1]:.7f} {FAKE['pos'][2]:.3f}"
        # 2 UM981 FIX på same stad
        FAKE["q"] = 4
        st = wait(lambda s: s.get("rtk_src") == "mottakar" and s.get("fix") == "RTK FIX"
                  and (s.get("rtk_kontroll") or {}).get("n", 0) >= 5, 30, "FIX frå UM981 og kontroll")
        k = st["rtk_kontroll"]
        assert not k["varsel"] and k["dh_median"] < 2 and k["dv_median"] < 3, k
        assert st.get("rx_corr_age") and st.get("rx_base_id") == "0980", (st.get("rx_corr_age"), st.get("rx_base_id"))
        res["2 UM981 FIX"] = f"OK – posisjon frå UM981, kontroll einig: median {k['dh_median']}/{k['dv_median']} cm over {k['n']} epokar"
        sj = json.load(urllib.request.urlopen(f"http://127.0.0.1:{HTTP}/api/rtksjekk", timeout=10))
        steg = {s["id"]: s for s in sj["steps"]}
        assert steg["send"]["status"] == "ok" and steg["accept"]["status"] == "ok" and steg["ctrl"]["status"] == "ok", \
            [(i, steg[i]["status"], steg[i]["detail"]) for i in ("send", "accept", "ctrl")]
        assert "rekna i UM981" in steg["rtk"]["detail"], steg["rtk"]
        res["feilsøkar"] = [f"{steg[i]['status']} {steg[i]['title']}: {steg[i]['detail']}" for i in ("send", "accept", "ctrl", "rtk")]
        # 3 Hopp på 20 cm → varsel
        FAKE["dn"] = 0.20
        st = wait(lambda s: (s.get("rtk_kontroll") or {}).get("varsel"), 30, "varsel ved 20 cm avvik")
        res["3 varsel"] = f"OK – {st['rtk_kontroll']['dh']} cm grunnriss"
        # 4 Berre RTCM til kortet
        got = bytes(GOT)
        rs = st.get("rx_send") or {}
        assert got and only_frames(got), "kortet fekk noko anna enn heile RTCM-rammer"
        assert b"Server" not in got and b"ICY" not in got and b"Date" not in got
        assert rs.get("refused") == 0 and rs.get("frames", 0) > 0, rs
        res["4 berre RTCM"] = f"OK – {len(got)} byte, {len(rtcm_frames(got))} heile rammer, ingen tekst, {rs['frames']} sendt"
        # 5 Tilbake til «I SNOWMAN»
        req = urllib.request.Request(f"http://127.0.0.1:{HTTP}/api/config", data=json.dumps({"rtk_mode": "snowman"}).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=5).read()
        wait(lambda s: s.get("serial_readonly") is True and s.get("serial_connected"), 15, "berre lesing att")
        time.sleep(1.0)
        n0 = len(GOT)
        time.sleep(4.0)
        assert len(GOT) == n0, f"kortet fekk {len(GOT) - n0} byte etter at «I SNOWMAN» vart valt"
        res["5 tilbake"] = "OK – berre lesing, kortet får ingenting"
        ok = True
    except AssertionError as e:
        res["FEIL"] = str(e)
    finally:
        p.terminate()
        out = p.communicate(timeout=10)[0]
        shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    errs = [x for x in out.splitlines() if "Traceback" in x]
    print("Feil i SNOWMAN-loggen:", errs or "ingen")
    ok = ok and not errs
    print("E2E UNICORE:", "OK" if ok else "FEIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
