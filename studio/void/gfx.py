"""2D-Grafik für den VOID-Stil (minimal, monochrom, gesperrte Titel, dünne Linien).

Alle Koordinaten in Pixeln des 1080x1920-Hochformats. Eine Szene zeichnet in G:
  g.photo(...), g.sphere(...), g.star(...), g.warp(...), g.line/circle/dot/label(...)
"""
import os, math, functools
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONTS = os.path.join(ROOT, "fonts")
W, H = 1080, 1920
Image.MAX_IMAGE_PIXELS = None


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def fin(t, t0, d=0.6):
    """0→1 weich ab Zeitpunkt t0 über d Sekunden."""
    return ease((t - t0) / d) if d > 0 else float(t >= t0)


def lerp(a, b, x):
    return a + (b - a) * x


@functools.lru_cache(None)
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), int(size))


def asset(name):
    for d in ("assets/nasa", "assets/tex"):
        p = os.path.join(ROOT, d, name)
        if os.path.exists(p):
            return p
        for ext in (".jpg", ".png"):
            if os.path.exists(p + ext):
                return p + ext
    raise FileNotFoundError(name)


# ------------------------------------------------------------------ text
def tracked(text, size, track=0.62, fname="Montserrat-300", sup=0.6):
    """Gesperrter Großbuchstaben-Text als L-Maske. '^' hebt das nächste Wort hoch (Potenzturm)."""
    f0 = font(fname, size)
    # tokens: (char, level)
    toks, lvl = [], 0
    for ch in text:
        if ch == "^":
            lvl += 1
            continue
        if ch == " ":
            lvl = 0
        toks.append((ch, lvl))
    xs, x = [], 0.0
    for ch, l in toks:
        f = font(fname, size * sup ** l)
        xs.append(x)
        adv = f.getlength(ch) + track * size * (sup ** l if l else 1.0)
        x += adv * (1.0 if ch != " " else 0.9)
    wid = int(x - track * size) + 8
    pad = int(size * 0.8) if any(l for _, l in toks) else 0
    asc = int(size * 1.9) + pad
    im = Image.new("L", (max(wid, 2), asc), 0)
    d = ImageDraw.Draw(im)
    y0 = pad + int(size * 0.45)
    for (ch, l), xx in zip(toks, xs):
        f = font(fname, size * sup ** l)
        y = y0 - size * 0.5 * (1 - 0.62 ** l) / 0.38 if l else y0
        d.text((xx + 4, int(y)), ch, font=f, fill=255)
    return im


