# SNOWMAN by Alpindata – Copyright © 2026 Hans Petter Brunstad Sørensen (Alpindata). Alle rettar reserverte. Sjå LICENSE.
"""Rapporten for eitt prepareringsdøgn som PDF: samandrag, kart (per trasé, eller heile området), trasear, økter og
drivstoff. Skriven utan tilleggspakkar (berre numpy, som SNOWMAN alt brukar), så det fungerer offline på alle PC-ar.

Bruk: pdf_bytes = build(rep, machine="Trakkemaskin 1")   – rep frå Drivstoff.report(date, maps=True)
"""
import base64, time, zlib

import numpy as np

A4 = (595.28, 841.89)
M = 42  # marg (pt)
NAVY = (0.04, 0.17, 0.27)
GREY = (0.42, 0.47, 0.52)
ORANGE = (0.85, 0.50, 0.08)


def _t(s):
    """Tekst til PDF (WinAnsi): escape og byt ut teikn som ikkje finst i Helvetica."""
    s = str(s).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    for a, b in (("✓", "OK"), ("⚠", "!"), ("−", "-"), ("≈", "ca. "), ("▾", ""), ("▸", "")):
        s = s.replace(a, b)
    return s.encode("cp1252", "replace")


class Pdf:
    def __init__(self):
        self.pages = []
        self.images = []
        self.new_page()

    def new_page(self):
        self.ops = []
        self.pages.append(self.ops)
        self.y = A4[1] - M

    def text(self, x, y, s, size=10, bold=False, color=(0, 0, 0)):
        self.ops.append(b"BT /%s %.1f Tf %.3f %.3f %.3f rg %.2f %.2f Td (" % (b"F2" if bold else b"F1", size, *color, x, y) + _t(s) + b") Tj ET")

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.6):
        ops = b""
        if fill:
            ops += b"%.3f %.3f %.3f rg " % fill
        if stroke:
            ops += b"%.3f %.3f %.3f RG %.2f w " % (*stroke, lw)
        ops += b"%.2f %.2f %.2f %.2f re %s" % (x, y, w, h, b"B" if fill and stroke else b"f" if fill else b"S")
        self.ops.append(ops)

    def line(self, x1, y1, x2, y2, color=(0.75, 0.78, 0.8), lw=0.5):
        self.ops.append(b"%.3f %.3f %.3f RG %.2f w %.2f %.2f m %.2f %.2f l S" % (*color, lw, x1, y1, x2, y2))

    def circle(self, x, y, r, fill=None, stroke=None, lw=0.6):
        k = 0.5523 * r
        p = b"%.2f %.2f m " % (x + r, y)
        for (a, b_, c, d, e, f) in ((x + r, y + k, x + k, y + r, x, y + r), (x - k, y + r, x - r, y + k, x - r, y),
                                    (x - r, y - k, x - k, y - r, x, y - r), (x + k, y - r, x + r, y - k, x + r, y)):
            p += b"%.2f %.2f %.2f %.2f %.2f %.2f c " % (a, b_, c, d, e, f)
        ops = b""
        if fill:
            ops += b"%.3f %.3f %.3f rg " % fill
        if stroke:
            ops += b"%.3f %.3f %.3f RG %.2f w " % (*stroke, lw)
        self.ops.append(ops + p + (b"B" if fill and stroke else b"f" if fill else b"S"))

    def image(self, rgb, x, y, w, h):
        """rgb: numpy (H, W, 3) uint8. Teikna utan utjamning – biletet er alt i høg oppløysing med mjuke kantar (v1.6.162)."""
        n = len(self.images)
        self.images.append(rgb)
        self.ops.append(b"q %.2f 0 0 %.2f %.2f %.2f cm /Im%d Do Q" % (w, h, x, y, n))

    def need(self, h):
        if self.y - h < M + 20:
            self.new_page()

    def bytes(self, footer):
        objs = []

        def add(b):
            objs.append(b)
            return len(objs)

        f1 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
        f2 = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
        imgs = []
        for im in self.images:
            h, w = im.shape[:2]
            data = zlib.compress(np.ascontiguousarray(im, dtype=np.uint8).tobytes(), 6)
            imgs.append(add(b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length %d >>\nstream\n" % (w, h, len(data)) + data + b"\nendstream"))
        pages_id = len(objs) + 1 + 2 * len(self.pages)
        kids = []
        for i, ops in enumerate(self.pages):
            ops = ops + [b"BT /F1 8 Tf 0.45 0.5 0.55 rg %.2f %.2f Td (" % (M, 22) + _t(footer + f"  ·  side {i + 1} av {len(self.pages)}") + b") Tj ET"]
            content = zlib.compress(b"\n".join(ops))
            c = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(content) + content + b"\nendstream")
            xo = b" ".join(b"/Im%d %d 0 R" % (j, o) for j, o in enumerate(imgs))
            kids.append(add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %.2f %.2f] /Contents %d 0 R /Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> /XObject << %s >> >> >>" % (pages_id, A4[0], A4[1], c, f1, f2, xo)))
        assert add(b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % k for k in kids), len(kids))) == pages_id
        cat = add(b"<< /Type /Catalog /Pages %d 0 R >>" % pages_id)
        out = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
        offs = []
        for i, o in enumerate(objs, 1):
            offs.append(len(out))
            out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offs)
        out += b"trailer\n<< /Size %d /Root %d 0 R /Info << /Title (SNOWMAN rapport) /Producer (SNOWMAN by Alpindata) >> >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, xref)
        return out


