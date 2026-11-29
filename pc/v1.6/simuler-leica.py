#!/usr/bin/env python3
# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Simulert GNSS-mottakar for testing utan mottakar (berre Linux/macOS). Filnamnet er historisk (først Leica).

Lagar ein virtuell seriellport og sender NMEA GGA med RTK FIX, 5 Hz.
Maskina står i ro 8 s, køyrer så lanar på 120 m med 5 m mellomrom i 2,2 m/s (ca. 8 km/t).
Ein kort RTK FLOAT-periode kjem etter 40–46 s.

Med --terreng blir høgda rekna frå testterrenget (testterreng.py) + fasit-snødjupne + antennehøgd,
slik at SNOWMAN si utrekna snødjupne kan kontrollerast mot fasit.

Med --anlegg køyrer maskina over det øvste aktive terrenglaget i terrengbiblioteket (t.d. ein Topocad-modell
frå Fjellsætra). Lanane følgjer lengderetninga til modellen. Høgda er ekte terreng + simulert snø + antennehøgd.
Når du legg inn, slår av/på eller endrar prioritet på eit lag, flyttar maskina seg dit innan nokre sekund.
Snøen er SIMULERT – berre for å teste korleis SNOWMAN brukar terrengmodellen.

Utgang: virtuell seriellport (Linux/macOS), eller TCP med --tcp PORT (alle system, også Windows).
SNOWMAN les TCP som seriellporten «socket://127.0.0.1:PORT».

Helling (v1.6.31): med --terreng og --anlegg står maskina på snøflata og antenna sit --antenne meter ut frå
maskina, vinkelrett på snøflata – som i ei ekte maskin på skrå. Fasit er snødjupna under midten av maskina.
Med --helling sender simulatoren òg hellinga som om antenna har hellingsmålar ($PASHR: kurs, krenging, stamp).
Med --ins (v1.6.117) blir hellinga i staden send som Unicore INSPVAXA (IMU i UM981), éin gong i sekundet.

