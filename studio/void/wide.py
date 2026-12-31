"""VOID WIDE: 16:9-Look der viralen @logan.void-Videos (1920x1080, 30 fps).

Echte Raumsonden-Fotos + geraytracete Planeten, große gestaffelte Titel (Wort für Wort zur Stimme),
grauer Nebel statt reinem Schwarz, VHS-Streifen, Staub, weiche Überblendungen, Ton-Hook mit echter Aufnahme.

usage: cd studio && python3 void/wide.py <slug> [--voice] [--still] [--at 1.0,5.5]
"""
import sys, os, json, math, re, subprocess, wave, zlib
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(1)
Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "doku"))
import make_doku as MD
import rt
import duester as DU

W, H, FPS = 1920, 1080, 30
SR = MD.SR
XF = 0.36
SUB_Y = 932


# ------------------------------------------------------------------ Helfer
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def fin(t, t0, d=0.5):
    return ease((t - t0) / d)


def lerp(a, b, u):
    return a + (b - a) * u


def hsh(*a):
    return zlib.crc32(repr(a).encode())


_fonts, _img, _misc = {}, {}, {}


def font(name, size):
    k = (name, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(os.path.join(ROOT, "fonts", name + ".ttf"), size)
    return _fonts[k]


def asset(name, maxw=None):
    """uint8-RGB aus assets/{nasa,tex,buch}."""
    k = (name, maxw)
    if k not in _img:
        for d in ("nasa", "tex", "buch", "meer", "dore"):
            for e in ("", ".jpg", ".png"):
                p = os.path.join(ROOT, "assets", d, name + e)
                if os.path.isfile(p):
                    im = Image.open(p).convert("RGB")
                    if maxw and im.width > maxw:
                        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
                    _img[k] = np.asarray(im)
                    return _img[k]
        raise FileNotFoundError(name)
    return _img[k]


def saturn_ring():
    if "ring" not in _misc:
        p = os.path.join(ROOT, "assets", "tex", "8k_saturn_ring_alpha.png")
        a = np.asarray(Image.open(p).convert("RGBA"), np.float32).mean(0) / 255
        a = cv2.resize(a[None], (2048, 1), interpolation=cv2.INTER_AREA)[0]
        a[:, :3] = np.clip(a[:, :3] * 1.25, 0, 1)
        _misc["ring"] = a.astype(np.float32)
    return _misc["ring"]


def rockmap(seed=3):
    k = ("rock", seed)
    if k not in _misc:
        p = os.path.join(ROOT, "cache", f"rock_{seed}.npy")
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            tmp = f"{p[:-4]}.{os.getpid()}.npy"
            np.save(tmp, rt.rock_map(seed))
            os.replace(tmp, p)
        _misc[k] = np.load(p)
    return _misc[k]


def proj(P, cam, target=(0, 0, 0), fov=30.0, roll=0.0, cx=W / 2, cy=H / 2):
    """3D-Punkte (n,3) → Bildschirm x, y, Tiefe (passend zu rt.planet)."""
    R, U, Fw = rt.basis(cam, target, roll)
    foc = 0.5 * H / math.tan(math.radians(fov) / 2)
    q = np.asarray(P, float) - np.array(cam, float)
    z = q @ Fw
    zz = np.where(np.abs(z) < 1e-3, 1e-3, z)
    return cx + (q @ R) / zz * foc, cy - (q @ U) / zz * foc, z


def llh(lat, lon, spin=0.0, r=1.0):
    """geografische Länge/Breite → Punkt auf der rt-Kugel."""
    a = 2 * math.pi * (-(lon + 180) / 360 - spin)
    la = math.radians(lat)
    return np.array([r * math.cos(la) * math.cos(a), r * math.sin(la), r * math.cos(la) * math.sin(a)])


def cap_ring(center, ang, n=120, r=1.002):
    """Kreis auf der Kugel mit Winkelradius ang um center (Druckwelle, Krater)."""
    c0 = center / np.linalg.norm(center)
    a = np.cross(c0, [0.0, 1.0, 0.0])
    a /= np.linalg.norm(a)
    b = np.cross(c0, a)
    p = np.linspace(0, 2 * np.pi, n)[:, None]
    return (c0 * math.cos(ang) + (a * np.cos(p) + b * np.sin(p)) * math.sin(ang)) * r


def cutout(c, name, x, y, h, gain=1.0, sat=0.6, tint=(1, 1, 1), alpha=1.0):
    """Freisteller (PNG mit Alpha), Mitte x, Oberkante y, Höhe h."""
    k = ("cut", name)
    if k not in _misc:
        _misc[k] = cv2.imread(os.path.join(ROOT, "assets", "nasa", name + ".png"), cv2.IMREAD_UNCHANGED)[..., [2, 1, 0, 3]]
    im = _misc[k]
    s = h / im.shape[0]
    M = np.array([[s, 0, x - s * im.shape[1] / 2], [0, s, y]], np.float32)
    p = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA).astype(np.float32) / 255
    rgb, a = p[..., :3], p[..., 3:] * alpha
    l = rgb.mean(2, keepdims=True)
    c.img = c.img * (1 - a) + (l + (rgb - l) * sat) * np.array(tint, np.float32) * gain * a


def scope(c, wavname, ts, y, amp, v=0.8, win=0.05, x0=0, x1=W, width=2):
    """Oszilloskop-Linie der echten Aufnahme zur Zeit ts (s in der Datei)."""
    k = ("wav", wavname)
    if k not in _misc:
        w = wave.open(os.path.join(ROOT, "assets", "sound", wavname))
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        _misc[k] = (a / np.percentile(np.abs(a), 99.8), w.getframerate())
    a, sr = _misc[k]
    n = 640
    q = np.interp((ts + np.linspace(-win / 2, win / 2, n)) * sr, np.arange(len(a)), a, left=0, right=0)
    x = np.linspace(x0, x1, n)
    e = np.sin(np.linspace(0, np.pi, n)) ** 0.8
    c.poly(np.stack([x, y - np.clip(q, -1.3, 1.3) * amp * e], 1), v, width, glow=0.8)