# Snødjupne-fargane frå førarskjermen (raud = lite snø … blå = mykje), og «preparert, ikkje målt»
COLORS = [(237, 32, 36), (255, 148, 18), (233, 237, 22), (39, 216, 77), (8, 203, 234), (7, 93, 229)]
NEUTRAL = (127, 178, 214)


def _depth(m, n):
    """Snødjupne-rutenettet (m) frå rapporten, nan = ikkje målt."""
    if not m.get("depth"):
        return None
    v = np.frombuffer(base64.b64decode(m["depth"]), np.uint8)[:n].astype(float)
    v[v == 255] = np.nan
    return v / 50.0


def _paint_depth(img, mask, d, bounds):
    """Farg trakka ruter etter snødjupna (klassar som i førarskjermen); trakka utan måling blir lyseblå."""
    img[mask] = NEUTRAL
    if d is None:
        return False
    ok = mask & np.isfinite(d)
    if not ok.any():
        return False
    cls = np.digitize(d[ok], bounds)
    img[ok] = np.array(COLORS, np.uint8)[np.clip(cls, 0, 5)]
    return True


def _bits(b64, n):
    return np.unpackbits(np.frombuffer(base64.b64decode(b64 or ""), np.uint8))[:n].astype(bool)


def _trase_rgb(m, bounds):
    W, H = m["W"], m["H"]
    ins, cov, alls = (_bits(m.get(k), W * H).reshape(H, W) for k in ("ins", "cov", "covAll"))
    d = _depth(m, W * H)
    d = None if d is None else d.reshape(H, W)
    img = np.full((H, W, 3), 255, np.uint8)
    img[ins] = (214, 222, 228)
    trakka = ins & (alls if m.get("depthSim") else cov)
    has = _paint_depth(img, trakka, d, bounds)
    return np.flipud(img), has  # rad 0 er sørkanten – nord skal vere opp


def _area_rgb(a, bounds):
    W, H = a["W"], a["H"]
    age = np.frombuffer(base64.b64decode(a["age"]), np.uint8)[: W * H].reshape(H, W)
    d = _depth(a, W * H)
    d = None if d is None else d.reshape(H, W)
    img = np.full((H, W, 3), 255, np.uint8)
    has = _paint_depth(img, age != 255, d, bounds)
    return np.flipud(img), has


def _crop(img, cell, pad=6):
    """Skjer bort tomt område rundt (kvite ruter), så kartet blir stort nok å lese."""
    m = (img != 255).any(axis=2)
    if not m.any():
        return img, cell
    r, c = np.where(m)
    r0, r1, c0, c1 = max(r.min() - pad, 0), min(r.max() + pad + 1, img.shape[0]), max(c.min() - pad, 0), min(c.max() + pad + 1, img.shape[1])
    return img[r0:r1, c0:c1], cell


