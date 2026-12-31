"""Feuerwerk über nächtlicher Stadt am Wasser: Bilder (numpy/cv2) und Geräusche.

Rakete = (t0, x, y, R, n, farbe, typ, seed); typ: kugel | weide | ring | herz | blase | plus (Formen aus Funken).
himmel(c, T, liste) zeichnet alle Raketen zur Zeit T; stadt(c, T) legt Skyline, Fenster und Spiegelung darüber."""
import math
import numpy as np
import cv2
import wide as V
import extras as X
from wide import W, H, clamp, ease, lerp, fin

FARBE = dict(gold=(1.0, 0.74, 0.36), rot=(1.0, 0.24, 0.16), eis=(0.55, 0.86, 1.0), weiss=(1.0, 0.95, 0.86))
HOR = 792


def _form(typ, n, rng):
    """Zielpunkte auf dem Umriss, Einheit = R"""
    if typ == "herz":
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        x, y = 16 * np.sin(a) ** 3 / 17, -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 17
        P = np.stack([x, y], 1)
    else:
        if typ == "blase":
            a = np.linspace(0, 2 * np.pi, 200)
            k = np.stack([np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.62 * 1.12, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.62 * 0.72 - 0.12], 1)
            weg = [k[(k[:, 1] < 0.52) | (k[:, 0] > -0.30) | (k[:, 0] < -0.72)]]
            weg.append(np.array([(-0.70, 0.55), (-0.78, 0.98), (-0.30, 0.60)]))
            for dx in (-0.5, 0.0, 0.5):
                b = np.linspace(0, 2 * np.pi, 14)
                weg.append(np.stack([dx + 0.10 * np.cos(b), -0.12 + 0.10 * np.sin(b)], 1))
            g = [2.2, 0.55, 0.32, 0.32, 0.32]
        else:                                     # plus im Kreis
            a = np.linspace(0, 2 * np.pi, 200)
            weg = [np.stack([np.cos(a), np.sin(a)], 1), np.array([(-0.5, 0), (0.5, 0)]), np.array([(0, -0.5), (0, 0.5)])]
            g = [2.4, 0.75, 0.75]
        g = np.array(g) / sum(g)
        P = []
        for w, q in zip(weg, g):
            s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(w, axis=0).T))])
            z = np.linspace(0, s[-1], max(3, int(n * q)))
            P.append(np.stack([np.interp(z, s, w[:, 0]), np.interp(z, s, w[:, 1])], 1))
        P = np.concatenate(P)
    return P + rng.normal(0, 0.010, P.shape)


def _teile(n, typ, seed):
    def mk():
        rng = np.random.default_rng(seed)
        if typ in ("herz", "blase", "plus"):
            P = _form(typ, n, rng)
            m = len(P)
            return P, np.ones(m), rng.random(m) * 6.283, 0.75 + 0.25 * rng.random(m)
        p = rng.normal(0, 1, (n, 3))
        if typ == "ring":
            p[:, 1] *= 0.12
        p /= np.linalg.norm(p, axis=1, keepdims=True)
        return p[:, :2], 0.72 + 0.28 * rng.random(n) ** 0.5, rng.random(n) * 6.283, 0.35 + 0.65 * rng.random(n)
    return X.merk(("fw", n, typ, seed), mk)