def noise2(w, h, scale, seed):
    """weiches Rauschen 0..1 (Oktaven), gecacht."""
    k = ("n2", w, h, scale, seed)
    if k not in _misc:
        rng = np.random.default_rng(seed)
        o, amp, tot = np.zeros((h, w), np.float32), 1.0, 0.0
        s = scale
        while s > 2 and amp > 0.04:
            g = rng.random((max(2, int(h / s) + 3), max(2, int(w / s) + 3)), np.float32)
            o += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
            tot += amp
            amp *= 0.52
            s /= 2
        o /= tot
        o = (o - o.min()) / (o.max() - o.min())
        _misc[k] = o
    return _misc[k]


# ------------------------------------------------------------------ Leinwand
class C:
    def __init__(self):
        self.lab = []
        self.img = np.zeros((H, W, 3), np.float32)
        self.S = None
        self.t = 0.0

    # --- Flächen / Licht
    def fog(self, x=960, y=460, r=900, rgb=(0.15, 0.15, 0.17), gain=1.0, ry=None):
        k = ("fog", int(x) // 4, int(y) // 4, int(r) // 4, ry)
        if k not in _misc:
            yy, xx = np.mgrid[0:H // 8, 0:W // 8].astype(np.float32) * 8
            d = ((xx - x) / r) ** 2 + ((yy - y) / (ry or r * 0.7)) ** 2
            _misc[k] = cv2.resize(np.exp(-d * 1.4), (W, H), interpolation=cv2.INTER_LINEAR)
            if len(_misc) > 60:
                for kk in [q for q in _misc if isinstance(q, tuple) and q[0] == "fog" and q != k][:20]:
                    del _misc[kk]
        self.img += _misc[k][..., None] * np.array(rgb, np.float32) * gain

    def glow(self, x, y, r, rgb=(1, 1, 1), gain=1.0, pw=2.0):
        if gain < 0.004:
            return
        R = int(r * 3)
        x0, x1, y0, y1 = int(max(0, x - R)), int(min(W, x + R)), int(max(0, y - R)), int(min(H, y + R))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2) / r
        g = np.exp(-d ** pw) if pw != 1 else 1 / (1 + (d * 3) ** 2) * np.clip(1.5 - d / 2, 0, 1)
        self.img[y0:y1, x0:x1] += g[..., None] * np.array(rgb, np.float32) * gain

    def flare(self, x, y, s=1.0, gain=1.0, rgb=(1.0, 0.96, 0.9)):
        """Sonne/Lichtpunkt mit Hof und feinem Streifen."""
        self.glow(x, y, 26 * s, rgb, 1.5 * gain)
        self.glow(x, y, 110 * s, rgb, 0.55 * gain, 1)
        self.glow(x, y, 330 * s, (0.6, 0.62, 0.7), 0.22 * gain, 1)
        yy = np.arange(H, dtype=np.float32)
        xx = np.arange(W, dtype=np.float32)
        v = np.exp(-((yy - y) / (2.2 * s)) ** 2)
        h = np.exp(-np.abs(xx - x) / (300 * s))
        self.img += (v[:, None] * h[None])[..., None] * np.array([0.65, 0.75, 1.0], np.float32) * 0.5 * gain

    def dim(self, a):
        self.img *= (1 - a)

    def over(self, ra, gain=1.0, sat=1.0, tint=None, alpha=1.0, gamma=None):
        rgb, a = ra
        if gamma:
            rgb = np.power(np.clip(rgb, 0, None), gamma)
        if sat != 1.0:
            l = rgb.mean(2, keepdims=True)
            rgb = l + (rgb - l) * sat
        if tint is not None:
            rgb = rgb * np.array(tint, np.float32)
        self.img = self.img * (1 - a[..., None] * alpha) + rgb * gain * alpha

    def blur(self, s):
        if s > 0.3:
            self.img = cv2.GaussianBlur(self.img, (0, 0), s)

    # --- Fotos
    def photo(self, name, zoom=1.0, fx=0.5, fy=0.5, gain=1.0, sat=0.55, tint=None, gamma=1.0, mode="over", alpha=1.0,
              box=None, soft=0.0, rot=0.0, crop=None, dst=(960, 540), black=0.0, fit="cover", inv=False, blur=0):
        """Foto formatfüllend (fit=cover) oder als weiches Feld (box=(w,h), soft=Feder px).
        fx,fy = Bildpunkt, der auf dst liegt. mode: over | add. black = Schwarzpunkt."""
        im = asset(name)
        if crop:
            ih, iw = im.shape[:2]
            im = im[int(crop[1] * ih):int(crop[3] * ih), int(crop[0] * iw):int(crop[2] * iw)]
        ih, iw = im.shape[:2]
        bw, bh = box if box else (W, H)
        s0 = max(bw / iw, bh / ih) if fit == "cover" else min(bw / iw, bh / ih)
        s = s0 * zoom
        # passende Verkleinerungsstufe (gegen Flimmern)
        lv = max(0, int(math.floor(math.log2(1 / s)))) if s < 1 else 0
        k = ("mip", name, crop, lv, blur)
        if k not in _img:
            m = im if lv == 0 else cv2.resize(im, (max(2, iw >> lv), max(2, ih >> lv)), interpolation=cv2.INTER_AREA)
            _img[k] = cv2.GaussianBlur(m, (0, 0), blur) if blur else m
        m = _img[k]
        q = m.shape[1] / iw
        a = math.radians(rot)
        c_, s_ = math.cos(a) * s / q, math.sin(a) * s / q
        cx, cy = fx * m.shape[1], fy * m.shape[0]
        if box is None and fit == "cover" and rot == 0 and dst == (960, 540):  # nie über den Rand
            hw, hh = W / 2 / (s / q), H / 2 / (s / q)
            cx = clamp(cx, hw, max(hw, m.shape[1] - hw))
            cy = clamp(cy, hh, max(hh, m.shape[0] - hh))
        M = np.array([[c_, -s_, dst[0] - c_ * cx + s_ * cy], [s_, c_, dst[1] - s_ * cx - c_ * cy]], np.float32)
        p = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT).astype(np.float32) / 255
        if box or fit != "cover" or rot or dst != (960, 540):
            k2 = ("one", m.shape[:2])
            if k2 not in _img:
                _img[k2] = np.full(m.shape[:2], 255, np.uint8)
            inside = cv2.warpAffine(_img[k2], M, (W, H), flags=cv2.INTER_LINEAR).astype(np.float32) / 255
        else:
            inside = None
        if inv:
            p = 1 - p
            if inside is not None:
                p *= inside[..., None]
        if black:
            p = np.clip((p - black) / (1 - black), 0, 1)
        if gamma != 1.0:
            p = np.power(p, gamma)
        l = p @ np.array([0.3, 0.59, 0.11], np.float32)
        p = l[..., None] + (p - l[..., None]) * sat
        if tint is not None:
            p = p * np.array(tint, np.float32)
        mask = np.ones((H, W), np.float32) if inside is None else inside
        if box:
            k3 = ("box", bw, bh, dst, soft)
            if k3 not in _misc:
                b = np.zeros((H // 4, W // 4), np.float32)
                f = soft * 0.9
                x0, x1 = (dst[0] - bw / 2 + f) / 4, (dst[0] + bw / 2 - f) / 4
                y0, y1 = (dst[1] - bh / 2 + f) / 4, (dst[1] + bh / 2 - f) / 4
                b[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = 1
                if soft:
                    b = cv2.GaussianBlur(b, (0, 0), soft / 8)
                _misc[k3] = cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR)
            mask = mask * _misc[k3]
        mask = mask[..., None] * alpha
        if mode == "add":
            self.img += p * gain * mask
        else:
            self.img = self.img * (1 - mask) + p * gain * mask

    # --- Sterne
    def stars(self, n=420, seed=1, gain=0.7, dx=0.0, dy=0.0, tw=True, z=0.0, size=1.0):
        rng = np.random.default_rng(seed)
        x, y = rng.random(n) * (W + 200) - 100, rng.random(n) * (H + 200) - 100
        m = rng.random(n) ** 5
        par = 0.4 + 0.6 * rng.random(n)
        x = (x + dx * par + 100) % (W + 200) - 100
        y = (y + dy * par + 100) % (H + 200) - 100
        if z:
            x, y = 960 + (x - 960) * (1 + z * par), 540 + (y - 540) * (1 + z * par)
        lay = np.zeros((H, W), np.float32)
        ph = rng.random(n) * 6.28
        for i in range(n):
            b = (0.18 + 0.82 * m[i]) * gain * (0.85 + 0.15 * math.sin(self.t * 2.3 + ph[i]) if tw else 1)
            _dot(lay, x[i], y[i], (0.9 + 1.3 * m[i]) * size, b)
        self.img += lay[..., None] * np.array([0.95, 0.96, 1.0], np.float32)

    def warp(self, t, speed=0.5, n=500, seed=4, gain=0.8, cx=960, cy=540):
        rng = np.random.default_rng(seed)
        a = rng.random(n) * 6.283
        r0 = 0.06 + rng.random(n) * 1.1
        z = (rng.random(n) - t * speed) % 1.0
        lay = np.zeros((H, W), np.uint8)
        for i in range(n):
            zz = z[i] * 0.95 + 0.05
            r1, r2 = r0[i] / zz * 260, r0[i] / (zz + 0.03 + 0.05 * speed) * 260
            if r2 > 1400:
                continue
            p1 = (int((cx + math.cos(a[i]) * r2) * 16), int((cy + math.sin(a[i]) * r2) * 16))
            p2 = (int((cx + math.cos(a[i]) * r1) * 16), int((cy + math.sin(a[i]) * r1) * 16))
            cv2.line(lay, p1, p2, int(clamp((1 - zz) * 1.2 * gain) * 255), 1 if zz > 0.35 else 2, cv2.LINE_AA, 4)
        self.img += (lay.astype(np.float32) / 255)[..., None]

    # --- Linien (weiß, additiv)
    def poly(self, pts, v=0.7, width=2, rgb=(1, 1, 1), closed=False, glow=0.0):
        p = np.asarray(pts, np.float32)
        if len(p) < 2:
            return
        mg = int(width) + (36 if glow else 4)
        X0, Y0 = int(max(0, p[:, 0].min() - mg)), int(max(0, p[:, 1].min() - mg))
        X1, Y1 = int(min(W, p[:, 0].max() + mg)), int(min(H, p[:, 1].max() + mg))
        if X1 - X0 < 2 or Y1 - Y0 < 2:
            return
        lay = np.zeros((Y1 - Y0, X1 - X0), np.uint8)
        q = np.round((np.clip(p, -4000, 6000) - (X0, Y0)) * 16).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(lay, [q], closed, 255, int(width), cv2.LINE_AA, 4)
        a = lay.astype(np.float32) * (v / 255)
        if glow:
            h_, w_ = a.shape
            sm = cv2.resize(a, (max(2, w_ // 4), max(2, h_ // 4)), interpolation=cv2.INTER_AREA)
            a = a + cv2.resize(cv2.GaussianBlur(sm, (0, 0), 4), (w_, h_)) * glow
        reg = self.img[Y0:Y1, X0:X1]
        for c_ in range(3):
            reg[..., c_] += a * rgb[c_]

    def line(self, x0, y0, x1, y1, v=0.7, width=2, u=1.0, **k):
        if u > 0.002:
            self.poly([(x0, y0), (lerp(x0, x1, u), lerp(y0, y1, u))], v, width, **k)

    def circle(self, x, y, r, v=0.7, width=2, u=1.0, ry=None, a0=-90, rot=0.0, **k):
        if u <= 0.004:
            return
        a = np.radians(a0) + np.linspace(0, 2 * np.pi * min(1, u), max(12, int(160 * u)))
        ry = r if ry is None else ry
        px, py = np.cos(a) * r, np.sin(a) * ry
        c_, s_ = math.cos(rot), math.sin(rot)
        self.poly(np.stack([x + px * c_ - py * s_, y + px * s_ + py * c_], 1), v, width, **k)

    def dot(self, x, y, r=6, v=1.0, rgb=(1, 1, 1), glow=0.4):
        R = int(r * 1.8 + 3)
        x0, x1, y0, y1 = max(0, int(x) - R), min(W, int(x) + R + 1), max(0, int(y) - R), min(H, int(y) + R + 1)
        if x1 > x0 and y1 > y0 and v > 0.004:
            yy, xx = np.ogrid[y0:y1, x0:x1]
            d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
            self.img[y0:y1, x0:x1] += (np.clip(r + 0.6 - d, 0, 1) * v)[..., None] * np.array(rgb, np.float32)
        if glow:
            self.glow(x, y, r * 4, rgb, glow * v, 1)

    def dots(self, x, y, r, v, rgb=(1, 1, 1)):
        """viele Punkte (Arrays)."""
        lay = np.zeros((H, W), np.float32)
        x, y = np.asarray(x), np.asarray(y)
        r = np.broadcast_to(r, x.shape)
        v = np.broadcast_to(v, x.shape)
        for i in range(len(x)):
            _dot(lay, x[i], y[i], r[i], v[i])
        self.img += lay[..., None] * np.array(rgb, np.float32)

    # --- Text
    def label(self, text, x, y, size=30, v=0.85, anchor="mm", fname="RobotoCondensed-300", track=0.0, rgb=(1, 1, 1), shadow=0.5):
        if v <= 0.01 or not text:
            return
        a, ox, oy = text_mask(text, size, fname, track)
        ax = {"l": 0, "m": 0.5, "r": 1}[anchor[0]]
        ay = {"a": 0, "m": 0.5, "b": 1}[anchor[1]]
        self.lab.append((a, x - ax * a.shape[1], y - ay * a.shape[0], v, np.array(rgb, np.float32) * 0.93, shadow))   # erst nach dem Düster-Look zeichnen, bleibt lesbar

    def title(self):
        """Titel an dieser Stelle der Ebenen zeichnen (dann verdeckt Späteres ihn)."""
        draw_titles(self.img, self.S.t0 + self.t, only=self.S.k)
        self.S.title_done = True


def _dot(lay, x, y, r, v):
    if x < -9 or y < -9 or x > W + 9 or y > H + 9:
        return
    R = int(r * 1.8 + 2)
    x0, x1, y0, y1 = int(x) - R, int(x) + R + 1, int(y) - R, int(y) + R + 1
    x0, x1, y0, y1 = max(0, x0), min(W, x1), max(0, y0), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    reg = lay[y0:y1, x0:x1]
    np.maximum(reg, np.clip(r + 0.6 - d, 0, 1) * v, out=reg)


def text_mask(text, size, fname="Montserrat-300", track=0.0):
    k = ("txt", text, size, fname, track)
    if k not in _misc:
        f = font(fname, size)
        pad = int(size * 0.35) + 4
        if track:
            ws = [f.getlength(c) + size * track for c in text]
            wd = int(sum(ws) - size * track) + 2 * pad
        else:
            wd = int(f.getlength(text)) + 2 * pad
        asc, desc = f.getmetrics()
        im = Image.new("L", (wd, asc + desc + 2 * pad), 0)
        d = ImageDraw.Draw(im)
        if track:
            x = pad
            for c, w_ in zip(text, ws):
                d.text((x, pad), c, font=f, fill=255)
                x += w_
        else:
            d.text((pad, pad), text, font=f, fill=255)
        _misc[k] = np.asarray(im, np.float32) / 255
    return _misc[k], 0, 0


def put(img, a, x, y, v, rgb, shadow=0.6, blur=0.0, grad=None):
    """Maske a weiß mit weichem Schlagschatten auf img legen."""
    h, w = a.shape
    M = np.array([[1, 0, x], [0, 1, y]], np.float32)
    x0, y0 = int(math.floor(x)) - 24, int(math.floor(y)) - 24
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + w + 52), min(H, y0 + h + 52)
    if X1 <= X0 or Y1 <= Y0:
        return
    M[0, 2] -= X0
    M[1, 2] -= Y0
    m = cv2.warpAffine(a, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
    if blur > 0.3:
        m = cv2.GaussianBlur(m, (0, 0), blur)
    reg = img[Y0:Y1, X0:X1]
    if shadow:
        sh = cv2.GaussianBlur(m, (0, 0), 5)
        sh = np.roll(np.roll(sh, 5, 0), 5, 1) + cv2.GaussianBlur(m, (0, 0), 14) * 0.5
        reg *= 1 - np.clip(sh, 0, 1)[..., None] * v * shadow
    c = rgb
    if grad is not None:
        g = np.interp(np.arange(X0, X1), [x, x + w], grad).astype(np.float32)
        c = rgb[None, None] * g[None, :, None]
    mm = np.clip(m, 0, 1)[..., None] * v
    reg[:] = reg * (1 - mm) + c * mm


# ------------------------------------------------------------------ Titel
TITLES = []


def build_titles(shots, story):
    """title=[(text, size, x, y, trigger|sek, opts?), ...]; opts: n (n-tes Wort), out, track, font, count=(a,b,dauer,fmt), anchor
    shot["title_out"] = Sekunden nach Shot-Ende (überlappt in den nächsten Shot) oder negative Zahl = früher."""
    out = []
    for k, s in enumerate(shots):
        sh = story.SHOTS[k]
        S_ = Sh(s)
        for it in sh.get("title", []):
            text, size, x, y, trig = it[:5]
            o = it[5] if len(it) > 5 else {}
            if isinstance(trig, str):
                on = s["t0"] + S_.w(trig, o.get("n", 0)) - 0.05
            else:
                on = s["t0"] + trig
            off = s["t0"] + o["out"] if "out" in o else s["t1"] + sh.get("title_out", 0.15)
            out.append(dict(k=k, text=text, size=size, x=x, y=y, on=on, off=off, o=o))
    return out


def draw_titles(img, T, only=None, skip=()):
    for q in TITLES:
        if (only is not None and q["k"] != only) or q["k"] in skip:
            continue
        if not (q["on"] <= T < q["off"] + 0.4):
            continue
        o = q["o"]
        d = o.get("fade", 0.32)
        a = min(fin(T, q["on"], d), 1 - fin(T, q["off"], 0.38))
        if a < 0.01:
            continue
        text = q["text"]
        if "count" in o:
            v0, v1, du, fmt = o["count"]
            uu = 1 - (1 - clamp((T - q["on"]) / du)) ** 3
            text = fmt(lerp(v0, v1, uu))
        m, _, _ = text_mask(text, q["size"], o.get("font", "Montserrat-300"), o.get("track", 0.0))
        pad = int(q["size"] * 0.35) + 4
        an = o.get("anchor", "l")
        x = q["x"] - {"l": pad, "m": m.shape[1] / 2, "r": m.shape[1] - pad}[an]
        rise = (1 - fin(T, q["on"], 0.5)) * 14
        put(img, m, x + (T - q["on"]) * o.get("drift", 3.0), q["y"] - m.shape[0] / 2 + rise, a * o.get("v", 1.0),
            np.array(o.get("rgb", (0.97, 0.97, 0.98)), np.float32) * (1.0 if only is None else 1.6), 0.75, blur=(1 - a) * 5, grad=(0.80, 1.0))


# ------------------------------------------------------------------ Shot-Infos
class Sh:
    def __init__(self, s):
        self.k, self.t0, self.t1 = s["k"], s["t0"], s["t1"]
        self.dur = self.t1 - self.t0
        self.words = [w for ln in s["lines"] for w in ln["words"]]
        self.title_done = False

    def w(self, word, nth=0):
        """lokale Zeit, zu der das Wort gesprochen wird."""
        k = 0
        for w_, a, b in self.words:
            if word.lower() in w_.lower():
                if k == nth:
                    return a - self.t0
                k += 1
        raise KeyError(f"Shot {self.k}: Wort '{word}' (#{nth}) nicht gefunden in {[w[0] for w in self.words]}")

    def end(self, word, nth=0):
        k = 0
        for w_, a, b in self.words:
            if word.lower() in w_.lower():
                if k == nth:
                    return b - self.t0
                k += 1
        raise KeyError(word)


# ------------------------------------------------------------------ Untertitel
def sub_chunks(lines, lower):
    """Satzteile: an Satzzeichen trennen, lange Teile ausgewogen halbieren."""
    out = []
    for ln in lines:
        words = ln["words"]
        subw = ln["sub"].split()
        if ln["sub"] != ln["say"]:
            if len(subw) == len(words):          # „2022“ statt „Zweitausend…“: gleiche Wortzahl → echte Wortzeiten
                words = [(w, x[1], x[2]) for w, x in zip(subw, words)]
            else:
                st = (ln["t1"] - ln["t0"]) / len(subw)
                words = [(w, ln["t0"] + i * st, ln["t0"] + (i + 1) * st) for i, w in enumerate(subw)]
        first, cur, parts, zu = True, [], [], []
        for w, a, b in words:
            ww = re.sub(r"\[[^\]]*\]", "", w)
            clean = re.sub(r"[.,;:!?…\"„“»«]+$|^[\"„“»«]+", "", ww).strip()
            if re.fullmatch(r"\d+\.", ww):                # „9. Oktober“: kein Satzende
                cur.append((ww, a, b))
                first = False
                continue
            if clean in ("–", "-", ""):
                if cur:
                    parts.append(cur)
                    cur = []
                continue
            if first and clean.lower() in lower:
                clean = clean.lower()
            first = bool(re.search(r"[.!?…:]$", ww))
            cur.append((clean, a, b))
            if re.search(r"[.,;:!?…]$", ww):
                parts.append(cur)
                cur = []
                if first:
                    zu.append(id(parts[-1]))
        if cur:
            parts.append(cur)
        # sehr kurze Teile zusammenziehen
        merged = []
        satz = getattr(globals().get("STORY"), "SUB_SATZ", False)      # True: nie über ein Satzende hinweg zusammenziehen
        vor = None
        for p in parts:
            if merged and not (satz and vor in zu) and len(" ".join(x[0] for x in merged[-1] + p)) <= 34 and p[0][1] - merged[-1][-1][2] < 0.28:
                merged[-1] = merged[-1] + p
            else:
                merged.append(p)
            vor = id(p)
        for p in merged:
            n = max(1, math.ceil(len(" ".join(x[0] for x in p)) / 50))
            tgt = len(" ".join(x[0] for x in p)) / n
            cur, L = [], 0
            for x in p:
                if cur and L + len(x[0]) / 2 > tgt and n > 1 and x[0] != "Loch":     # „Schwarzes Loch“ nie trennen
                    out.append(cur)
                    cur, L = [], 0
                    n -= 1
                cur.append(x)
                L += len(x[0]) + 1
            if cur:
                out.append(cur)
    res = []
    for i, c in enumerate(out):
        a = c[0][1] - 0.06
        b = c[-1][2] + 0.45
        if i + 1 < len(out):
            b = min(b, out[i + 1][0][1] - 0.06)
        res.append((a, b, " ".join(x[0] for x in c)))
    return res


def draw_sub(img, T):
    for a, b, text in SUBS:
        if a <= T < b:
            m, _, _ = text_mask(text, 46, "RobotoCondensed-300", 0.0)
            v = min(fin(T, a, 0.08), 1 - fin(T, b - 0.07, 0.07)) * 0.95
            hw = m.shape[1] / 2 + 60       # weicher dunkler Grund, damit es auch auf hellen Bildern lesbar ist
            kx = ("band", int(hw) // 40)
            if kx not in _misc:
                yy, xx = np.mgrid[-130:130, 0:W].astype(np.float32)
                _misc[kx] = (np.exp(-(yy / 62) ** 2) / (1 + np.exp((np.abs(xx - W / 2) - hw) / 38)))[..., None] * 0.62
            img[SUB_Y - 130:SUB_Y + 130] *= 1 - _misc[kx] * v
            put(img, m, W / 2 - m.shape[1] / 2, SUB_Y - m.shape[0] / 2, v, np.array([0.93, 0.93, 0.94], np.float32), 0.85)
            return


# ------------------------------------------------------------------ Frame
def _static():
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.70)) ** 2)
    vig = (1 - 0.62 * np.clip(d - 0.38, 0, 1) ** 1.35)[..., None]
    grain = [cv2.resize(rng.normal(0, 0.011, (H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
             for _ in range(6)]
    return vig, grain


def vhs(img, T):
    """leise waagerechte Störstreifen + Staub."""
    for j in range(7):
        per = 0.9 + 0.23 * j
        b = int(T / per + j * 0.37)
        rng = np.random.default_rng(b * 131 + j)
        if rng.random() < 0.45:
            continue
        u = (T / per + j * 0.37) % 1
        y = rng.random() * H + (u - 0.5) * rng.uniform(-60, 60)
        h = rng.integers(3, 16)
        x0 = rng.uniform(-0.2, 0.7) * W
        w = rng.uniform(0.2, 1.0) * W
        y0, x0i, x1i = int(y), int(max(0, x0)), int(min(W, x0 + w))
        if 0 <= y0 < H - h and x1i > x0i + 10:
            n = x1i - x0i
            r = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / 120.0).astype(np.float32)
            img[y0:y0 + h, x0i:x1i] += (r * math.sin(math.pi * u) * rng.uniform(0.02, 0.055))[None, :, None]
    rng = np.random.default_rng(99)
    n = 26
    x, y, vx, vy, ph = rng.random(n) * W, rng.random(n) * H, rng.normal(0, 22, n), rng.normal(-8, 14, n), rng.random(n) * 6.28
    for i in range(n):
        a = 0.5 + 0.5 * math.sin(T * 1.1 + ph[i])
        if a > 0.4:
            X, Y = (x[i] + vx[i] * T) % W, (y[i] + vy[i] * T) % H
            y0, y1, x0, x1 = int(max(0, Y - 5)), int(min(H, Y + 6)), int(max(0, X - 6)), int(min(W, X + 7))
            yy, xx = np.ogrid[y0:y1, x0:x1]
            img[y0:y1, x0:x1] += (np.exp(-(((xx - X) / 2.1) ** 2 + ((yy - Y) / 1.5) ** 2)) * (a - 0.4) * 0.75)[..., None]


def tonwert(img):
    return 1 - np.exp(-1.12 * img - 0.35 * img * img)       # weiche Lichter


def shot_img(k, T, roh=False):
    c = C()
    c.S = SHS[k]
    c.S.title_done = False
    c.t = T - c.S.t0
    sh = STORY.SHOTS[k]
    sh["vis"](c, clamp(c.t / c.S.dur), c.t, c.S)
    if roh:
        return c.img
    return DU.licht(c.img, LICHT[k], c.t, clamp(c.t / c.S.dur), T), c.S.title_done, c.lab


def frame(i):
    T = i / FPS
    k = 0
    while k + 1 < len(SHS) and T >= SHS[k].t1:
        k += 1
    img, done, lab = shot_img(k, T)
    lab = [(1.0, q) for q in lab]
    skip = {k} if done else set()
    s = SHS[k]
    # Überblendung mittig auf dem Schnitt; "cut" = harter Schnitt
    if k + 1 < len(SHS) and T > s.t1 - XF and not STORY.SHOTS[k + 1].get("cut"):
        wgt = ease((T - (s.t1 - XF)) / XF)
        im2, d2, l2 = shot_img(k + 1, T)
        lab = [(1 - wgt, q) for _, q in lab] + [(wgt, q) for q in l2]
        img = img * (1 - wgt) + im2 * wgt
        if d2:
            skip.add(k + 1)
    if k > 0 and STORY.SHOTS[k].get("cut"):   # Schlag-Zoom + kurzer Blitz nach hartem Schnitt
        dt = T - s.t0
        if dt < 0.3:
            z = 1 + 0.06 * (1 - dt / 0.3) ** 2
            M = np.array([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]], np.float32)
            img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR) * (1 + 0.5 * (1 - dt / 0.3) ** 3)
    vig, grain = STATIC
    img = np.clip(img, 0, 1.6)
    sm = cv2.resize(img, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    hi = np.clip(sm - 0.30, 0, None)
    bl = cv2.GaussianBlur(sm, (0, 0), 9) * 0.16 + cv2.GaussianBlur(hi, (0, 0), 4) * 0.45
    img = img + cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR)
    img = DU.farbe(tonwert(img), T, LICHT[k]["sat"])
    m = float(img[::16, ::16].mean())
    mx = getattr(STORY, "BLITZ", 0.22)
    if m > mx:                                              # Blitze zähmen: kurz hell, aber nie ein weißer Bildschirm
        img *= (mx / m) ** 0.75
    vhs(img, T)
    img *= vig
    for w, (a, x, y, v, rgb, sh) in lab:
        put(img, a, x, y, v * w, rgb, sh)
    draw_titles(img, T, skip=skip)
    draw_sub(img, T)
    img = img + grain[i % 6]
    f0 = getattr(STORY, "FADE_OUT", 0.25)
    if T > TOTAL - f0:
        img = img * clamp((TOTAL - T) / f0)
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def init(slug):
    global STORY, SHS, SUBS, STATIC, TITLES, TOTAL, LICHT
    STORY = MD.load_story(slug)
    P = json.load(open(os.path.join(ROOT, "cache", slug, "plan16.json")))
    SHS = [Sh(s) for s in P["shots"]]
    TOTAL = P["total"]
    SUBS = sub_chunks([ln for s in P["shots"] for ln in s["lines"]], set(STORY.LOWER.split()))
    TITLES = build_titles(P["shots"], STORY)
    STATIC = _static()
    f = os.path.join(ROOT, "cache", slug, "licht.json")
    LICHT = json.load(open(f)) if os.path.exists(f) else None


def licht_messen(slug):
    """Belichtung pro Szene festlegen (eigener Prozess je Lauf, danach lesen alle licht.json)"""
    init(slug)
    return DU.messen(slug, ROOT, SHS, STORY.SHOTS, lambda k, T: shot_img(k, T, roh=True), tonwert)


def frame_bytes(i):
    return frame(i).tobytes()


# ------------------------------------------------------------------ Ton
def decode(p):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                        capture_output=True).stdout, np.float32).copy()


def voice_track(story, work):
    """Stimme holen, Tempo, zu lange Pausen kürzen, Ton-Pausen (hold) einfügen → (audio, shots, total)."""
    mp3, lines = MD.narrate(story, work)
    f = getattr(story, "TEMPO", 1.0)
    if abs(f - 1) > 1e-3:
        o = mp3.replace(".mp3", f"_t{int(round(f * 100))}.wav")
        if not os.path.exists(o):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", f"atempo={f}", o], check=True)
        mp3 = o
        for ln in lines:
            ln["words"] = [(w, a / f, b / f) for w, a, b in ln["words"]]
    v = decode(mp3)
    cap = getattr(story, "MAX_PAUSE", 0.62)
    n_l = [len(sh["lines"]) for sh in story.SHOTS]
    shot_of = [k for k, n in enumerate(n_l) for _ in range(n)]
    flat = [(li, wi) for li, ln in enumerate(lines) for wi in range(len(ln["words"]))]
    env = np.abs(v)
    parts, shift, pos = [], 0.0, 0.0
    lead = getattr(story, "LEAD", 0.12)
    parts.append(np.zeros(int(lead * SR), np.float32))
    a0 = max(0.0, lines[0]["words"][0][1] - 0.06)
    pos, shift = a0, lead - a0
    new = [list(ln["words"]) for ln in lines]
    for q, (li, wi) in enumerate(flat):
        w, a, b = lines[li]["words"][wi]
        new[li][wi] = (w, a + shift, b + shift)
        if q + 1 == len(flat):
            continue
        l2, w2 = flat[q + 1]
        a2 = lines[l2]["words"][w2][1]
        hold = 0.0
        if shot_of[l2] != shot_of[li]:
            hold = story.SHOTS[shot_of[li]].get("hold", 0.0)
        gap = a2 - b
        cut = max(0.0, gap - cap)
        if cut > 0.02 or hold:
            mid = b + min(gap, cap) * 0.55
            parts.append(v[int(pos * SR):int(mid * SR)])
            parts.append(np.zeros(int(hold * SR), np.float32))
            pos = mid + cut
            shift += hold - cut
    parts.append(v[int(pos * SR):])
    for p in parts:   # Knackser an Schnittstellen vermeiden
        n = min(220, len(p) // 2)
        if n:
            p[:n] *= np.linspace(0, 1, n)
            p[-n:] *= np.linspace(1, 0, n)
    audio = np.concatenate(parts)
    shots, li = [], 0
    for k, sh in enumerate(story.SHOTS):
        ls = []
        for q in range(len(sh["lines"])):
            ln = lines[li]
            ls.append(dict(sub=ln["sub"], say=ln["say"], words=new[li], t0=new[li][0][1], t1=new[li][-1][2]))
            li += 1
        shots.append(dict(k=k, lines=ls))
    for a, b in zip(shots, shots[1:]):
        t = b["lines"][0]["t0"] - 0.16 + story.SHOTS[b["k"]].get("lead", 0.0)
        a["t1"] = b["t0"] = t
    shots[0]["t0"] = 0.0
    total = shots[-1]["lines"][-1]["t1"] + story.SHOTS[-1].get("tail", 1.0)
    shots[-1]["t1"] = total
    return audio, shots, total


def _add(buf, x, at, g=1.0):
    i = int(at * SR)
    if i < 0:
        x, i = x[-i:], 0
    k = min(len(x), len(buf) - i)
    if k > 0:
        buf[i:i + k] += x[:k] * g


def sub_drop(f0=95, f1=34, d=1.5):
    t = np.arange(int(d * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.6) * np.minimum(1, t / 0.004)


def mix(voice, shots, total, story, out):
    rng = np.random.default_rng(5)
    n = int(total * SR) + 1
    vo = np.zeros(n, np.float32)
    vo[:min(n, len(voice))] = voice[:n]
    vo = vo / (np.abs(vo).max() + 1e-9) * 0.88
    fx = np.zeros(n, np.float32)
    S_ = [Sh(s) for s in shots]
    for k, s in enumerate(S_):
        if k:
            _add(fx, MD.lowpass(MD.sfx("whoosh", rng), 1900), s.t0 - 0.45, 0.16)
        if story.SHOTS[k].get("cut"):
            _add(fx, sub_drop(), s.t0, 0.42)
    on = {}
    for q in build_titles(shots, story):
        on.setdefault(q["k"], []).append(q)
    for k, L in on.items():
        q = max(L, key=lambda z: z["size"])     # der große Titel bekommt den tiefen Schlag
        _add(fx, sub_drop(80, 36, 1.2), q["on"], 0.26)
        _add(fx, MD.lowpass(MD.sfx("swell", rng), 2400), q["on"] - 0.9, 0.08)
    if hasattr(story, "audio"):
        story.audio(fx, vo, S_, total, _add, SR)
    m = vo + fx
    m /= max(1.0, np.abs(m).max() / 0.97)
    raw = out.replace(".wav", "_raw.wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(m, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac",
                    "2", out], check=True)


# ------------------------------------------------------------------ main
def main():
    a = sys.argv[1:]
    slug = a[0]
    story = MD.load_story(slug)
    work = os.path.join(ROOT, "cache", slug)
    os.makedirs(work, exist_ok=True)
    voice, shots, total = voice_track(story, work)
    json.dump(dict(shots=shots, total=total), open(os.path.join(work, "plan16.json"), "w"), indent=1)
    nw = sum(len(ln["words"]) for s in shots for ln in s["lines"])
    print(f"{len(shots)} shots, {total:.1f}s, {nw} Wörter", flush=True)
    for s in shots:
        print(f"  {s['k']:02d} {s['t0']:6.2f}-{s['t1']:6.2f}  {s['lines'][0]['sub'][:70]}", flush=True)
    global TITLES
    build_titles(shots, story)   # prüft alle Trigger-Wörter
    wav = os.path.join(work, "mix16.wav")
    mix(voice, shots, total, story, wav)
    if "--voice" in a:
        return
    from multiprocessing import Pool
    procs = int(os.environ.get("VOID_PROCS", "4"))
    if "--patch" not in a:
        with Pool(1) as pool:
            pool.apply(licht_messen, (slug,))
    if "--still" in a or "--at" in a:
        init(slug)
        if "--at" in a:
            ts = [float(x) for x in a[a.index("--at") + 1].split(",")]
        else:
            ts = []
            for s in SHS:
                fr = getattr(story, "STILL", {}).get(s.k, (0.35, 0.85) if s.dur > 3.4 else (0.75,))
                ts += [s.t0 + s.dur * f for f in fr]
        with Pool(procs, initializer=init, initargs=(slug,)) as pool:
            ims = pool.map(frame, [int(t * FPS) for t in ts], chunksize=1)
        cols = 4
        rows = math.ceil(len(ims) / cols)
        sw, shh = 640, 360
        sheet = Image.new("RGB", (sw * cols, (shh + 4) * rows))
        d = ImageDraw.Draw(sheet)
        for i, im in enumerate(ims):
            x, y = (i % cols) * sw, (i // cols) * (shh + 4)
            sheet.paste(Image.fromarray(im).resize((sw - 4, shh)), (x, y))
            d.text((x + 6, y + 4), f"{ts[i]:.1f}s", fill=(255, 220, 0))
        sheet.save(os.path.join(work, "stills.jpg"), quality=88)
        for i, im in enumerate(ims):
            Image.fromarray(im).save(os.path.join(work, f"still_{i:02d}.jpg"), quality=92)
        print("stills ->", os.path.join(work, "stills.jpg"), len(ims))
        return
    nf = int(total * FPS)
    out = os.path.join(ROOT, "videos", slug, f"{slug}.mp4")
    patch = "--patch" in a      # --patch 72,76[,80,83 …]: nur diese Sekunden ersetzen (Länge unverändert)
    if patch:
        q = [int(float(x) * FPS) for x in a[a.index("--patch") + 1].split(",")]
        wahl = [i for p0, p1 in zip(q[::2], q[1::2]) for i in range(p0, min(p1, nf))]
        old = os.path.join(work, "master_alt.mp4")
        os.replace(out, old)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-x264-params", "aq-mode=3:aq-strength=1.0", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with Pool(procs, initializer=init, initargs=(slug,)) as pool:
        if patch:       # nur die gewählten Bilder neu, der Rest kommt aus dem alten Master
            dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", old, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            neu, da = pool.imap(frame_bytes, wahl, chunksize=4), set(wahl)
            for i in range(nf):
                b = dec.stdout.read(W * H * 3)
                if i in da:
                    b = next(neu)
                if len(b) < W * H * 3:
                    raise SystemExit(f"alter Master endet bei frame {i}, erwartet {nf}")
                ff.stdin.write(b)
            dec.wait()
        else:
            for i, b in enumerate(pool.imap(frame_bytes, range(nf), chunksize=4)):
                ff.stdin.write(b)
                if i % 300 == 0:
                    print(f"  frame {i}/{nf}", flush=True)
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    # Handy-Kopie < 50 MB (2-Pass)
    kb = int(min(5200, 46 * 8 * 1000 / total - 128))
    ip = out.replace(".mp4", "_handy.mp4")
    log = os.path.join(work, "2pass")
    base = ["ffmpeg", "-v", "error", "-y", "-i", out, "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kb}k", "-pix_fmt",
            "yuv420p", "-x264-params", "aq-mode=3:aq-strength=1.0:deblock=-1,-1", "-passlogfile", log]
    subprocess.run(base + ["-pass", "1", "-an", "-f", "null", "-"], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0", "-b:a", "128k", "-movflags", "+faststart", ip], check=True)
    print("DONE", out, os.path.getsize(ip) // 1000000, "MB Handy-Kopie")


if __name__ == "__main__":
    main()