def _scale(pdf, bounds, sim, has):
    """Fargeskala for snødjupna under kartet."""
    x, y = M, pdf.y - 4
    labels = [f"< {bounds[0]:g}"] + [f"{bounds[i]:g}–{bounds[i + 1]:g}" for i in range(4)] + [f"> {bounds[4]:g}"]
    pdf.text(x, y - 9, "Snødjupne (m):", 8, True, NAVY)
    x += 64
    for c, l in zip(COLORS, labels):
        pdf.rect(x, y - 11, 10, 10, fill=tuple(v / 255 for v in c))
        pdf.text(x + 13, y - 9, l, 8)
        x += 52
    pdf.rect(x, y - 11, 10, 10, fill=tuple(v / 255 for v in NEUTRAL))
    pdf.text(x + 13, y - 9, "trakka, ikkje målt", 8)
    pdf.y -= 18
    if sim:
        pdf.text(M, pdf.y - 6, "SIMULERT SNØ (TEST) – ikkje ekte måling.", 8, True, ORANGE)
        pdf.y -= 12
    elif not has:
        pdf.text(M, pdf.y - 6, "Ingen målt snødjupne her (krev RTK FIX, kalibrering og terrengmodell).", 8, False, GREY)
        pdf.y -= 12


UNTRAKKA = (214, 222, 228)
KURVE = np.array((176, 138, 98), float)       # høgdekurver (brunt, som på turkart)
KURVE_TJUKK = np.array((140, 98, 60), float)


def _kurveintervall(h):
    v = h[np.isfinite(h)]
    if v.size < 4:
        return None
    r = float(np.percentile(v, 99) - np.percentile(v, 1))
    return next((iv for iv in (1, 2, 5, 10, 20, 50) if r / iv <= 25), 100)


# v1.6.162 (eigaren: «meir smoothe linjer og område, ikkje firkanta boksar»): karta blir teikna i høg oppløysing med
# mjuke kantar. Trakka område: eit glatt felt rundt kvar rute (gaussisk, s = 0,6 rute) med terskel, så trapper blir
# runda av og ei rad med ruter blir ei jamn stripe. Høgdekurver: jamn linjebreidd med kantutjamning.
RENDER_W = 1300          # pikslar i breidda på kartbiletet (om lag 180 dpi på A4)
RENDER_MAX = 1_700_000   # høgst så mange pikslar per kart (PDF-storleik)
SOFT_S, SOFT_T, SOFT_AA = 0.6, 0.85, 0.15


def _factor(H, W, base=1):
    """Kor mange gonger kvar rute (eller underrute) blir forstørra i biletet."""
    m = max(1, int(np.ceil(RENDER_W / max(W * base, 1))))
    while m > 1 and (H * base * m) * (W * base * m) > RENDER_MAX:
        m -= 1
    return m


def _soft(img, F):
    """Rutebiletet img (kvitt = tomt, UNTRAKKA = trasé, elles farge) → mjuke lag i F× oppløysing:
    (farge, alfa for trakka, alfa for traseen). Fargen er frå næraste trakka rute."""
    H, W = img.shape[:2]
    white = (img == 255).all(axis=2)
    grey = (img == UNTRAKKA).all(axis=2)
    col = ~white & ~grey
    trase = ~white
    key = img.astype(np.int64) @ np.array([65536, 256, 1])
    pal, idx = np.unique(key, return_inverse=True)
    idx = idx.reshape(H, W)
    o = (np.arange(F) + 0.5) / F - 0.5
    fc = np.zeros((H * F, W * F))
    ft = np.zeros((H * F, W * F))
    best = np.zeros((H * F, W * F))
    ci = np.zeros((H * F, W * F), np.int64)
    R = 2
    pc = np.pad(col, R)
    pt = np.pad(trase, R)
    pi = np.pad(idx, R)
    for dr in range(-R, R + 1):
        for dc in range(-R, R + 1):
            wt = np.exp(-((o[:, None] - dr) ** 2 + (o[None, :] - dc) ** 2) / (2 * SOFT_S ** 2))
            wt = np.tile(wt, (H, W))
            sl = (slice(R + dr, R + dr + H), slice(R + dc, R + dc + W))
            mc = np.repeat(np.repeat(pc[sl], F, 0), F, 1)
            w = wt * mc
            fc += w
            ft += wt * np.repeat(np.repeat(pt[sl], F, 0), F, 1)
            upd = w > best
            if upd.any():
                best[upd] = w[upd]
                ci[upd] = np.repeat(np.repeat(pi[sl], F, 0), F, 1)[upd]
    a_col = np.clip((fc - SOFT_T) / SOFT_AA + 0.5, 0, 1)
    a_tr = np.clip((ft - SOFT_T) / SOFT_AA + 0.5, 0, 1)
    k = pal[ci]
    rgb = np.stack([(k >> 16) & 255, (k >> 8) & 255, k & 255], axis=2).astype(float)
    return rgb, a_col, a_tr