def himmel(c, T, liste, gain=1.0, rauch=1.0):
    """gibt die momentane Gesamthelligkeit zurück"""
    lays, summe = {}, 0.0
    for t0, x, y, R, n, farbe, typ, seed in liste:
        q = T - t0
        form = typ in ("herz", "blase", "plus")
        dauer = dict(herz=2.6, blase=3.7, plus=3.4, weide=3.2).get(typ, 2.3)
        if -0.75 < q < 0:                                   # Aufstieg
            k = 1 - (1 - (q + 0.75) / 0.75) ** 1.9
            x0 = x + (hash(seed) % 7 - 3) * 14
            f = lambda k_: (x0 + (x - x0) * k_, HOR - 40 + (y - HOR + 40) * k_)
            a, b = f(max(0, k - 0.10)), f(k)
            c.line(*a, *b, 0.55 * gain, 2, rgb=FARBE["gold"], glow=0.6)
            continue
        if not 0 <= q < dauer:
            continue
        d, s, ph, hl = _teile(n, typ, seed)
        kb, g = (4.2, 30.0) if form else ((2.2, 95.0) if typ == "weide" else (3.0, 62.0))

        def ort(z):
            z = max(z, 0.0)
            r = R * s * (1 - math.exp(-kb * z))
            zg = max(0.0, z - 1.5) if form else z
            return np.stack([x + d[:, 0] * r, y + d[:, 1] * r + g * zg ** 2 * (0.6 + 0.4 * s)], 1)
        sp = 0.045 if form else (0.34 if typ == "weide" else 0.13)
        P0, P1, P2 = ort(q), ort(q - sp * 0.5), ort(q - sp)
        v = hl * min(1.0, q * 25) * (1 - ease(clamp((q - dauer * 0.55) / (dauer * 0.42))))
        if form:
            v = v * (0.85 + 0.15 * np.sin(ph + T * 21))
        else:
            v = v * math.exp(-q * 0.55) * np.where(q > 0.9, 0.45 + 0.55 * np.sin(ph + T * 34), 1.0).clip(0, 1)
        for nm, w in ((farbe, clamp(q / 0.30 + 0.25)), ("weiss", 1 - clamp(q / 0.42))):
            if w <= 0.02:
                continue
            L = lays.setdefault(nm, np.zeros((H, W), np.uint8))
            i0, i1, i2 = [np.round(np.clip(p, -3000, 5000) * 16).astype(np.int32) for p in (P0, P1, P2)]
            for j in range(len(d)):
                h = float(v[j]) * w
                if h < 0.03:
                    continue
                cv2.line(L, tuple(map(int, i2[j])), tuple(map(int, i1[j])), int(90 * h), 1, cv2.LINE_AA, 4)
                cv2.line(L, tuple(map(int, i1[j])), tuple(map(int, i0[j])), int(255 * min(1, h)), 5 if form else 2, cv2.LINE_AA, 4)
        bl = math.exp(-q * 6.5)
        summe += (0.35 * math.exp(-q * 1.6) + bl) * (R / 400) ** 2
        col = np.array(FARBE[farbe])
        c.glow(x, y, R * 0.55, tuple(0.5 * col + 0.5), 0.75 * bl * gain)
        c.fog(x + 10 * q, y + 14 * q, R * (0.95 + 0.25 * q), tuple(col * 0.12), rauch * gain * math.exp(-q * 0.9), ry=R * 0.8)
    for nm, L in lays.items():
        a = L.astype(np.float32) / 255
        sm = cv2.resize(a, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        b = cv2.GaussianBlur(sm, (0, 0), 2.2) * 1.3 + cv2.GaussianBlur(sm, (0, 0), 11) * 1.5
        a = a * 1.5 + cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR) * 1.25
        c.img += a[..., None] * np.array(FARBE[nm], np.float32) * gain
    return summe * gain