Bruk: python3 simuler-leica.py [fil-for-portnamn] [--terreng | --anlegg] [--antenne 2.8] [--helling [--ins]] [--tcp 7777]
"""
import argparse, os, socket, threading, time, math, random
from pathlib import Path
from terrain import utm_forward, utm_inverse


def geoid_n(lat, lon):
    """Geoidehøgd (m) frå Kartverket-modellen i SNOWMAN, eller 45 m (Sunnmøre) om modellen ikkje kan lesast."""
    try:
        import terrain as _T
        n = _T.GEOID.n(lat, lon) if _T.AVAILABLE else None
        return float(n) if n is not None else 45.0
    except Exception:
        return 45.0

ap = argparse.ArgumentParser()
ap.add_argument("portfil", nargs="?")
ap.add_argument("--terreng", action="store_true", help="høgd frå testterreng + fasit-snø")
ap.add_argument("--ellipsoidisk", action="store_true",
                help="send ellipsoidisk høgd med geoideseparasjon 0 (som RTK-motoren i SNOWMAN) i staden for NN2000 + separasjon")
ap.add_argument("--anlegg", action="store_true", help="køyr over øvste aktive lag i terrengbiblioteket, med simulert snø")
ap.add_argument("--antenne", type=float, default=2.8, help="antennehøgd over snøoverflata (m)")
ap.add_argument("--helling", action="store_true", help="send hellingsmåling frå «antenna» ($PASHR)")
ap.add_argument("--ins", action="store_true", help="med --helling: send hellinga som Unicore INSPVAXA (UM981) i staden for $PASHR")
ap.add_argument("--tcp", type=int, help="send NMEA over TCP på denne porten i staden for virtuell seriellport (krevst på Windows)")
a = ap.parse_args()
if a.terreng:
    from testterreng import terrain_h, snow_truth

clients = []
if a.tcp is None:
    try:
        import pty
        m, s = pty.openpty(); port = os.ttyname(s)
    except (ImportError, OSError):
        a.tcp = 7777                                   # Windows: ingen virtuelle seriellportar – bruk TCP
if a.tcp is not None:
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", a.tcp)); srv.listen(4)
    port = f"socket://127.0.0.1:{a.tcp}"
    def accept():
        while True:
            c, _ = srv.accept(); clients.append(c)
    threading.Thread(target=accept, daemon=True).start()
if a.portfil: open(a.portfil, "w").write(port)


def send(data):
    if a.tcp is None:
        os.write(m, data); return
    for c in clients[:]:
        try: c.sendall(data)
        except OSError:
            clients.remove(c)
print("Virtuell GNSS-mottakar på", port,
      "(høgd frå testterreng + fasit-snø)" if a.terreng else "(over terrengbiblioteket, simulert snø)" if a.anlegg else "",
      flush=True)


def cs(x):
    c = 0
    for ch in x: c ^= ord(ch)
    return "%02X" % c


def on_slope(E, N, surf, h):
    """Maskina står på snøflata ved (E, N); antenna sit h meter ut langs normalen.
    surf(E, N) = høgda på snøflata. Returnerer (E, N, høgd) for antenna og hellinga (gE, gN)."""
    d = 1.5
    try:
        gE = (surf(E + d, N) - surf(E - d, N)) / (2 * d)
        gN = (surf(E, N + d) - surf(E, N - d)) / (2 * d)
    except TypeError:  # utanfor terrengmodellen
        gE = gN = 0.0
    k = 1 / math.sqrt(1 + gE * gE + gN * gN)
    return E - h * gE * k, N - h * gN * k, surf(E, N) + h * k, (gE, gN)


def pashr(heading, g):
    """$PASHR med kurs, krenging (+ = høgre side ned) og stamp (+ = fronten opp) frå hellinga g."""
    hr = math.radians(heading)
    along = g[0] * math.sin(hr) + g[1] * math.cos(hr)
    right = g[0] * math.cos(hr) - g[1] * math.sin(hr)
    roll, pitch = -math.degrees(math.atan(right)), math.degrees(math.atan(along))
    body = f"PASHR,{time.strftime('%H%M%S')}.00,{heading:.2f},T,{roll:+.2f},{pitch:+.2f},0.00,0.050,0.050,0.100,1,1"
    return f"${body}*{cs(body)}\r\n".encode()


def inspvaxa(heading, g):
    """Unicore INSPVAXA (UM981) med INS_SOLUTION_GOOD, roll (+ = høgre side ned), pitch (+ = fronten opp) og asimut."""
    from helling import crc32_novatel
    hr = math.radians(heading)
    along = g[0] * math.sin(hr) + g[1] * math.cos(hr)
    right = g[0] * math.cos(hr) - g[1] * math.sin(hr)
    roll, pitch = -math.degrees(math.atan(right)), math.degrees(math.atan(along))
    body = (f"INSPVAXA,COM1,0,80.0,FINESTEERING,0,{time.time() % 604800:.3f},00000000,0000,1;INS_SOLUTION_GOOD,"
            f"INS_RTKFIXED,0,0,0,0,0,0,0,{roll:.6f},{pitch:.6f},{heading % 360:.6f},"
            "0.01,0.01,0.02,0.01,0.01,0.01,0.05,0.05,0.2,0,0")
    return f"#{body}*{crc32_novatel(body.encode()):08x}\r\n".encode()


def dm(val, deg):
    dd = int(val); return f"{dd:0{deg}d}{(val-dd)*60:010.7f}"


def sim_snow(s_, t_):
    """Simulert snødjupne (m) langs (s_) og på tvers (t_) av køyreretninga. Jamn variasjon og eit tynt felt."""
    d = 0.8 + 0.4 * math.sin(s_ / 23.0) * math.sin(t_ / 17.0)
    # tynt felt (0,25 m) med 4 m skrå overgang – ekte snø har ikkje loddrette kantar, og maskina skal ikkje «velte» inn i ein
    w = min(s_ - 40, 60 - s_, t_ - 10, 25 - t_) / 4.0
    if w > 0:
        d += (0.25 - d) * min(1.0, w)
    return max(0.05, d)


class Anlegg:
    """Les terrengbiblioteket (data/terrain) og planlegg lanar over det øvste aktive barmarkslaget."""
    def __init__(self):
        self.root = Path(__file__).resolve().parent / "data" / "terrain"
        self.sig = None; self.lib = None; self.route = None

    def _signature(self):
        try:
            return tuple(sorted((p.parent.name, p.stat().st_mtime_ns) for p in self.root.glob("*/meta.json")))
        except Exception:
            return ()

    def refresh(self):
        sig = self._signature()
        if sig == self.sig:
            return False
        first = self.sig is None; self.sig = sig
        import terrain as T
        self.lib = T.TerrainLibrary(self.root)
        layers = [l for l in self.lib.listing() if l["active"] and l["type"] == "barmark"]
        old = self.route["id"] if self.route else None
        self.route = self._plan(layers[0]) if layers else None
        new = self.route["id"] if self.route else None
        if new != old or first:
            print("Simulator:", f"køyrer over «{self.route['name']}»" if self.route else "ingen aktive terrenglag – står ved Fjellsætra", flush=True)
            return True
        return False

    def _plan(self, l):
        import numpy as np
        g = self.lib._grid(l["id"])
        step = max(1, int(max(l["nx"], l["ny"]) / 400))           # tynn ut store rutenett
        sub = np.asarray(g[::step, ::step])
        r, c = np.nonzero(np.isfinite(sub))
        if len(r) < 10:
            return None
        E = l["x0"] + (c * step + 0.5) * l["dx"]; N = l["y0"] - (r * step + 0.5) * l["dy"]
        # midtpunkt: den gyldige ruta nærast tyngdepunktet (eit bøygd trasé kan ha tyngdepunktet utanfor)
        i0 = int(np.argmin((E - E.mean()) ** 2 + (N - N.mean()) ** 2)); ce, cn = E[i0], N[i0]
        L = 100.0
        for rad in (L * 0.7, L * 0.7):                           # to rundar: retning og senter lokalt rundt midtpunktet
            k = (E - ce) ** 2 + (N - cn) ** 2 < rad ** 2
            w, v = np.linalg.eigh(np.cov(np.vstack([E[k] - E[k].mean(), N[k] - N[k].mean()])))
            u = v[:, 1]                                          # lengderetning (største spreiing)
            p = np.array([-u[1], u[0]])                          # på tvers
            su = (E - ce) * u[0] + (N - cn) * u[1]; sp = (E - ce) * p[0] + (N - cn) * p[1]
            k = (np.abs(su) < L / 2) & (np.abs(sp) < 80)
            ce, cn = ce + p[0] * np.median(sp[k]), cn + p[1] * np.median(sp[k])
        su = (E - ce) * u[0] + (N - cn) * u[1]; sp = (E - ce) * p[0] + (N - cn) * p[1]
        k = (np.abs(su) < L / 2) & (np.abs(sp) < 80)
        lo_p, hi_p = np.percentile(sp[k], [10, 90])              # lanane held seg innanfor den sentrale delen
        L = float(min(L, max(30.0, np.ptp(su[k]))))
        n = int(max(2, min(14, (hi_p - lo_p) / 5.0)))
        mp = (lo_p + hi_p) / 2
        start = np.array([ce, cn]) - u * (L / 2) + p * (mp - (n - 1) * 5.0 / 2)
        return {"id": l["id"], "name": l["name"], "zone": l["zone"], "u": u, "p": p, "start": start, "L": L, "n": n}

    def pos(self, d):
        """Posisjon (lat, lon, s, t) etter d meter køyring i lanar fram og tilbake."""
        R = self.route; L, W, n = R["L"], 5.0, R["n"]
        d = d % (2 * n * (L + W))
        li = int(d // (L + W)); rr = d % (L + W)                  # li: lane nr. i runden (fram og tilbake)
        lane = li if li < n else 2 * n - 1 - li
        side = 1 if li < n - 1 else (-1 if n <= li < 2 * n - 1 else 0)   # kva veg maskina snur
        if rr < L: s_ = rr if li % 2 == 0 else L - rr; t_ = lane * W
        else: s_ = L if li % 2 == 0 else 0; t_ = lane * W + side * min(rr - L, W)
        e, nn = R["start"] + R["u"] * s_ + R["p"] * t_
        lat, lon = utm_inverse(e, nn, R["zone"])
        return lat, lon, s_, t_

    def height(self, lat, lon):
        h = self.lib.height(lat, lon) if self.lib else None
        return h["h"] if h else None


lat0, lon0 = 62.3905, 6.5810
mlat = 111320; mlon = 111320 * math.cos(math.radians(lat0))
L, W, v, hz = 120, 5.0, 2.2, 5
AN = Anlegg() if a.anlegg else None
FASIT = Path(__file__).resolve().parent / "data" / "sim-fasit.json"   # simulert snødjupne der maskina står (til kontrollmåling i test)
last_fasit = 0
def fasit(snow):
    global last_fasit
    if time.time() - last_fasit < 0.5: return
    last_fasit = time.time()
    try:
        FASIT.parent.mkdir(parents=True, exist_ok=True); FASIT.write_text('{"snow": %.3f}' % snow)
    except Exception: pass
last_alt, last_chk = 350.0, 0
t0 = time.time()
while True:
    t = time.time() - t0; d = max(0, t - 8) * v
    q = 5 if 40 < t < 46 else 4
    grad = None
    if AN:
        if time.time() - last_chk > 3:
            last_chk = time.time()
            if AN.refresh():
                t0 = time.time() - 8; d = 0                     # nytt lag: start ny runde der
        if AN.route:
            lat, lon, s_, t_ = AN.pos(d)
            la2, lo2, _, _ = AN.pos(d + 0.5)
            heading = (math.degrees(math.atan2((lo2 - lon) * math.cos(math.radians(lat)), la2 - lat)) + 360) % 360
            h = AN.height(lat, lon)
            if h is not None:
                R = AN.route; zone = R["zone"]
                E0, N0 = utm_forward(lat, lon, zone)
                def surf(E, N):  # snøflata: terreng + simulert snø (s langs u, t langs p)
                    la_, lo_ = utm_inverse(E, N, zone)
                    hh = AN.height(la_, lo_)
                    ds = (E - E0) * R["u"][0] + (N - N0) * R["u"][1]; dt = (E - E0) * R["p"][0] + (N - N0) * R["p"][1]
                    return None if hh is None else hh + sim_snow(s_ + ds, t_ + dt)
                Ea, Na, za, grad = on_slope(E0, N0, surf, a.antenne)
                lat, lon = utm_inverse(Ea, Na, zone)            # antenna, ikkje maskina, blir sendt
                last_alt = za + random.gauss(0, 0.008)
                fasit(sim_snow(s_, t_))
            alt = last_alt                                       # utanfor modellen: SNOWMAN viser UTANFOR TERRENGMODELL
        else:
            lat, lon, alt = 62.3365, 6.7650, 350.0               # Fjellsætra, parkeringsplassen
    else:
        lane = int(d // (L + W)); r = d % (L + W)
        if r < L: y = r if lane % 2 == 0 else L - r; x = lane * W
        else: y = L if lane % 2 == 0 else 0; x = lane * W + (r - L)
        lat = lat0 + y / mlat; lon = lon0 + x / mlon
        heading = 0.0 if (lane % 2 == 0 and r < L) else 180.0 if r < L else 90.0
        if a.terreng:
            E, N = utm_forward(lat, lon, 32)
            Ea, Na, za, grad = on_slope(E, N, lambda e, n: terrain_h(e, n) + snow_truth(e, n), a.antenne)
            fasit(snow_truth(E, N))
            lat, lon = utm_inverse(Ea, Na, 32)
            alt = za + random.gauss(0, 0.008)  # RTK-støy ca. 1 cm
        else:
            alt = 905.31 + 0.01 * math.sin(t)
    lat += random.gauss(0, 0.01) / mlat; lon += random.gauss(0, 0.01) / mlon
    # Som ein ekte mottakar med geoide: høgda i GGA er NN2000, og geoidehøgda er Kartverket-modellen der maskina er.
    # SNOWMAN reknar alltid NN2000 = (høgd + separasjon) − N (v1.6.95). --ellipsoidisk sender som RTK-motoren i
    # SNOWMAN: ellipsoidisk høgd og separasjon 0 – skal gi same snødjupne.
    sep = geoid_n(lat, lon)
    if a.ellipsoidisk and sep is not None:
        alt, sep = alt + sep, 0.0
    body = f"GNGGA,{time.strftime('%H%M%S')}.00,{dm(lat,2)},N,{dm(lon,3)},E,{q},19,0.6,{alt:.3f},M,{sep:.3f},M,1.0,0001"
    send(f"${body}*{cs(body)}\r\n".encode())
    # v1.6.157: GST (standardavvik breidd/lengd/høgd) som ein RTK-mottakar: ca. 1 cm sidevegs og 1,5 cm i høgd ved FIX
    sdh, sdv = (0.008, 0.015) if q == 4 else (0.15, 0.30) if q == 5 else (1.2, 2.5)
    gst = f"GNGST,{time.strftime('%H%M%S')}.00,0.02,{sdh:.3f},{sdh:.3f},0.0,{sdh:.3f},{sdh * 1.1:.3f},{sdv:.3f}"
    send(f"${gst}*{cs(gst)}\r\n".encode())
    if a.helling and grad is not None:
        if a.ins:
            if int(time.time()) != getattr(inspvaxa, "sist", None):   # INSPVAXA 1 = éin gong i sekundet
                inspvaxa.sist = int(time.time())
                send(inspvaxa(heading, grad))
        else:
            send(pashr(heading, grad))
    time.sleep(1 / hz)
