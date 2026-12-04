# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Snødjupne ved skjeret og profil frå sida (v1.6.157).

Skjeret (venstre og høgre ende):
  Éi antenne + helling (IMU eller utrekna) + kurs gir planet maskina står i (snøflata under beltet). Skjeret ligg
  «fram» meter framfor midten av beltet. SNOWMAN reknar at snøflata held fram i same plan fram til skjeret, og
  samanliknar ho med terrenget (barmark) der skjerhjørna er:
      djupne(skjerhjørne) = snøflate(midten) + gE·dE + gN·dN − terreng(skjerhjørne)
  Det SNOWMAN IKKJE veit, er om skjeret er heva, senka eller tilta i forhold til maskina. Tala viser difor snødjupna
  der skjerhjørna er dersom skjeret ligg i same plan som beltet. Ein hellingssensor på skjeret kan seinare gi den
  verkelege skjerstillinga (VEGEN-VIDARE).

  Tala blir rekna i ei linje på tvers av maskina (kvar 0,25 m, ±HALV m) slik at førarskjermen sjølv vel breidda
  (frontskjer full eller innkøyrd).

Profilen (lengdesnitt og tverrsnitt):
  Terreng frå terrengmodellen, lagra snøoverflate frå snøflateminnet og planet maskina står i.

Koordinatar: kurs h i grader frå nord med klokka. Fram = (sin h, cos h), høgre = (cos h, −sin h) i (aust, nord).
"""
import math

HALV = 4.0     # m til kvar side: dekkjer skjer opp til 8 m
STEG = 0.25    # m mellom punkta på tvers


def _pkt(fram, side, h):
    """(aust, nord) i meter for eit punkt «fram» framover og «side» til høgre, med kurs h (grader)."""
    hr = math.radians(h)
    return fram * math.sin(hr) + side * math.cos(hr), fram * math.cos(hr) - side * math.sin(hr)


def _hogder(terr, lat, lon, X, Y):
    r = terr.heights_local(lat, lon, X, Y)
    if r is None:
        return None
    H = r[0]
    return [None if not math.isfinite(float(v)) else float(v) for v in H]


def skjerlinje(terr, lat, lon, surface, g, hdg, fram, side0=0.0):
    """Snødjupne på tvers av maskina der skjeret er. Returnerer dict med x (m frå midtlinja, + = høgre) og d (m, None
    utanfor terrengmodellen), eller None når det ikkje kan reknast (manglar kurs, posisjon eller snøflate).
    (lat, lon) er punktet posisjonen gjeld for; fram og side0 er frå det punktet til midten av skjeret."""
    if lat is None or lon is None or surface is None or hdg is None or fram is None:
        return None
    gE, gN = g if g else (0.0, 0.0)
    n = int(round(2 * HALV / STEG)) + 1
    xs = [round(-HALV + i * STEG, 2) for i in range(n)]
    pts = [_pkt(fram, side0 + x, hdg) for x in xs]
    X = [p[0] for p in pts]
    Y = [p[1] for p in pts]
    H = _hogder(terr, lat, lon, X, Y)
    if H is None:
        return None
    d = []
    for (e, nn), h in zip(pts, H):
        d.append(None if h is None else round(surface + gE * e + gN * nn - h, 3))
    return {"fram": round(float(fram), 2), "hdg": round(float(hdg), 1), "x": xs, "d": d}


def ved(linje, side):
    """Snødjupna i linja ved sideavstanden «side» (m, + = høgre), lineært mellom punkta. None om det manglar."""
    if not linje:
        return None
    xs, ds = linje["x"], linje["d"]
    if side <= xs[0]:
        return ds[0]
    if side >= xs[-1]:
        return ds[-1]
    i = int((side - xs[0]) / STEG)
    i = max(0, min(len(xs) - 2, i))
    a, b = ds[i], ds[i + 1]
    if a is None or b is None:
        return a if b is None else b
    t = (side - xs[i]) / (xs[i + 1] - xs[i])
    return a + (b - a) * t


def profil(terr, surf_at, lat, lon, hdg, surface, g, bak=15, fram=35, tvers=12, steg=1.0):
    """Lengdesnitt (langs kursen, −bak … +fram m) og tverrsnitt (−tvers … +tvers m, + = høgre) gjennom midten av
    maskina. Kvar liste: s (m), ter (terrenghøgd), sno (lagra snøoverflate frå snøflateminnet, None der det ikkje er
    køyrt) og plan (planet maskina står i, når snøflata er kjend). surf_at(lat, lon) → snødjupne-dict eller None.
    v1.6.176: age = alderen på målinga i snøflateminnet (timar, None der det ikkje er målt), så førarskjermen kan vise
    kva som er ferskt og kva som kan ha endra seg."""
    if lat is None or lon is None or hdg is None:
        return None
    gE, gN = g if g else (0.0, 0.0)
    mlat, mlon = 111320.0, 111320.0 * math.cos(math.radians(lat))

    def snitt(ss, langs):
        pts = [_pkt(s, 0.0, hdg) if langs else _pkt(0.0, s, hdg) for s in ss]
        H = _hogder(terr, lat, lon, [p[0] for p in pts], [p[1] for p in pts])
        if H is None:
            return None
        sno, plan, age = [], [], []
        for (e, n), h in zip(pts, H):
            v = a = None
            if h is not None:
                try:
                    r = surf_at(lat + n / mlat, lon + e / mlon)
                    if r is not None:
                        v, a = round(h + r["d"], 3), r.get("ageH")
                except Exception:
                    v = a = None
            sno.append(v)
            age.append(a)
            plan.append(None if surface is None else round(surface + gE * e + gN * n, 3))
        return {"s": ss, "ter": [None if h is None else round(h, 3) for h in H], "sno": sno, "plan": plan, "age": age}

    def bakgrunn(ss, langs):
        """v1.6.205 (eigaren): terrenget ved sida av snittet, berre til ein svak bakgrunn i profilen – langs: 10 og 20 m
        til kvar side, på tvers: 10 og 20 m framfor og bak. {avstand: [høgd eller None]}."""
        ut = {}
        for o in BAKGRUNN:
            pts = [_pkt(s, o, hdg) if langs else _pkt(o, s, hdg) for s in ss]
            try:
                H = _hogder(terr, lat, lon, [p[0] for p in pts], [p[1] for p in pts])
            except Exception:
                H = None
            if H is not None and any(h is not None for h in H):
                ut[str(o)] = [None if h is None else round(h, 2) for h in H]
        return ut

    n_l = int((bak + fram) / steg) + 1
    n_t = int(2 * tvers / steg) + 1
    s_l = [round(-bak + i * steg, 2) for i in range(n_l)]
    s_t = [round(-tvers + i * steg, 2) for i in range(n_t)]
    langs = snitt(s_l, True)
    tv = snitt(s_t, False)
    if langs is None and tv is None:
        return None
    if langs is not None:
        langs["bg"] = bakgrunn(s_l, True)
    if tv is not None:
        tv["bg"] = bakgrunn(s_t, False)
    return {"hdg": round(float(hdg), 1), "surface": None if surface is None else round(surface, 3), "langs": langs, "tvers": tv}


BAKGRUNN = (-20, -10, 10, 20)   # m til sida (langs) / fram og bak (på tvers) for bakgrunnen i profilen