def _up(h, m):
    """Bilineær forstørring av høgdene (m×), så kurvene blir jamne."""
    if m <= 1:
        return h
    H, W = h.shape
    ok = np.isfinite(h)
    hf = np.where(ok, h, np.nanmean(h) if ok.any() else 0.0)
    y = np.clip((np.arange(H * m) + 0.5) / m - 0.5, 0, H - 1)
    x = np.clip((np.arange(W * m) + 0.5) / m - 0.5, 0, W - 1)
    y0, x0 = np.floor(y).astype(int), np.floor(x).astype(int)
    y1, x1 = np.minimum(y0 + 1, H - 1), np.minimum(x0 + 1, W - 1)
    wy, wx = (y - y0)[:, None], (x - x0)[None, :]
    out = (hf[np.ix_(y0, x0)] * (1 - wy) * (1 - wx) + hf[np.ix_(y0, x1)] * (1 - wy) * wx
           + hf[np.ix_(y1, x0)] * wy * (1 - wx) + hf[np.ix_(y1, x1)] * wy * wx)
    out[~np.repeat(np.repeat(ok, m, 0), m, 1)] = np.nan
    return out


def _blur3(a):
    p = np.pad(a, 1, mode="edge")
    a = (p[:-2, 1:-1] + p[1:-1, 1:-1] * 2 + p[2:, 1:-1]) / 4
    p = np.pad(a, 1, mode="edge")
    return (p[1:-1, :-2] + p[1:-1, 1:-1] * 2 + p[1:-1, 2:]) / 4


def _bakgrunn(h, px_m, iv=None, px_pt=2.5):
    """Dempa bakgrunn frå terrengmodellen: lys relieffskugge og høgdekurver. h: høgder (nord opp), px_m: meter per pikse,
    px_pt: pikslar per punkt på papiret. Returnerer (rgb, alfa for kurver, alfa for tjukke kurver, intervall)."""
    Hh, Wh = h.shape
    bg = np.full((Hh, Wh, 3), 250.0)
    ok = np.isfinite(h)
    if not ok.any():
        return bg, np.zeros((Hh, Wh)), np.zeros((Hh, Wh)), None
    hf = np.where(ok, h, np.nanmean(h))
    for _ in range(max(1, int(round(0.6 / max(px_m, 1e-3))))):   # jamnar ut støy i terrengmodellen (om lag 1 m)
        hf = _blur3(hf)
        if _ >= 6:
            break
    gy, gx = np.gradient(hf, px_m)                 # rad 0 er nord: gy er endring mot sør
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(315.0), np.radians(45.0)
    shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
    shade = np.clip(shade, 0, 1)
    tone = 244.0 - 34.0 * (1.0 - shade)          # dempa: frå lys grå til nesten kvitt
    bg[ok] = tone[ok, None]
    iv = iv or _kurveintervall(h) or 1
    v = hf / iv
    lvl = np.round(v)
    dz = np.abs(v - lvl) * iv                                  # meter til næraste kurve
    g = np.maximum(np.hypot(gx, gy) * px_m, 1e-6)              # meter per pikse
    d = dz / g                                                 # pikslar til næraste kurve
    minor = np.clip(0.45 * px_pt + 0.5 - d, 0, 1)              # om lag 0,9 pt brei
    major = np.clip(0.85 * px_pt + 0.5 - d, 0, 1) * (np.mod(lvl, 5) == 0)   # om lag 1,7 pt
    minor[~ok] = 0
    major[~ok] = 0
    return bg, minor, major, iv


