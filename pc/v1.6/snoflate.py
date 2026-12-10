# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Snøflateminne: målt snøoverflate frå tidlegare køyring, brukt til å estimere snødjupna framfor maskina.

Kvar gong SNOWMAN har ei gyldig snødjupne (RTK FIX, kalibrert, inne i terrengmodellen), blir høgda på snøoverflata
(NN2000, der maskina står) lagra i ei rute på 1 × 1 m saman med tidspunktet. Nyaste måling i ruta gjeld.

Modell: etter planering følgjer snøoverflata den STORE forma på terrenget (bakken, hellinga), men ikkje dei små
formene (bekkar, groper, kular), som blir fylte eller skorne vekk. Difor:
    Tg(x)  = glatta terreng (snitt av barmarkshøgda innanfor ±6 m)
    r      = snøoverflate − Tg   (blir lagra for kvar måling, varierer lite og jamt)
    estimert snødjupne(x) = interpolert r(x) + Tg(x) − terreng(x)
På ein jamn bakke er dette same som å interpolere snødjupna. Over eit gjenfylt bekkefar (terreng under Tg) blir
djupna større, oppå ein kul (terreng over Tg) mindre – sjølv om ein berre har køyrt på kvar side av forma.
(Å interpolere sjølve overflata direkte vart prøvd og forkasta: i bratt bakke blir det store feil framfor maskina.)

Kvar rute hugsar også overflata frå FØRRE besøk (eit besøk = målingar med under 2 t mellomrom). Då kan HUD-en vise
kor mykje overflata har endra seg sidan førre preparering (nysnø, setning, snø flytt av skjeret), og «sist målt her»
når den direkte målinga manglar (t.d. utan RTK FIX).