def _stadt():
    def mk():
        rng = np.random.default_rng(23)
        fern, nah, fen = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8), np.zeros((H, W), np.float32)
        x = -20
        while x < W:
            b, h = int(rng.integers(40, 120)), int(40 + 150 * rng.random() ** 1.7)
            cv2.rectangle(fern, (x, HOR - h), (x + b, HOR), 255, -1)
            x += b - 2
        x = -30
        while x < W:
            b, h = int(rng.integers(54, 150)), int(34 + 205 * rng.random() ** 2.0)
            if 780 < x < 1130:
                h = min(h, 92)
            cv2.rectangle(nah, (x, HOR - h), (x + b, HOR), 255, -1)
            if rng.random() < 0.35:
                cv2.fillPoly(nah, [np.array([(x, HOR - h), (x + b, HOR - h), (x + b // 2, HOR - h - int(b * 0.35))])], 255)
            if rng.random() < 0.4:
                cv2.line(nah, (x + b // 3, HOR - h), (x + b // 3, HOR - h - int(rng.integers(12, 46))), 255, 2)
            for wy in range(HOR - h + 12, HOR - 10, 15):
                for wx in range(x + 9, x + b - 9, 13):
                    if rng.random() < 0.17:
                        fen[wy:wy + 5, max(0, wx):max(0, wx + 4)] = 0.25 + 0.75 * rng.random()
            x += b + int(rng.integers(-2, 10))
        for kx, kh in ((388, 330), (446, 330)):              # Kirche mit zwei Türmen
            cv2.rectangle(nah, (kx, HOR - kh + 120), (kx + 34, HOR), 255, -1)
            cv2.fillPoly(nah, [np.array([(kx - 3, HOR - kh + 122), (kx + 37, HOR - kh + 122), (kx + 17, HOR - kh)])], 255)
        cv2.rectangle(nah, (400, HOR - 150), (470, HOR), 255, -1)
        cv2.line(nah, (1610, HOR), (1610, HOR - 420), 255, 7)  # Fernsehturm
        cv2.ellipse(nah, (1610, HOR - 292), (25, 19), 0, 0, 360, 255, -1)
        cv2.fillPoly(nah, [np.array([(1598, HOR), (1622, HOR), (1614, HOR - 280), (1606, HOR - 280)])], 255)
        cv2.line(nah, (1610, HOR - 420), (1610, HOR - 490), 255, 2)
        g = lambda m: cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 0.8)
        fen[nah == 0] = 0
        return g(fern), g(nah), cv2.GaussianBlur(fen, (0, 0), 0.7)
    return X.merk("stadt", mk)


def stadt(c, T, fenster=1.0, dunst=0.6, mensch=None, hell=0.0, kai=True):
    """mensch = (x, Größe) am Ufer"""
    fern, nah, fen = _stadt()
    c.fog(960, HOR, 1500, (0.17, 0.10, 0.05), 0.95 * dunst * fenster, ry=230)
    c.img = c.img * (1 - 0.70 * fern)[..., None] + (fern * 0.012)[..., None]
    c.img = c.img * (1 - nah)[..., None] + (nah * (0.0035 + 0.02 * hell))[..., None]
    c.img += (fen * 2.3 * fenster)[..., None] * np.array([1.0, 0.70, 0.38], np.float32)
    # Wasser: gestauchte, wellige Spiegelung
    y = X.yy[HOR:]
    d = y - HOR
    w = np.sin(d * 0.42 - T * 2.1 + np.sin(X.xx[HOR:] * 0.011 + T) * 1.6) * (0.8 + d * 0.028) + np.sin(d * 0.17 + T * 1.3) * d * 0.02
    sp = cv2.remap(c.img.astype(np.float32), (X.xx[HOR:] + w * 3.0).astype(np.float32), (HOR - 2 - d * 2.3 - np.abs(w) * 1.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    c.img[HOR:] = cv2.GaussianBlur(sp, (0, 0), 1.3, sigmaY=0.5) * (0.50 * np.exp(-d / 260))[..., None] * np.array([0.86, 0.95, 1.0], np.float32)
    if kai:
        k = np.clip((X.yy - 1006) / 3, 0, 1)
        c.img *= (1 - k * 0.97)[..., None]
    if mensch:
        X.figur(c, mensch[0], 1010 - 0.53 * mensch[1], mensch[1], 0, 0.9 + 1.6 * hell, pose=X.STEHT, von=(0.5, -0.8))


# ---------------------------------------------------------------- Geräusche
def _band(y, a, b, SR, o=2):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), y)


def knall(SR, seed=1, fern=0.4, d=1.5):
    """Böller: tiefer Schlag, Riss, Echo; fern = 0 nah … 1 weit weg"""
    rng = np.random.default_rng(seed)
    t = np.arange(int(d * SR)) / SR
    y = np.sin(2 * np.pi * (46 * t + 26 * (1 - np.exp(-t * 16)) / 16 * 4)) * np.exp(-t * 9) * 1.0
    n = rng.normal(0, 1, len(t))
    y += _band(n, 180, 3600 - 2500 * fern, SR) * np.exp(-t * (26 - 12 * fern)) * 2.0
    for q in (0.17, 0.31, 0.52):
        i = int((q + 0.04 * rng.random()) * SR)
        y[i:] += _band(n, 120, 900, SR)[:len(t) - i] * np.exp(-t[:len(t) - i] * 11) * 0.42 * math.exp(-q * 2)
    y *= np.minimum(1, t * 700)
    y = np.tanh(y * 1.1) * np.interp(t, [0, d - 0.2, d], [1, 1, 0])
    return (y / np.abs(y).max()).astype(np.float32)


def knistern(SR, seed=1, d=1.4):
    rng = np.random.default_rng(seed)
    n = int(d * SR)
    y = np.zeros(n)
    for i in rng.integers(0, n - 300, 150):
        y[i:i + 220] += rng.normal(0, 1, 220) * np.exp(-np.arange(220) / 28) * rng.random() ** 2
    y = _band(y, 1500, 9000, SR) * np.interp(np.arange(n) / SR, [0, 0.12, d * 0.5, d], [0, 1, 0.7, 0])
    return (y / np.abs(y).max()).astype(np.float32)


def pfeifen(SR, d=0.7, seed=1):
    rng = np.random.default_rng(seed)
    t = np.arange(int(d * SR)) / SR
    f = np.linspace(700, 1900, len(t)) + 25 * np.sin(2 * np.pi * 17 * t)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.35 + _band(rng.normal(0, 1, len(t)), 900, 4200, SR) * 0.8
    y *= np.interp(t, [0, 0.06, d - 0.08, d], [0, 0.5, 1, 0])
    return (y / np.abs(y).max()).astype(np.float32)


def einschlag(SR, d=3.2, seed=4):
    """der Strahl trifft: harter Riss, fallender Bass, singendes Nachglühen"""
    rng = np.random.default_rng(seed)
    t = np.arange(int(d * SR)) / SR
    f = 34 + 130 * np.exp(-t * 5)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.5) * 1.2
    y += np.sin(2 * np.pi * np.cumsum(f * 3.02) / SR) * np.exp(-t * 3.2) * 0.45
    n = rng.normal(0, 1, len(t))
    y += _band(n, 250, 6500, SR) * np.exp(-t * 13) * 1.5
    y += _band(n, 700, 1500, SR) * np.exp(-t * 2.0) * 0.30 * (0.6 + 0.4 * np.sin(2 * np.pi * 27 * t))
    for q, a in ((311, 0.07), (466, 0.05), (622, 0.04)):
        y += np.sin(2 * np.pi * q * t + 2 * np.sin(2 * np.pi * 5 * t)) * np.exp(-t * 1.4) * a
    y = np.tanh(y * 1.2) * np.interp(t, [0, 0.002, d - 0.5, d], [0, 1, 0.7, 0])
    return (y / np.abs(y).max()).astype(np.float32)


def sog(SR, d=1.6, seed=5):
    """anschwellendes Rauschen, das genau am Ende abreißt"""
    rng = np.random.default_rng(seed)
    t = np.arange(int(d * SR)) / SR
    k = t / d
    n = rng.normal(0, 1, len(t))
    y = _band(n, 200, 900, SR) * k ** 2 + _band(n, 900, 5200, SR) * k ** 4 * 1.2
    f = 90 + 520 * k ** 2.5
    y += np.sin(2 * np.pi * np.cumsum(f) / SR) * k ** 3 * 0.35
    y[-60:] *= np.linspace(1, 0, 60)
    return (y / np.abs(y).max()).astype(np.float32)


def tick(SR, hoch=True):
    t = np.arange(int(0.09 * SR)) / SR
    f = 2300 if hoch else 1650
    y = np.sin(2 * np.pi * f * t) * np.exp(-t * 120) + 0.6 * np.sin(2 * np.pi * 410 * t) * np.exp(-t * 70)
    y[:15] *= np.linspace(0, 1, 15)
    return (y / np.abs(y).max()).astype(np.float32)