def _map(pdf, img, cell, title, legend, bg=None):
    """bg (valfritt): {"h": høgder nord opp i u×u underruter, "u": u, "obj": [(kolonne, rad, radius m, namn, symbol)]}
    – kolonne og rad i rutene til img (rad 0 nord)."""
    maxw, maxh = A4[0] - 2 * M, 300.0
    if bg:
        p = int(bg.get("pad") or 0)
        if p:
            img = np.pad(img, ((p, p), (p, p), (0, 0)), constant_values=255)
        m = (img != 255).any(axis=2)
        r, c = np.where(m) if m.any() else (np.array([0, img.shape[0] - 1]), np.array([0, img.shape[1] - 1]))
        pad = max(p, 8)
        r0, r1 = max(r.min() - pad, 0), min(r.max() + pad + 1, img.shape[0])
        c0, c1 = max(c.min() - pad, 0), min(c.max() + pad + 1, img.shape[1])
        img = img[r0:r1, c0:c1]
        u = int(bg.get("u") or 1)
        h = bg.get("h")
        mm = _factor(img.shape[0], img.shape[1], u) if h is not None else 1
        F = u * mm if h is not None else _factor(img.shape[0], img.shape[1])
        Hc, Wc = img.shape[:2]
        px_pt = Wc * F / min(maxw, maxh * Wc / Hc)
        if h is not None:
            h = _up(h[r0 * u:r1 * u, c0 * u:c1 * u], mm)
            back, minor, major, iv = _bakgrunn(h, cell / F, bg.get("iv"), px_pt)
        else:
            back = np.full((Hc * F, Wc * F, 3), 250.0)
            minor = major = np.zeros((Hc * F, Wc * F))
            iv = None
        rgb, a_col, a_tr = _soft(img, F)
        out = back.copy()
        g = 0.5 * np.array(UNTRAKKA, float) + 0.5 * back                  # traseen, ikkje trakka: gjennomsiktig grå
        out = out * (1 - a_tr[..., None]) + g * a_tr[..., None]
        out = out * (1 - a_col[..., None]) + rgb * a_col[..., None]
        for a_, cc, s_ in ((minor, KURVE, 0.75), (major, KURVE_TJUKK, 0.9)):
            a = (a_ * s_ * (1 - 0.4 * a_col))[..., None]
            out = out * (1 - a) + cc * a
        img = np.clip(out, 0, 255).astype(np.uint8)
        cell = cell / F
        obj = [(cx - c0, ry - r0, rm, nm, sym) for cx, ry, rm, nm, sym in bg.get("obj") or []
               if 0 <= cx - c0 <= c1 - c0 and 0 <= ry - r0 <= r1 - r0]
        bg = {"iv": iv, "obj": obj, "sc": F}
    else:
        img, cell = _crop(img, cell)
        F = _factor(img.shape[0], img.shape[1])
        rgb, a_col, a_tr = _soft(img, F)
        out = np.full(rgb.shape, 255.0)
        out = out * (1 - a_tr[..., None]) + np.array(UNTRAKKA, float) * a_tr[..., None]
        out = out * (1 - a_col[..., None]) + rgb * a_col[..., None]
        img = np.clip(out, 0, 255).astype(np.uint8)
        cell = cell / F
    H, W = img.shape[:2]
    k = min(maxw / W, maxh / H)
    w, h = W * k, H * k
    lines = [x for x in legend.split("\n") if x]
    extra = 10 * (len(lines) - 1)
    pdf.need(h + 40 + extra)
    pdf.text(M, pdf.y - 12, title, 11, True, NAVY)
    for i, ln in enumerate(lines):
        pdf.text(M, pdf.y - 25 - 10 * i, ln, 8, False, GREY)
    y = pdf.y - 32 - extra - h
    pdf.image(img, M, y, w, h)
    pdf.rect(M, y, w, h, stroke=(0.6, 0.65, 0.7))
    # målestokk og nord
    mpp = cell / k
    L = next((v for v in (10, 20, 50, 100, 200, 500, 1000, 2000) if v / mpp > 40), 2000)
    pdf.rect(M + 6, y + 6, L / mpp, 3, fill=(0.1, 0.1, 0.1))
    pdf.text(M + 6, y + 12, f"{L} m", 8, True)
    pdf.text(M + w - 24, y + h - 14, "N ^", 9, True)
    if bg:
        kc = k * bg["sc"]                                   # pt per rute i det opphavlege rutenettet
        for cx, ry, rm, nm, sym in bg["obj"]:
            px, py = M + cx * kc, y + h - ry * kc
            rr = max(rm / (cell * bg["sc"]) * kc, 3.2)
            pdf.circle(px, py, rr, fill=(0.86, 0.13, 0.15), stroke=(1, 1, 1), lw=0.8)
            if sym:
                pdf.text(px - 1.9 * len(sym), py - 2.2, sym, 6, True, (1, 1, 1))
            if nm:
                pdf.text(px + rr + 2, py - 2.5, nm, 6.5, True, (0.55, 0.08, 0.1))
    pdf.y = y - 6


