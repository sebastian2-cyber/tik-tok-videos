"""Düster-Look (Nutzer: „Bilder zu hell, nicht mysteriös“). Vorbild @logan.void gemessen: Bildmittel 27–50 von 255, kleine Motive in viel Schwarz.

Pro Szene: ein Lichtkegel auf das Motiv, der Rest fällt ins Schwarze; Belichtung so, dass das Bildmittel höchstens bei ZIEL liegt
(einmal vorab gemessen, damit nichts pumpt); harte Schatten, wenig Farbe, kaltes Grün-Blau in den Tiefen, langsam ziehender Nebel,
leises Flackern, jede Szene taucht aus dem Dunkel auf. Titel und Untertitel kommen danach und bleiben hell.

Szene anpassen (story.py): SHOTS[k]["licht"] = dict(x=.., y=.., r=.., ziel=.., sat=..)   x/y/r in Pixeln
"""
import json, math, os
import numpy as np
import cv2

W, H = 1920, 1080
ZIEL = 0.098          # Bildmittel nach dem Look (25/255)
SAT = 0.62
_yy, _xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
_n = None


def _nebel():
    global _n
    if _n is None:
        rng = np.random.default_rng(11)
        s = np.zeros((512, 1024), np.float32)
        for g, a in ((6, 1.0), (13, 0.55), (28, 0.28), (60, 0.13)):
            z = rng.normal(0, 1, (g, g * 2)).astype(np.float32)
            z = np.pad(z, 2, mode="wrap")
            q = cv2.resize(z, (int(1024 * (g * 2 + 4) / (g * 2)), int(512 * (g + 4) / g)), interpolation=cv2.INTER_CUBIC)
            oy, ox = (q.shape[0] - 512) // 2, (q.shape[1] - 1024) // 2
            s += a * q[oy:oy + 512, ox:ox + 1024]
        s = (s - s.min()) / (s.max() - s.min())
        _n = np.clip((s - 0.32) / 0.42, 0, 1)
    return _n


def nebel(T, vx=15.0, vy=3.0, z=1.5):
    n = _nebel()
    x = ((_xx + vx * T) / (W * z) * 1024) % 1024
    y = ((_yy + vy * T) / (H * z) * 512) % 512
    return cv2.remap(n, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def schwerpunkt(L):
    """wo ist das Motiv? heller Schwerpunkt, zur Mitte gezogen (L: kleines Helligkeitsbild)"""
    h, w = L.shape
    g = cv2.GaussianBlur(L, (0, 0), w / 30) ** 2
    s = g.sum() + 1e-9
    yy, xx = np.mgrid[0:h, 0:w]
    return 960 + 0.55 * ((g * xx).sum() / s / w * W - 960), 520 + 0.55 * ((g * yy).sum() / s / h * H - 520)


def kegel(p, t, u):
    """Lichtkegel, klein gerechnet; wandert minimal"""
    x = p["x"] + 26 * math.sin(t * 0.31 + p["ph"])
    y = p["y"] + 16 * math.sin(t * 0.23 + p["ph"] * 2)
    d = ((_xx - x) / (p["r"] * 1.30)) ** 2 + ((_yy - y) / (p["r"] * 0.86)) ** 2
    return p["rand"] + (1 - p["rand"]) * np.exp(-d ** 1.15)


def licht(img, p, t, u, T, neb=True):
    """Szenenlicht auf das lineare Bild (vor dem Tonwert-Schritt)"""
    k = kegel(p, t, u)
    if neb:
        k = k * (1 - p["neb"] * nebel(T))
    e = p["e"] * (1 + 0.035 * math.sin(T * 7.3) * math.sin(T * 2.1) + 0.03 * math.sin(T * 0.9))
    if p["auf"]:                                   # taucht aus dem Dunkel auf
        e *= 0.30 + 0.70 * min(1.0, max(0.0, t + 0.25) / 0.95) ** 0.8
    if p["kon"] > 1.01:                            # helle Flächen: Struktur und harte Schatten statt Grau
        img = np.clip(img, 0, 1.6) ** p["kon"]
    return img * cv2.resize(k * e, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None].astype(np.float32)


def farbe(img, T, sat=SAT):
    """nach dem Tonwert-Schritt (0..1): harte Schatten, wenig Farbe, kalte Tiefen, Nebelhauch"""
    L = img @ np.array([0.30, 0.55, 0.15], np.float32)
    img = L[..., None] + (img - L[..., None]) * sat
    img = np.clip(img, 0, 1)
    img = img ** 1.28                               # Schatten zu
    L = L[..., None]
    kalt = np.array([0.80, 1.00, 1.08], np.float32)
    img = img * (kalt + (1 - kalt) * np.clip(L * 1.7, 0, 1))
    n = cv2.resize(nebel(T, 26, -5, 1.1), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)[..., None]
    return img + np.array([0.0215, 0.0235, 0.027], np.float32) + n * np.array([0.009, 0.0125, 0.0145], np.float32)


def messen(slug, root, shots, sh_story, bild, tonwert):
    """Belichtung pro Szene einmal festlegen → cache/<slug>/licht.json"""
    P = []
    for k, s in enumerate(shots):
        L = [cv2.resize(bild(k, s.t0 + s.dur * f), (W // 8, H // 8), interpolation=cv2.INTER_AREA) for f in (0.25, 0.6, 0.9)]
        lum = np.mean([cv2.cvtColor(np.clip(q, 0, 1), cv2.COLOR_RGB2GRAY) for q in L], 0)
        x, y = schwerpunkt(lum)
        flaeche = float((lum > 0.22).mean())        # füllt Helles das Bild? dann enger Kegel und schwarze Ränder
        v = min(1.0, max(0.0, (flaeche - 0.10) / 0.45))
        o = dict(sh_story[k].get("licht") or {})
        ziel = o.pop("ziel", ZIEL)
        p = dict(x=x, y=y, r=900 - 330 * v, rand=0.42 - 0.38 * v, neb=0.28 + 0.27 * v, e=1.0, kon=1.18 + 1.0 * v, ph=k * 1.7, auf=k > 0 and not sh_story[k].get("cut"), sat=SAT)
        p.update(o)

        def mitte(e):
            p["e"] = e
            return max(float(farbe(tonwert(licht(q, {**p, "auf": False}, 1, 0.5, s.t0 + 1)), s.t0 + 1, p["sat"]).mean()) for q in L)
        lo, hi = 0.12, 2.6 if v > 0.25 else 1.5
        if "e" not in o:
            if mitte(hi) <= ziel:
                lo = hi
            else:
                for _ in range(9):
                    m = (lo + hi) / 2
                    lo, hi = (m, hi) if mitte(m) < ziel else (lo, m)
            p["e"] = lo
        P.append(p)
    json.dump(P, open(os.path.join(root, "cache", slug, "licht.json"), "w"), indent=1)
    return P