Alt herifrå er ESTIMAT og skal alltid visast merka som det, med alder. Nysnø, vind og setningar etter siste
køyring er ikkje med. Simulerte målingar (testmodus) blir lagra merka som test og berre brukte i testmodus.
Data: data/snoflate.json (høyrer til anlegget, ikkje i git).
"""
import json, math, os, threading, time
from pathlib import Path

from terrain import utm_forward, utm_inverse

KEEP_DAYS = 60         # ruter eldre enn dette blir sletta (v1.6.211: 60, før 7 – «Siste trakking» etter lange opphald)
BLK = 32               # v1.6.193: blokkstorleik (m) i den romlege indeksen
R = 8.0                # søkjeradius for interpolasjonen (m)
NEAR = 6.0             # næraste måling må vere innanfor dette (m)
MIN_PTS = 3            # minst så mange ruter med måling innanfor R
SMOOTH = 6             # glatta terreng: snitt innanfor ±SMOOTH m (prøvar kvar 2. m)
VISIT_GAP = 2 * 3600
# v1.6.112: rimeleg snølag (overflate − glatta terreng). Utanfor dette er målinga feil (t.d. gammal høgd før
# geoide/kalibrering, FLOAT-hopp) – blir ikkje lagra og ikkje brukt. Gav høge «tappar» i 3D-terrenget (28.10).
R_MIN, R_MAX = -1.5, 6.0
# v1.6.115: snøflata i 3D viser berre samanhengande område med minst så mange ruter (8-naboskap). Eit ekte spor etter
# ei tråkkemaskin er fleire meter breitt; små klynger på 1–5 ruter var feilmålingar frå testane 28.10 (1,6–6 m «snø»
# ved huset, falske FIX med Reach RS+) og gav tappar i 3D sjølv etter grensa i v1.6.112.
MIN_CLUSTER = 12


def plausible(surface, tg):
    return surface is not None and tg is not None and R_MIN <= surface - tg <= R_MAX   # målingar med lengre mellomrom enn dette i same rute = nytt besøk (ny preparering)


# v1.6.217 (feltlogg 10.12.2026: hol på 1–5 s i posisjonane under køyring med Flate «Siste trakking»): tunge løkker
# her køyrer i nettlesar-førespurnader og heldt Python-låsen (GIL), så tråden som les mottakaren ikkje kom til.
# Kvar YIELD_N-te rute gir dei andre trådane slepp.
YIELD_N = 2000

NEIGH_MAX = 0.5   # m – største skilnad mot snittet av naboane (same som 3D-visinga i v1.6.112)


def drop_small_clusters(items, min_size=None):
    """Behald berre ruter som passar med naboane (overflate innanfor NEIGH_MAX av snittet av 8-naboane, minst 2 naboar)
    og som ligg i samanhengande område (8-naboskap) med minst min_size ruter. items = [(nøkkel, celle)]."""
    min_size = MIN_CLUSTER if min_size is None else min_size
    surf = {k: c[0] for k, c in items}
    for _ in range(3):                      # nokre rundar: når ein feil fell bort, kan naboen hans også vise seg å vere feil
        drop = []
        for i, ((z, e, n), h) in enumerate(surf.items()):
            if i % YIELD_N == 0:
                time.sleep(0)               # v1.6.217: slepp lesinga av mottakaren til (GIL) – sjå YIELD_N
            nb = [surf[q] for q in ((z, e + de, n + dn) for de in (-1, 0, 1) for dn in (-1, 0, 1) if de or dn) if q in surf]
            if len(nb) < 2 or abs(h - sum(nb) / len(nb)) > NEIGH_MAX:
                drop.append((z, e, n))
        if not drop:
            break
        for k in drop:
            del surf[k]
    keys = set(surf)
    keep, seen = set(), set()
    for i, k in enumerate(keys):
        if i % YIELD_N == 0:
            time.sleep(0)
        if k in seen:
            continue
        comp, stack = [], [k]
        seen.add(k)
        while stack:
            z, e, n = stack.pop()
            comp.append((z, e, n))
            for de in (-1, 0, 1):
                for dn in (-1, 0, 1):
                    q = (z, e + de, n + dn)
                    if q in keys and q not in seen:
                        seen.add(q)
                        stack.append(q)
        if len(comp) >= min_size:
            keep.update(comp)
    return [(k, c) for k, c in items if k in keep]


def zone_of(lon):
    return 33 if lon >= 12 else 32


def smooth_terrain(z, E, N, terrain_height):
    """Snitt av barmarkshøgda i eit 13 × 13 m kvadrat (49 punkt) rundt punktet, eller None."""
    s = n = 0
    for de in range(-SMOOTH, SMOOTH + 1, 2):
        for dn in range(-SMOOTH, SMOOTH + 1, 2):
            la, lo = utm_inverse(E + de, N + dn, z)
            t = terrain_height(la, lo)
            if t is not None:
                s += t["h"]
                n += 1
    return s / n if n >= 25 else None


# v1.6.181: glatta terreng (49 terrengoppslag) blir hugsa per 1 m-rute. Profilet spurde etter det for 74 punkt kvart
# 0,3 s (over 3600 oppslag), og då vart lesinga av mottakaren forseinka med opptil 10 s (feltlogg 01.12.2026).
_TG = {}
_TG_MAX = 200000


def _tg_cell(z, e, n, terrain_height):
    """Glatta terreng i midten av ruta (e, n), hugsa til terrengmodellen blir endra."""
    gen = getattr(getattr(terrain_height, "__self__", None), "gen", None)
    k = (z, e, n, gen)
    v = _TG.get(k, False)
    if v is False:
        if len(_TG) > _TG_MAX:
            _TG.clear()
        v = smooth_terrain(z, e + 0.5, n + 0.5, terrain_height)
        _TG[k] = v
    return v


def smooth_terrain_fast(z, E, N, terrain_height):
    """Glatta terreng ved (E, N): bilineært mellom midtpunkta i dei fire næraste rutene (kvar hugsa). Det glatta
    terrenget er eit snitt over 13 × 13 m, så skilnaden mot full utrekning i punktet er nokre millimeter."""
    x, y = E - 0.5, N - 0.5
    e0, n0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - e0, y - n0
    a = _tg_cell(z, e0, n0, terrain_height); b = _tg_cell(z, e0 + 1, n0, terrain_height)
    c = _tg_cell(z, e0, n0 + 1, terrain_height); d = _tg_cell(z, e0 + 1, n0 + 1, terrain_height)
    if a is None or b is None or c is None or d is None:
        return smooth_terrain(z, E, N, terrain_height)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


class SnowSurface:
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.Lock()
        self.cells = {}        # (sone, E, N) -> [overflate_m, tid_s, test, glatta_terreng_m, førre_overflate, førre_tid]
        self.dirty = False
        self.saved = 0.0
        # v1.6.193: romleg indeks – blokker på BLK × BLK m: (sone, E//BLK, N//BLK) -> sett av rutenøklar. Kart, 3D og
        # oppsummering les berre blokkene dei treng (før: gjennomgang av alle ruter, 1–5 s ved 500 000 ruter).
        self.blk = {}
        self._n = -1
        self._load()

    def _index(self):
        """Indeksen (under lock). Blir bygd på nytt når talet på ruter ikkje stemmer (lasta, tømt eller sett utanfrå)."""
        if self._n != len(self.cells):
            b = {}
            for k in self.cells:
                b.setdefault((k[0], k[1] // BLK, k[2] // BLK), set()).add(k)
            self.blk = b
            self._n = len(self.cells)
        return self.blk

    def _in_box(self, z, E0, E1, N0, N1):
        """Rutenøklar i sone z innanfor [E0, E1] × [N0, N1] (under lock), via blokkene."""
        b = self._index()
        out = []
        for i in range(int(E0) // BLK, int(E1) // BLK + 1):
            for j in range(int(N0) // BLK, int(N1) // BLK + 1):
                ks = b.get((z, i, j))
                if ks:
                    out.extend(ks)
        return out

    def start_saver(self, every=30):
        """v1.6.193: lagring i eigen tråd – ikkje i tråden som tek imot GNSS (lagringa tek over eitt sekund når minnet er
        stort, og posisjonen hakka)."""
        def run():
            while True:
                time.sleep(every)
                try:
                    self.save(force=True)
                except Exception:
                    pass
        threading.Thread(target=run, daemon=True, name="snoflate-lagring").start()

    def _load(self):
        try:
            d = json.loads(self.path.read_text("utf-8"))
            lim = time.time() - KEEP_DAYS * 86400
            for k, v in d.get("cells", {}).items():
                z, e, n = (int(x) for x in k.split(","))
                if v[1] >= lim and len(v) >= 4:
                    prev = (float(v[4]), float(v[5])) if len(v) >= 6 and v[4] is not None else (None, None)
                    self.cells[(z, e, n)] = [float(v[0]), float(v[1]), bool(v[2]), float(v[3]), *prev]
        except FileNotFoundError:
            pass
        except Exception:
            self.cells = {}

    def save(self, force=False):
        """Lagre til fil (høgst kvart 30. sekund, eller med force)."""
        if not self.dirty or (not force and time.time() - self.saved < 30):
            return
        lim = time.time() - KEEP_DAYS * 86400
        with self.lock:   # under lås berre ein kopi (verdiane blir aldri endra på staden – add lagar ny liste)
            snap = list(self.cells.items())
            self.dirty = False
            self.saved = time.time()
        old = [k for k, v in snap if v[1] < lim]
        if old:
            with self.lock:   # ta bort gamle ruter (som ikkje har fått ny måling i mellomtida)
                for k in old:
                    c = self.cells.get(k)
                    if c is not None and c[1] < lim:
                        del self.cells[k]
                        ks = self.blk.get((k[0], k[1] // BLK, k[2] // BLK))
                        if ks is not None:
                            ks.discard(k)
                if self._n >= 0:
                    self._n = len(self.cells)
            old = set(old)
            snap = [(k, v) for k, v in snap if k not in old]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(self.path.name + ".tmp")
        # v1.6.193: skriv i bolkar på 5 000 ruter. json.dumps slepper ikkje GIL-en, så éin stor dumps stoppa GNSS-tråden
        # i fleire tidels sekund; i bolkar får dei andre trådane køyre mellom kvar.
        with open(tmp, "w", encoding="utf-8") as f:
            f.write('{"cells":{')
            for i in range(0, len(snap), 5000):
                part = {f"{k[0]},{k[1]},{k[2]}": [round(v[0], 3), round(v[1]), 1 if v[2] else 0, round(v[3], 3),
                                                  None if v[4] is None else round(v[4], 3), None if v[5] is None else round(v[5])]
                        for k, v in snap[i:i + 5000]}
                f.write(("," if i else "") + json.dumps(part, separators=(",", ":"))[1:-1])
                time.sleep(0)
            f.write("}}")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.path)

    def add(self, lat, lon, surface, terrain_height, test=False, t=None):
        """Lagre målt overflate. Returnerer (endring_m, alder_s) mot overflata ved førre besøk i ruta, eller None."""
        if lat is None or lon is None or surface is None or not math.isfinite(surface):
            return None
        now = t or time.time()
        z = zone_of(lon)
        E, N = utm_forward(lat, lon, z)
        k = (z, int(math.floor(E)), int(math.floor(N)))
        old = self.cells.get(k)
        if old and old[2] != bool(test):
            old = None   # test og ekte blir aldri blanda
        tg = old[3] if old else _tg_cell(z, int(math.floor(E)), int(math.floor(N)), terrain_height)
        if tg is None or not plausible(float(surface), tg):
            return None
        if old and now - old[1] > VISIT_GAP:
            prev = (old[0], old[1])          # ruta var sist køyrd ved ei tidlegare preparering
        elif old:
            prev = (old[4], old[5])          # same besøk: behald førre besøk
        else:
            prev = (None, None)
        with self.lock:
            if k not in self.cells and self._n == len(self.cells):   # ny rute: inn i indeksen
                self.blk.setdefault((k[0], k[1] // BLK, k[2] // BLK), set()).add(k)
                self._n += 1
            self.cells[k] = [float(surface), now, bool(test), tg, *prev]
            self.dirty = True
        return (float(surface) - prev[0], now - prev[1]) if prev[0] is not None else None

    def add_swath(self, lat, lon, hdg, width, surface, terrain_height, test=False, t=None, side_slope=None):
        """v1.6.110: lagre overflata over heile fresbreidda, ikkje berre ruta under antenna.
        Midtruta får den målte overflata. Ruter på tvers (kvar meter ut til ±breidd/2) får same overflate,
        lagd med sidehellinga til det glatta terrenget (snøflata etter planering følgjer den store forma, sjå over).
        Utan kurs (maskina står) blir berre midtruta lagra. Returnerer det same som add() for midtruta.
        v1.6.183: side_slope (m per m mot høgre) = målt sidehelling på maskina (IMU/antenne). Då blir breidda lagra i
        planet maskina står i, ikkje i hellinga til terrenget – rett for vegar på tvers av bratte bakkar."""
        c = self.add(lat, lon, surface, terrain_height, test=test, t=t)
        if hdg is None or not width or width < 1.5 or surface is None or not math.isfinite(surface):
            return c
        z = zone_of(lon)
        E0, N0 = utm_forward(lat, lon, z)
        h = math.radians(hdg)
        rx, ry = math.cos(h), -math.sin(h)          # eining mot høgre, vinkelrett på køyreretninga
        half = width / 2.0
        if side_slope is not None and math.isfinite(side_slope):
            slope = float(side_slope)                # planet maskina står i (målt)
        else:
            tr = smooth_terrain_fast(z, E0 + rx * half, N0 + ry * half, terrain_height)
            tl = smooth_terrain_fast(z, E0 - rx * half, N0 - ry * half, terrain_height)
            if tr is None or tl is None:
                return c
            slope = (tr - tl) / width                # m per m mot høgre (glatta terreng)
        k0 = (z, int(math.floor(E0)), int(math.floor(N0)))
        done = {k0}
        s = 0.5
        while s <= half + 1e-6:
            for o in (s, -s):
                E, N = E0 + rx * o, N0 + ry * o
                k = (z, int(math.floor(E)), int(math.floor(N)))
                if k in done:
                    continue
                done.add(k)
                la, lo = utm_inverse(E, N, z)
                self.add(la, lo, surface + o * slope, terrain_height, test=test, t=t)
            s += 0.5
        return c

    def cells_near(self, lat, lon, half, test=False, max_age_h=24 * KEEP_DAYS):
        """Lagra ruter innanfor ±half m (til snøflata i 3D): liste av [lat, lon, overflate, alder_t, førre_overflate].
        førre_overflate er overflata ved førre preparering (None når ruta berre er køyrd éin gong)."""
        if lat is None or lon is None:
            return []
        z = zone_of(lon)
        E0, N0 = utm_forward(lat, lon, z)
        lim = time.time() - max_age_h * 3600
        with self.lock:
            cs = self.cells
            v = [(k, cs[k]) for k in self._in_box(z, E0 - half - 1, E0 + half + 1, N0 - half - 1, N0 + half + 1)
                 if cs[k][2] == bool(test) and cs[k][1] >= lim and plausible(cs[k][0], cs[k][3]) and abs(k[1] + 0.5 - E0) <= half and abs(k[2] + 0.5 - N0) <= half]
        v = drop_small_clusters(v)
        now = time.time()
        out = []
        for k, c in v:
            la, lo = utm_inverse(k[1] + 0.5, k[2] + 0.5, z)
            out.append([round(la, 7), round(lo, 7), round(c[0], 3), round((now - c[1]) / 3600, 2),
                        None if c[4] is None else round(c[4], 3)])
        return out

    AREA_TTL = 60.0   # v1.6.217: sekund eit svar frå area() blir hugsa (tidlegare spor endrar seg ikkje medan ein køyrer)

    def area(self, s, w, n, e, test=False, max_age_h=72, max_cells=40000, fra=None, til=None):
        """v1.6.217: mellomlagra – same utsnitt (avrunda til 25 m), same tidsvindauge og same minutt gir same svar utan
        ny utrekning. fra/til (sekund): berre ruter målte i dette tidsrommet («Siste trakking»). Ei rute som er køyrd
        på nytt etter til, blir teken med med den førre målinga si om ho er frå tidsrommet."""
        if None in (s, w, n, e):
            return {"cell": 1, "cells": []}
        rd = lambda x: round(x * 4000) / 4000   # ca. 25 m
        key = (rd(s), rd(w), rd(n), rd(e), bool(test), round(max_age_h, 2), max_cells,
               None if fra is None else int(fra), None if til is None else int(til))
        now = time.time()
        c = getattr(self, "_area_c", None)
        if c is None:
            c = self._area_c = {}
        hit = c.get(key)
        if hit and now - hit[0] < self.AREA_TTL:
            return hit[1]
        r = self._area(s, w, n, e, test, max_age_h, max_cells, fra, til)
        if len(c) > 8:
            c.clear()
        c[key] = (now, r)
        return r

    def _area(self, s, w, n, e, test=False, max_age_h=72, max_cells=40000, fra=None, til=None):
        """v1.6.192: tidlegare spor i eit kartutsnitt (lat/lon-boks) til kartet. Ruter yngre enn max_age_h, utan
        feilmålingar (same filter som 3D). Blir slått saman til større ruter (2, 4, 8 … m) når det er mange, så svaret
        aldri blir over max_cells. Returnerer {cell, cells: [[lat, lon, snødjupne, alder_t], …]}; snødjupna er
        overflata minus det glatta terrenget som er lagra i ruta."""
        if None in (s, w, n, e):
            return {"cell": 1, "cells": []}
        z = zone_of((w + e) / 2)
        cs = [utm_forward(la, lo, z) for la in (s, n) for lo in (w, e)]
        E0, E1 = min(c[0] for c in cs) - 1, max(c[0] for c in cs) + 1
        N0, N1 = min(c[1] for c in cs) - 1, max(c[1] for c in cs) + 1
        lim = time.time() - max_age_h * 3600
        if (E1 - E0) * (N1 - N0) > 400e6:   # meir enn 20 × 20 km: ikkje meiningsfullt å teikne ruter
            return {"cell": 1, "cells": [], "for_stort": True}
        if fra is not None:
            lim = max(lim, float(fra))
        with self.lock:
            ks = self._in_box(z, E0, E1, N0, N1)
        # v1.6.217: gjennomgangen skjer i bolkar med låsen kort – tråden som les mottakaren lagrar kvar posisjon i
        # minnet og skal ikkje vente på at heile utsnittet (opptil 80 000 ruter) er gått gjennom
        cs, tb, v = self.cells, bool(test), []
        for i in range(0, len(ks), 5000):
            with self.lock:
                for k in ks[i:i + 5000]:
                    c = cs.get(k)
                    if c is None or c[2] != tb or not (E0 <= k[1] <= E1 and N0 <= k[2] <= N1):
                        continue
                    if til is not None and c[1] > til:
                        # køyrd på nytt etter tidsrommet: bruk den førre målinga om ho er frå tidsrommet
                        if c[5] is None or c[4] is None or not (lim <= c[5] <= til):
                            continue
                        c = [c[4], c[5], c[2], c[3]]
                    if c[1] >= lim and plausible(c[0], c[3]):
                        v.append((k, c))
            time.sleep(0)
        size = 1
        while len(v) / (size * size) > max_cells and size < 64:
            size *= 2
        # v1.6.193: naboskapsfilteret kostar om lag 10 µs per rute. Ved mange ruter (utzooma kart) blir dei slått saman
        # til større ruter, og då krev vi i staden at minst ein firedel av kvar samla rute er målt.
        many = len(v) > 80000
        if not many:
            v = drop_small_clusters(v)
        now = time.time()
        agg = {}
        for k, c in v:
            a = agg.setdefault((k[1] // size, k[2] // size), [0.0, 0, 1e18])
            a[0] += c[0] - c[3]
            a[1] += 1
            a[2] = min(a[2], now - c[1])
        out = []
        need = max(1, size * size // 4) if many else 1
        for (i, j), a in agg.items():
            if a[1] < need:
                continue
            la, lo = utm_inverse((i + 0.5) * size, (j + 0.5) * size, z)
            out.append([round(la, 7), round(lo, 7), round(a[0] / a[1], 2), round(a[2] / 3600, 1)])
        return {"cell": size, "cells": out}

    SIST_GAP_H = 3.0   # v1.6.211: opphald (timar) som skil to trakkingar

    def summary(self, hours, test=False, before=None):
        """v1.6.192: kor mykje tidlegare spor som finst (m², éi 1 m-rute = 1 m²) for kvart val av timar, og den nyaste
        ruta (der det sist vart køyrt) – til Flate-knappen og til å opne 3D der utan GNSS."""
        now = time.time()
        with self.lock:   # v1.6.193: berre ein kopi under lås – GNSS-tråden ventar ikkje på utrekninga
            snap = list(self.cells.items())
        v = [(k, c[1]) for k, c in snap if c[2] == bool(test) and plausible(c[0], c[3])]
        areas = {str(h): sum(1 for _, t in v if t >= now - h * 3600) for h in hours}
        last = None
        if v:
            k, t = max(v, key=lambda x: x[1])
            la, lo = utm_inverse(k[1] + 0.5, k[2] + 0.5, k[0])
            last = {"lat": round(la, 7), "lon": round(lo, 7), "age_h": round((now - t) / 3600, 2)}
        # v1.6.211 (eigaren: «Siste trakking»): den siste trakkinga før økta som går no (before = start på økta, sekund).
        # Trakkinga er siste samanhengande periode med målingar utan opphald over SIST_GAP_H. Flata blir brukt frå
        # starten av den – også om det er fleire døgn sidan. h = timar tilbake frå no, area = m² frå då til no.
        sist = None
        b = now if before is None else float(before)
        # v1.6.217: ei rute som er køyrd på nytt i økta (tid etter b), tel med den førre tida si – elles fell starten
        # på den siste trakkinga ut der økta køyrer over ho
        ts = sorted((c[1] if c[1] < b else c[5] for k, c in snap
                     if c[2] == bool(test) and plausible(c[0], c[3]) and (c[1] < b or (c[5] is not None and c[5] < b))),
                    reverse=True)
        if ts:
            start = ts[0]
            for t in ts[1:]:
                if start - t > self.SIST_GAP_H * 3600:
                    break
                start = t
            sist = {"h": round((now - start) / 3600 + 0.05, 2), "start": round(start), "slutt": round(ts[0]),
                    "area": sum(1 for _, t in v if t >= start)}
        return {"areas": areas, "last": last, "sist": sist}

    def at(self, lat, lon, terrain_height, test=False, max_age_h=72):
        """Estimert snødjupne akkurat her frå lagra overflate (til «sist målt her» når målinga manglar)."""
        if lat is None or lon is None:
            return None
        z = zone_of(lon)
        E, N = utm_forward(lat, lon, z)
        with self.lock:
            r = self._resid_at(z, E, N, bool(test), time.time() - max_age_h * 3600)
        if r is None:
            return None
        ter = terrain_height(lat, lon)
        tg = smooth_terrain_fast(z, E, N, terrain_height) if ter is not None else None
        if tg is None:
            return None
        return {"d": round(max(0.0, r[0] + tg - ter["h"]), 2), "ageH": round(r[1] / 3600, 1)}

    def stats(self, test=False):
        with self.lock:
            v = [c for c in self.cells.values() if c[2] == bool(test)]
        if not v:
            return {"cells": 0}
        return {"cells": len(v), "newest": max(c[1] for c in v), "oldest": min(c[1] for c in v)}

    def samples(self, test=False, since=None):
        """Alle lagra ruter (til snøkartet): liste av (sone, E, N, overflate, tid, førre_overflate, førre_tid).
        E/N er midten av 1 m-ruta. førre_* er None når ruta berre er køyrd éin gong."""
        with self.lock:
            return [(k[0], k[1] + 0.5, k[2] + 0.5, v[0], v[1], v[4], v[5]) for k, v in self.cells.items()
                    if v[2] == bool(test) and (since is None or v[1] >= since)]

    def clear(self, test=None):
        with self.lock:
            self.cells = {k: v for k, v in self.cells.items() if test is not None and v[2] != bool(test)}
            self._n = -1   # indeksen blir bygd på nytt
            self.dirty = True
        self.save(force=True)

    def _resid_at(self, z, E, N, test, lim):
        """IDW av r = overflate − glatta terreng rundt punktet. Returnerer (r, alder_s) eller None."""
        e0, n0 = int(math.floor(E)), int(math.floor(N))
        r = int(R) + 1
        sw = sh = st = 0.0
        cnt = 0
        near = 1e9
        now = time.time()
        cells = self.cells
        for de in range(-r, r + 1):
            for dn in range(-r, r + 1):
                c = cells.get((z, e0 + de, n0 + dn))
                if c is None or c[2] != test or c[1] < lim or not plausible(c[0], c[3]):
                    continue
                d = math.hypot(e0 + de + 0.5 - E, n0 + dn + 0.5 - N)
                if d >= R:
                    continue
                w = 1.0 / max(d, 0.5) ** 2
                sw += w
                sh += w * (c[0] - c[3])
                st += w * (now - c[1])
                cnt += 1
                near = min(near, d)
        if cnt < MIN_PTS or near >= NEAR:
            return None
        return sh / sw, st / sw

    def ahead(self, lat, lon, hdg, width, terrain_height, test=False, max_age_h=72, cell=2.0):
        """Ruter på 2 × 2 m frå 4 til 40 m framfor maskina, 1,5 × fresbreidda til kvar side (minst 6 m) –
        same mønster som estimatet i førarskjermen. terrain_height(lat, lon) -> {"h": ...} eller None."""
        if lat is None or lon is None or hdg is None:
            return {"cells": [], "summary": None}
        z = zone_of(lon)
        E0, N0 = utm_forward(lat, lon, z)
        h = math.radians(hdg)
        fx, fy = math.sin(h), math.cos(h)
        W = max(6.0, width * 1.5)
        lim = time.time() - max_age_h * 3600
        out = []
        sum_d = cnt = 0
        mn = None
        ages = []
        # v1.6.217: berre lesinga av minnet skjer under lås. Før heldt ahead() låsen medan terrenget vart rekna for
        # 190 punkt, og tråden som les mottakaren (lagrar kvar posisjon i minnet) måtte vente – hol på opptil 5 s.
        pts = []
        s = 4.0
        while s <= 40.0 + 1e-6:
            with self.lock:   # éi rad om gongen – tråden som les mottakaren slepp til mellom radene
                t = -W
                while t <= W + 1e-6:
                    E = E0 + fx * s + fy * t
                    N = N0 + fy * s - fx * t
                    pts.append((s, t, E, N, self._resid_at(z, E, N, test, lim)))
                    t += cell
            time.sleep(0)
            s += cell
        for i, (s, t, E, N, r) in enumerate(pts):
            if i % 20 == 0:
                time.sleep(0)   # slepp lesinga av mottakaren til
            if r is not None:
                clat, clon = utm_inverse(E, N, z)
                ter = terrain_height(clat, clon)
                tg = smooth_terrain_fast(z, E, N, terrain_height) if ter is not None else None
                if tg is not None:
                    d = max(0.0, r[0] + tg - ter["h"])
                    out.append({"lat": round(clat, 7), "lon": round(clon, 7), "d": round(d, 3), "age": round(r[1] / 3600, 1)})
                    if abs(t) <= width / 2 + 1e-6 and 6 <= s <= 30:
                        sum_d += d
                        cnt += 1
                        mn = d if mn is None else min(mn, d)
                        ages.append(r[1])
        summary = {"mean": round(sum_d / cnt, 3), "min": round(mn, 3), "ageH": round(sum(ages) / len(ages) / 3600, 1)} if cnt else None
        return {"cells": out, "summary": summary, "cell": cell, "hdg": hdg}