def _table(pdf, cols, rows, widths, colors=None):
    """Enkel tabell. cols: overskrifter, rows: lister med tekst, colors: farge per rad (eller None)."""
    x = [M]
    for wd in widths[:-1]:
        x.append(x[-1] + wd)
    pdf.need(30)
    for i, c in enumerate(cols):
        pdf.text(x[i], pdf.y - 11, c, 8.5, True, NAVY)
    pdf.line(M, pdf.y - 15, A4[0] - M, pdf.y - 15, NAVY, 0.8)
    pdf.y -= 17
    for j, r in enumerate(rows):
        pdf.need(16)
        for i, v in enumerate(r):
            s = str(v)
            mx = int(widths[i] / 4.6)
            pdf.text(x[i], pdf.y - 11, s if len(s) <= mx else s[: mx - 1] + "…", 8.5, False, (colors[j] if colors and colors[j] else (0, 0, 0)))
        pdf.line(M, pdf.y - 15, A4[0] - M, pdf.y - 15)
        pdf.y -= 16
    pdf.y -= 8


def _h(pdf, s):
    pdf.need(40)
    pdf.y -= 10
    pdf.text(M, pdf.y - 14, s, 13, True, NAVY)
    pdf.y -= 22


def bakgrunn(m, hoegder=None, objekt=(), typar=None, maks=1_500_000, kant_m=35.0):
    """Bakgrunn til eit rapportkart m (lat0, lon0, x0, y0, cell, W, H). hoegder(lat0, lon0, X, Y) → høgder i lokale meter
    (eller None); objekt: hindringane (lat, lng, radius, name, type). Høgdene blir henta i u×u underruter, rad 0 = nord."""
    if m.get("lat0") is None or not m.get("W"):
        return None
    cell = float(m["cell"])
    p = int(np.ceil(kant_m / cell))                    # kart rundt traseen/området, så ein ser terrenget omkring
    W, H = int(m["W"]) + 2 * p, int(m["H"]) + 2 * p
    x0, y0 = m["x0"] - p * cell, m["y0"] - p * cell
    lat0, lon0 = float(m["lat0"]), float(m["lon0"])
    mx, my = 111320.0 * np.cos(np.radians(lat0)), 111320.0
    u = max(1, min(4, int(np.sqrt(maks / max(W * H, 1)))))
    h = None
    if hoegder:
        xs = x0 + (np.arange(W * u) + 0.5) * cell / u
        ys = y0 + (np.arange(H * u)[::-1] + 0.5) * cell / u      # nord øvst
        X, Y = np.meshgrid(xs, ys)
        h = hoegder(lat0, lon0, X, Y)
        if h is not None and not np.isfinite(h).any():
            h = None
    obj = []
    for o in objekt or ():
        try:
            c = ((o["lng"] - lon0) * mx - x0) / cell
            rs = ((o["lat"] - lat0) * my - y0) / cell
        except (KeyError, TypeError):
            continue
        if -1 <= c <= W + 1 and -1 <= rs <= H + 1:
            sym = ((typar or {}).get(o.get("type")) or ("", "", ""))[2]
            obj.append((c, H - rs, float(o.get("radius") or 1), o.get("name") or "", sym if len(sym) <= 2 else ""))
    if h is None and not obj:
        return None
    if h is None:
        u = 1
    return {"h": h, "u": u, "obj": obj, "pad": p, "iv": _kurveintervall(h) if h is not None else None}