def wrap_tracked(text, size, maxw=960, **kw):
    words, lines, cur = text.split(" "), [], ""
    for w_ in words:
        cand = (cur + " " + w_).strip()
        if cur and tracked(cand, size, **kw).width > maxw:
            lines.append(cur)
            cur = w_
        else:
            cur = cand
    lines.append(cur)
    ims = [tracked(l, size, **kw) for l in lines]
    lh = int(size * 2.0)
    out = Image.new("L", (max(i.width for i in ims), lh * (len(ims) - 1) + ims[0].height), 0)
    for k, i in enumerate(ims):
        out.paste(i, ((out.width - i.width) // 2, k * lh))
    return out


# ------------------------------------------------------------------ cached sources
@functools.lru_cache(None)
def graded(name, width, sat, crop=None, gamma=1.0):
    im = Image.open(asset(name)).convert("RGB")
    if crop:
        w0, h0 = im.size
        im = im.crop((int(crop[0] * w0), int(crop[1] * h0), int(crop[2] * w0), int(crop[3] * h0)))
    im = im.resize((int(width), int(im.height * width / im.width)), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    L = a @ np.array([0.3, 0.59, 0.11], np.float32)
    a = L[..., None] + sat * (a - L[..., None])
    a = a * np.array([1.0, 0.96, 0.95], np.float32)  # leicht warm wie die Vorlage
    a = np.clip((a - 0.025) / 0.975, 0, 1) ** gamma
    return a


@functools.lru_cache(None)
def soft_mask(w, h, inner=0.45, power=1.0):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    m = 1 - np.clip((d - inner) / (1 - inner), 0, 1)
    return (m * m * (3 - 2 * m)) ** power


@functools.lru_cache(None)
def texture(name, width=2048):
    im = Image.open(asset(name)).convert("RGB")
    im = im.resize((width, width // 2), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255


@functools.lru_cache(None)
def sphere_geo(r):
    R = int(math.ceil(r)) + 2
    y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    d = np.sqrt(x * x + y * y)
    alpha = np.clip(r - d + 0.5, 0, 1)
    nx, ny = x / r, y / r
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
    lat = np.arcsin(np.clip(-ny, -1, 1))
    lon = np.arctan2(nx, nz)
    return R, alpha, nx, ny, nz, lat, lon, d


@functools.lru_cache(None)
def star_sprite(size, streak):
    R = int(size * 14) + 4
    y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
    r2 = x * x + y * y
    core = np.exp(-r2 / (2 * (size * 0.6) ** 2)) * 1.4
    halo = np.exp(-np.sqrt(r2) / (size * 2.2)) * 0.5
    s = core + halo
    if streak:
        s += np.exp(-np.abs(y) / (size * 0.25)) * np.exp(-np.abs(x) / (size * 9)) * 0.8 * streak
        s += np.exp(-np.abs(x) / (size * 0.25)) * np.exp(-np.abs(y) / (size * 3)) * 0.3 * streak
        dg = np.minimum(np.abs(x - y), np.abs(x + y)) / 1.414
        s += np.exp(-dg / (size * 0.2)) * np.exp(-np.sqrt(r2) / (size * 2.5)) * 0.25 * streak
    return R, s


@functools.lru_cache(None)
def warp_field(n=900, seed=3):
    rng = np.random.default_rng(seed)
    return rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 1, n), rng.uniform(0.4, 1.0, n)


@functools.lru_cache(None)
def dust_field(n, seed, x0, y0, x1, y1):
    rng = np.random.default_rng(seed)
    return rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), rng.uniform(0.2, 1.0, n), rng.uniform(0, 6.28, n)


# ------------------------------------------------------------------ frame context
class G:
    """Zeichenfläche für ein Frame einer Szene (linear 0..1, Schwarz = Hintergrund)."""

    def __init__(self):
        self.img = np.zeros((H, W, 3), np.float32)
        self._ov = None
        self._d = None

    # vector overlay (2x supersampled)
    @property
    def d(self):
        if self._d is None:
            self._ov = Image.new("L", (W * 2, H * 2), 0)
            self._d = ImageDraw.Draw(self._ov)
        return self._d

    def _add(self, x0, y0, arr, rgb=None):
        """addiert arr (h,w[,3]) an Position (x0,y0), mit Clipping."""
        h, w = arr.shape[:2]
        x0, y0 = int(round(x0)), int(round(y0))
        ax0, ay0 = max(0, -x0), max(0, -y0)
        bx0, by0 = max(0, x0), max(0, y0)
        bx1, by1 = min(W, x0 + w), min(H, y0 + h)
        if bx1 <= bx0 or by1 <= by0:
            return
        a = arr[ay0:ay0 + by1 - by0, ax0:ax0 + bx1 - bx0]
        if a.ndim == 2:
            a = a[..., None] * (np.array(rgb, np.float32) if rgb is not None else 1.0)
        self.img[by0:by1, bx0:bx1] += a

    def photo(self, name, z=1.0, cx=540, cy=800, w=1080, sat=0.12, gain=1.0, inner=0.45, crop=None, rot=0.0,
              gamma=1.0, mask_h=None):
        """Foto weich maskiert ins Dunkel geblendet; z = Zoom (Push-in)."""
        if gain <= 0.003:
            return
        src = graded(name, int(w * 1.3), sat, crop, gamma)
        sh, sw = src.shape[:2]
        m = soft_mask(sw, sh if mask_h is None else sh, inner)
        im = Image.fromarray((np.clip(src * m[..., None], 0, 1) * 255).astype(np.uint8))
        s = z / 1.3
        c, si = math.cos(rot), math.sin(rot)
        # inverse affine: frame (X,Y) -> src
        a, b = c / s, si / s
        dd, e = -si / s, c / s
        cxs, cys = sw / 2, sh / 2
        coef = (a, b, cxs - a * cx - b * cy, dd, e, cys - dd * cx - e * cy)
        out = im.transform((W, H), Image.AFFINE, coef, Image.BILINEAR)
        arr = np.asarray(out).astype(np.float32) / 255 * gain
        self.img = 1 - (1 - self.img) * (1 - np.clip(arr, 0, 1))

    def sphere(self, cx, cy, r, tex="8k_earth_daymap", spin=0.0, light=(-0.7, -0.2, 0.55), sat=0.55, gain=1.0,
               atmo=0.6, ambient=0.0):
        R, alpha, nx, ny, nz, lat, lon, dist = sphere_geo(r)
        T = texture(tex)
        th, tw = T.shape[:2]
        u = ((lon + spin) / (2 * np.pi) + 0.5) % 1.0
        v = 0.5 - lat / np.pi
        col = T[np.clip((v * th).astype(int), 0, th - 1), np.clip((u * tw).astype(int), 0, tw - 1)]
        L = np.array(light, np.float32)
        L /= np.linalg.norm(L)
        ndl = nx * L[0] + ny * L[1] + nz * L[2]
        shade = np.clip(ndl * 1.25 + 0.08, 0, 1) ** 1.2 + ambient
        lum = col @ np.array([0.3, 0.59, 0.11], np.float32)
        col = lum[..., None] + sat * (col - lum[..., None])
        out = col * shade[..., None] * gain
        # Atmosphärensaum auf der beleuchteten Seite
        rim = np.exp(-np.abs(dist - r) / max(1.5, r * 0.025)) * np.clip(ndl + 0.35, 0, 1)
        out += rim[..., None] * np.array([0.55, 0.62, 0.75], np.float32) * atmo * gain
        y0, x0 = int(round(cy)) - R, int(round(cx)) - R
        # Kugel verdeckt den Hintergrund
        hh, ww = alpha.shape
        ys, xs = max(0, -y0), max(0, -x0)
        ye, xe = min(hh, H - y0), min(ww, W - x0)
        if ye <= ys or xe <= xs:
            return
        reg = self.img[y0 + ys:y0 + ye, x0 + xs:x0 + xe]
        a = alpha[ys:ye, xs:xe, None]
        reg[:] = reg * (1 - a) + out[ys:ye, xs:xe] * a

    def star(self, x, y, size=3.0, gain=1.0, streak=1.0, rgb=(1.0, 0.97, 0.94)):
        if gain <= 0.003:
            return
        R, s = star_sprite(round(size * 2) / 2, streak)
        self._add(x - R, y - R, s * gain, rgb)

    def glow(self, x, y, r, gain=0.5, rgb=(1.0, 0.95, 0.92)):
        R = int(r * 3)
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
        self._add(x - R, y - R, np.exp(-(xx * xx + yy * yy) / (2 * r * r)) * gain, rgb)

    def dust(self, n=600, seed=1, gain=0.6, drift=(0, 0), t=0.0, box=(0, 0, W, H), twinkle=0.0):
        xs, ys, b, ph = dust_field(n, seed, *box)
        d = self.d
        for x, y, bb, p in zip(xs + drift[0] * t, ys + drift[1] * t, b, ph):
            v = bb * gain * (1 - twinkle * 0.5 * (1 + math.sin(t * 2.3 + p)))
            if v < 0.02:
                continue
            r = 1.2 if bb < 0.85 else 2.0
            X, Y = x * 2, y * 2
            d.ellipse((X - r, Y - r, X + r, Y + r), fill=int(255 * min(1, v)))

    def warp(self, t, speed=0.35, gain=1.0, cx=540, cy=820, n=900, length=0.12):
        ang, z0, b = warp_field(n)
        d = self.d
        for a, z, bb in zip(ang, z0, b):
            zz = (z - t * speed) % 1.0 + 0.03
            r0 = 40 / zz
            r1 = r0 * (1 + length / zz * 0.6)
            if r0 > 1500:
                continue
            v = int(255 * min(1, gain * bb * min(1, (1 - zz) * 1.6) * min(1.0, r0 / 120)))
            if v < 6:
                continue
            ca, sa = math.cos(a), math.sin(a)
            d.line(((cx + ca * r0) * 2, (cy + sa * r0) * 2, (cx + ca * r1) * 2, (cy + sa * r1) * 2), fill=v, width=2)

    # thin-line diagram primitives (1x coords)
    def line(self, x0, y0, x1, y1, p=1.0, v=0.75, width=1.4):
        if p <= 0:
            return
        x1, y1 = lerp(x0, x1, clamp(p)), lerp(y0, y1, clamp(p))
        self.d.line((x0 * 2, y0 * 2, x1 * 2, y1 * 2), fill=int(255 * v), width=max(1, int(width * 2)))

    def circle(self, x, y, r, p=1.0, v=0.75, width=1.4, fill=None):
        if p <= 0:
            return
        bb = ((x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2)
        if fill is not None:
            self.d.ellipse(bb, fill=int(255 * fill * clamp(p)))
        if p >= 1:
            self.d.ellipse(bb, outline=int(255 * v), width=max(1, int(width * 2)))
        else:
            self.d.arc(bb, -90, -90 + 360 * p, fill=int(255 * v), width=max(1, int(width * 2)))

    def dot(self, x, y, r=4, v=0.9):
        self.d.ellipse(((x - r) * 2, (y - r) * 2, (x + r) * 2, (y + r) * 2), fill=int(255 * clamp(v)))

    def label(self, text, x, y, size=22, v=0.7, track=0.55, anchor="mm", fname="Montserrat-400"):
        if v <= 0.01:
            return
        im = tracked(text, size * 2, track, fname)
        im = im.point(lambda q: int(q * clamp(v)))
        w_, h_ = im.size
        X, Y = int(x * 2), int(y * 2)
        if anchor[0] == "m":
            X -= w_ // 2
        elif anchor[0] == "r":
            X -= w_
        Y -= int(h_ * 0.47)
        self._ov_paste(im, X, Y)

    def _ov_paste(self, im, X, Y):
        _ = self.d
        base = self._ov.crop((X, Y, X + im.width, Y + im.height))
        self._ov.paste(Image.fromarray(np.maximum(np.asarray(base), np.asarray(im))), (X, Y))

    def poly(self, pts, v=0.75, width=1.6):
        """Polylinie (1x-Koordinaten)."""
        if len(pts) < 2 or v <= 0.01:
            return
        self.d.line([(x * 2, y * 2) for x, y in pts], fill=int(255 * clamp(v)), width=max(1, int(width * 2)),
                    joint="curve")

    def rrect(self, x0, y0, x1, y1, r=24, v=0.6, width=1.6):
        if v <= 0.01:
            return
        self.d.rounded_rectangle((x0 * 2, y0 * 2, x1 * 2, y1 * 2), radius=r * 2, outline=int(255 * clamp(v)),
                                 width=max(1, int(width * 2)))

    def pic(self, name, x0, y0, w, h, gain=1.0, sat=0.15, z=1.0, frame=0.55):
        """Foto in ein Rechteck (Cover-Fit), mit dünnem Rahmen – für Filmstreifen."""
        if gain <= 0.003 or x0 > W or x0 + w < 0:
            return
        src = graded(name, 640, sat)
        sh, sw = src.shape[:2]
        im = Image.fromarray((np.clip(src, 0, 1) * 255).astype(np.uint8))
        sc = max(w / sw, h / sh) * z
        cw, ch = w / sc, h / sc
        box = ((sw - cw) / 2, (sh - ch) / 2, (sw + cw) / 2, (sh + ch) / 2)
        tile = im.resize((max(1, int(w)), max(1, int(h))), Image.BILINEAR, box=box)
        arr = np.asarray(tile).astype(np.float32) / 255 * gain
        self._add(x0, y0, arr)
        if frame:
            self.rrect(x0, y0, x0 + w, y0 + h, 6, frame * min(1.0, gain * 1.5), 1.4)

    def finish(self):
        if self._ov is not None:
            ov = self._ov.reduce(2).filter(ImageFilter.GaussianBlur(0.45))
            a = np.asarray(ov).astype(np.float32) / 255
            gl = np.asarray(ov.reduce(4).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
                            ).astype(np.float32) / 255
            a = a + gl * 0.35
            self.img = 1 - (1 - self.img) * (1 - np.clip(a, 0, 1)[..., None] * np.array([0.95, 0.93, 0.93],
                                                                                         np.float32))
        return self.img