def _bgtekst(bg):
    if not bg:
        return ""
    t = []
    iv = bg.get("iv") or (_kurveintervall(bg["h"]) if bg.get("h") is not None else None)
    if iv:
        t.append(f"Bakgrunn: terrengmodellen, høgdekurver kvar {iv:g} m (tjukk kvar {5 * iv:g} m)")
    if bg.get("obj"):
        t.append("raud prikk: hindring")
    return ("\n" + " · ".join(t) + " · ") if t else ""


def build(rep, machine="", bounds=None, note=None):
    """note: tydeleg merknad øvst og i botnen av kvar side (t.d. «EKSEMPEL – oppdikta data»).
    Kart med m["bg"] (sjå _map) får dempa bakgrunn med høgdekurver og hindringar (v1.6.155)."""
    bounds = list(bounds or [0.3, 0.5, 0.8, 1.2, 1.6])[:5]
    n = lambda v, d=1: "–" if v is None else (f"{v:.{d}f}").replace(".", ",")
    hm = lambda ms: time.strftime("%H:%M", time.localtime(ms / 1000)) if ms else "–"
    mins = lambda m: f"{int(m) // 60} t {int(m) % 60:02d} min"
    sm = lambda m: f"{int(m)} min" if int(m) < 60 else f"{int(m) // 60} t {int(m) % 60:02d} min"
    date = rep["date"]
    d = time.strftime("%d.%m.%Y", time.strptime(date, "%Y-%m-%d"))
    nxt = time.strftime("%d.%m.%Y", time.localtime(time.mktime(time.strptime(date, "%Y-%m-%d")) + 86400))
    pdf = Pdf()
    # Topp
    pdf.rect(0, A4[1] - 78, A4[0], 78, fill=NAVY)
    pdf.text(M, A4[1] - 40, "SNOWMAN", 22, True, (1, 1, 1))
    pdf.text(M, A4[1] - 58, "by Alpindata", 10, True, (0.55, 0.78, 0.94))
    pdf.text(200, A4[1] - 38, f"Rapport – prepareringsdøgn {d} kl. 12 til {nxt} kl. 12", 12, True, (1, 1, 1))
    pdf.text(200, A4[1] - 56, (machine + " · " if machine else "") + "laga " + time.strftime("%d.%m.%Y %H:%M"), 9, False, (0.8, 0.88, 0.94))
    pdf.y = A4[1] - 100
    if note:
        pdf.rect(M, pdf.y - 24, A4[0] - 2 * M, 22, fill=(1.0, 0.93, 0.80), stroke=ORANGE)
        pdf.text(M + 8, pdf.y - 17, note, 10, True, ORANGE)
        pdf.y -= 30
    T = rep["total"]
    _h(pdf, "Samla")
    for s in (
        f"Tid med prep: {mins(T['prepMin'])}   ·   Køyrd: {n(T['km'], 1)} km   ·   Areal køyrt: {n(T['areaDaa'], 1)} daa   ·   Drivstoff fylt: {n(T['litres'], 0)} l",
        f"Snødjupne målt: snitt {n(T['depthAvg'], 2)} m, minst {n(T['depthMin'], 2)} m" if T.get("depthAvg") is not None else "Snødjupne: ikkje målt (krev RTK FIX, kalibrering og terrengmodell)",
    ):
        pdf.text(M, pdf.y - 11, s, 9.5)
        pdf.y -= 15
    if rep["test"]["n"]:
        pdf.text(M, pdf.y - 11, f"TEST/demo: {rep['test']['n']} økt(er), {mins(rep['test']['prepMin'])} – ikkje med i summen. Simulert snø er aldri ekte måling.", 9, True, ORANGE)
        pdf.y -= 15
    # Trasear
    tr = rep.get("trasear") or []
    if tr:
        _h(pdf, f"Trasear ({len(tr)})")
        _table(
            pdf,
            ["Trasé", "Areal", "Preparert", "Tid i traseen", "Sist", "Snødjupne snitt / minst", "Mål"],
            [[t["name"], n(t["areaDaa"]) + " daa", n(t["pct"], 0) + " %" + (f" ({n(t['pctTest'], 0)} % m/TEST)" if t["pctTest"] > t["pct"] else ""),
              sm(t.get("min") or 0) + (f" ({sm(t['minTest'])} TEST)" if (t.get("minTest") or 0) > (t.get("min") or 0) else ""), hm(t["last"]), (n(t["depthAvg"], 2) + " / " + n(t["depthMin"], 2) + " m") if t["depthAvg"] is not None else "–",
              (n(t["target"], 2) + " m") if t.get("target") is not None else "–"] for t in tr],
            [105, 46, 82, 100, 32, 100, 46],
        )
    # Kart
    maps = [t for t in tr if t.get("map")]
    if maps:
        _h(pdf, "Kart per trasé – kvar det er trakka")
        for t in maps:
            img, has = _trase_rgb(t["map"], bounds)
            bg = t["map"].get("bg")
            _map(pdf, img, t["map"]["cell"], f"{t['name']} · {n(t['pct'], 0)} % preparert · {mins(t.get('min') or 0)}",
                 "Farga etter snødjupne der det er trakka · grått: ikkje trakka · " + _bgtekst(bg) + "nord er opp", bg)
            _scale(pdf, bounds, t["map"].get("depthSim"), has)
    elif rep.get("area") and not rep["area"].get("empty"):
        a = rep["area"]
        _h(pdf, "Kart – trakka område")
        parts = a.get("parts") or [a]
        for i, part in enumerate(parts):
            img, has = _area_rgb(part, bounds)
            _map(pdf, img, part["cell"],
                 (f"Område {i + 1} av {len(parts)} · " if len(parts) > 1 else "Heile området som er køyrt · ") + f"{n(part['area'] / 1000, 1)} daa" + (" · TEST" if a.get("onlyTest") else ""),
                 ("Ingen trasear er lagde inn, så kartet viser alt som er køyrt i fresbreidda. " if i == 0 else "")
                 + ("Berre demo/test – ikkje ekte preparering. " if a.get("onlyTest") else "") + "Farga etter snødjupne. " + _bgtekst(part.get("bg")) + "Nord er opp.",
                 part.get("bg"))
            _scale(pdf, bounds, part.get("depthSim"), has)
    # Økter
    ses = rep.get("sessions") or []
    _h(pdf, f"Økter ({len(ses)})")
    if ses:
        _table(pdf, ["Tid", "Maskin", "Prep", "Køyrd", "Fresbreidd", "Areal", "Snødjupne snitt / minst", "Merknad"],
               [[hm(s["start"]) + "–" + hm(s["end"]), s.get("machine") or "", f"{s['prepMin']} min", n(s["km"], 2) + " km", n(s["width"], 1) + " m",
                 n(s["areaDaa"]) + " daa", (n(s["depthAvg"], 2) + " / " + n(s["depthMin"], 2) + " m") if s["depthAvg"] is not None else "–",
                 "TEST" if s["test"] else ""] for s in ses],
               [62, 82, 44, 54, 56, 50, 100, 63], [ORANGE if s["test"] else None for s in ses])
    else:
        pdf.text(M, pdf.y - 11, "Ingen økter dette døgnet.", 9.5)
        pdf.y -= 16
    # Drivstoff
    fu = rep.get("fuel") or []
    _h(pdf, f"Drivstoff ({len(fu)} fylling{'' if len(fu) == 1 else 'ar'})")
    if fu:
        _table(pdf, ["Tid", "Liter", "Full tank", "Motortimar", "Forbruk l/time", "Forbruk l/daa"],
               [[hm(f["t"]), n(f["litres"]), "ja" if f.get("full") else "nei", n(f.get("hours"), 1) if f.get("hours") is not None else "–",
                 n(f.get("lph"), 1), n(f.get("lpdaa"), 2)] for f in fu],
               [70, 70, 70, 80, 100, 100])
    else:
        pdf.text(M, pdf.y - 11, "Ingen fyllingar registrerte dette døgnet.", 9.5)
        pdf.y -= 16
    return pdf.bytes(f"SNOWMAN by Alpindata – rapport {d}" + (f" – {machine}" if machine else "") + (f"  ·  {note}" if note else ""))
