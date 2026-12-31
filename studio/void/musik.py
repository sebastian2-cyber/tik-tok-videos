"""Hintergrundmusik unter ein fertiges Video legen – nur der Ton wird getauscht, das Bild bleibt unberührt.

usage: cd studio && python3 void/musik.py <slug> <bild.mp4> <ausgabe.mp4> [--nur-ton]
Braucht cache/musik/crystal.wav (Ton aus dem Clip des Nutzers; NICHT ins öffentliche Repo legen),
cache/<slug>/plan16.json|plan.json (Wort-Zeiten) und mix16.wav|mix_n.wav (fertiger Ton ohne Musik).

Aufbau der Musik (Original 90 BPM, alle 5,333 s ein Akkord): Akkorde 0–7 ruhig, 8–10 mit Drums, 8 klingt wie 0.
Düster-Effekt (Vorbild gemessen: Schwerpunkt ≈150 Hz, halbe Energie unter 60 Hz, über 1 kHz fast nichts):
langsamer + tiefer, Oktave darunter, Bandleiern, dumpf, großer dunkler Hall, Sub-Dröhnen, ferne Einschläge.
Pegel: Nutzer fand −18 dB (am Handy gemessen) viel zu leise. Darum wird ab 250 Hz (= was ein Handy abspielt) getrennt eingepegelt, siehe HANDY/BASS.
Lauter als @logan.void (Pausen am Handy 9–12 dB unter der Stimme). Nachmessen: tests/handyton.py.

Zeitangaben in CUES: Zahl = Sekunden | "5" = Beginn Szene 5 | "5:wort" = Wortanfang | "5:wort>" = Wortende
  start  Einsatz der Musik          climax  Einsatz der Drums (≈21 s lang)
  still  [(von, bis)] Musik reißt ab, neuer Akkord bei "bis"     ende  (ab, bis) Ausblenden
"""
import sys, os, json, wave, subprocess, re, math
import numpy as np
from scipy.signal import butter, sosfiltfilt, fftconvolve, resample_poly

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SR = 44100
TEMPO = 8 / 9                            # Tonband langsamer: 80 BPM, 2 Halbtöne tiefer
AK, OFF, NUTZ = 6.0, -0.07 / TEMPO, 56.4 / TEMPO      # Akkordlänge, Versatz der Einsätze, danach kommt der TikTok-Jingle
CUES = {
    "aliens": dict(start=0, still=[("2:nichts", "3")], climax="10"),
    "saturn": dict(start="1:echt>", still=[], climax="10", ende=("12:verglühte>", "13:sendet")),
    "dino": dict(start=0, still=[("5", "5:Er")], climax="11", ende=("13:Fenster>", "13:singen>")),
    "neptun": dict(start="1:Sonde", still=[("2", "3")], climax="10"),
    "letzte30": dict(start=0, still=[("3:Herzstillstand", "4")], climax="12"),
    "doppelgaenger": dict(start=0, still=[("11", "12")], climax="15"),
    "sonne": dict(start=0, still=[("4", "5")], climax="17"),
    "blackhole": dict(start=0, still=[("11", "12")], climax="17"),
    "voyager": dict(start=0, still=[("6:verstummt>", "8")], climax="16"),
    "filter": dict(start=0, still=[("4:Stille", "5")], climax="13"),
    "gott": dict(start=0, still=[("11:niemand", "12")], climax="12"),
    "bloop": dict(start="1:Pazifik", still=[("11:finden>", "12")], climax="12"),
    "babel": dict(start=0, still=[("9:stimmt", "10")], climax="10"),
    "silvester": dict(start="1:zurückgeschossen", still=[("8:Hier", "9:siehst>")], climax="11"),
    "lochton": dict(start="1:Filmsound>", still=[("8:niemand", "9")], climax="9"),
}
db = lambda x: 10 ** (x / 20)
HANDY = (-2.5, -6.5)      # Musik gegen Stimme im Bereich ab 250 Hz (Handy-Lautsprecher): in Pausen / unter der Stimme
BASS = (-4.0, -6.5)        # dasselbe für den Bass darunter
GRUND = 220 * TEMPO / 4      # Grundton des Tracks (A), mit verlangsamt, zwei Oktaven tiefer ≈49 Hz


def lade(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).copy()


def plan(slug):
    p = f"{ROOT}/cache/{slug}/plan16.json"
    P = json.load(open(p if os.path.exists(p) else f"{ROOT}/cache/{slug}/plan.json"))
    P = P["shots"] if isinstance(P, dict) else P
    return [(s["t0"], [tuple(w) if isinstance(w, list) else tuple(w.values())[:3] for ln in s["lines"] for w in ln["words"]]) for s in P]


def tief(x, hz, o=2):
    return sosfiltfilt(butter(o, hz, "low", fs=SR, output="sos"), x, axis=0).astype(np.float32)


def quelle():
    """Track langsamer/tiefer, mit Bandleiern und einer Schicht eine Oktave darunter (einmal rechnen, dann Cache)."""
    p = f"{ROOT}/cache/musik/duester.npy"
    if os.path.exists(p):
        return np.load(p)
    M = lade(f"{ROOT}/cache/musik/crystal.wav")
    M = resample_poly(M, 9, 8, axis=0).astype(np.float32)
    n = len(M)
    t = np.arange(n) / SR
    leier = 0.0016 * np.sin(2 * np.pi * 0.31 * t) + 0.0007 * np.sin(2 * np.pi * 0.83 * t + 1)      # Sekunden Versatz
    M = np.stack([np.interp(t + leier, t, M[:, c]) for c in (0, 1)], 1).astype(np.float32)
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af", f"asetrate={SR // 2},aresample={SR},atempo=2.0",
                        "-f", "f32le", "-"], input=M.tobytes(), capture_output=True, check=True).stdout
    O = np.zeros_like(M)
    o = np.frombuffer(r, np.float32).reshape(-1, 2)[:n]
    O[:len(o)] = o
    M = M + tief(O, 500) * 0.75
    np.save(p, M)
    return M


def droehn(n, t0, rng):
    """tiefes Dröhnen: drei leicht verstimmte Töne, atmen langsam, etwas Sättigung, damit es auch am Handy ankommt"""
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for c in (0, 1):
        for f, v, l in ((GRUND, 1.0, 0.07), (GRUND * 1.006, 0.8, 0.05), (GRUND * 2.003, 0.32, 0.11)):
            y[:, c] += v * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * (0.72 + 0.28 * np.sin(2 * np.pi * l * t + rng.uniform(0, 6)))
    y = np.tanh(y * 1.1)
    w = rng.normal(0, 1, (n, 2))                     # ferner Wind
    w = sosfiltfilt(butter(2, [90, 420], "band", fs=SR, output="sos"), w, axis=0)
    w *= (0.35 + 0.65 * np.sin(np.pi * t / 11.0) ** 2)[:, None] / np.sqrt((w ** 2).mean())
    return (y / np.sqrt((y ** 2).mean()) + w * 0.22).astype(np.float32)


def einschlag(d=3.2):
    t = np.arange(int(d * SR)) / SR
    f = 34 + 38 * np.exp(-t * 7)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.5) * np.minimum(1, t / 0.012)
    k = tief(np.random.default_rng(2).normal(0, 1, len(t)), 220) * np.exp(-t * 5) * 6
    y = np.tanh((y + k * 0.35) * 1.5) * np.sin(np.clip(t / 0.03, 0, 1) * np.pi / 2) ** 2 * np.clip((d - t) / 0.4, 0, 1)
    return tief(np.repeat(y[:, None], 2, 1), 400)


def dunkelhall(x, trocken=0.72, nass=0.62):
    rng = np.random.default_rng(7)
    n = int(4.5 * SR)
    h = rng.normal(0, 1, (n, 2)) * np.exp(-np.arange(n) / SR * 1.35)[:, None] * np.minimum(1, np.arange(n) / SR / 0.03)[:, None]
    h = sosfiltfilt(butter(2, [70, 1300], "band", fs=SR, output="sos"), h, axis=0)
    h /= np.sqrt((h ** 2).sum(0))
    return (x * trocken + np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1) * nass).astype(np.float32)


def zeit(c, P):
    if not isinstance(c, str):
        return float(c)
    k, _, w = c.partition(":")
    if not w:
        return P[int(k)][0]
    e = w.endswith(">")
    n = lambda q: re.sub(r"\W", "", q).lower()
    for q in P[int(k)][1]:
        if n(q[0]) == n(w):
            return q[2] if e else q[1]
    raise KeyError(f"{c}: Wort nicht in Szene, da ist: {[q[0] for q in P[int(k)][1]]}")


def stueck(M, k, a=0.0, b=AK, vor=0.03, nach=0.06):
    """Akkord k, Teil a..b, mit kleinem Rand für den Übergang."""
    off = OFF if k else 0.04               # Akkord 0 beginnt erst mit dem Clip
    i, j = int((k * AK + off + a - vor) * SR), int(min(k * AK + off + b + nach, NUTZ) * SR)
    x = M[i:j].copy()
    r, s = int(vor * SR), int((vor + nach) * SR)
    x[:r] *= np.sin(np.linspace(0, np.pi / 2, r))[:, None]
    x[-s:] *= np.cos(np.linspace(0, np.pi / 2, s))[:, None]
    return x, vor


def lege(Y, x, t):
    i = int(t * SR)
    if i < 0:
        x, i = x[-i:], 0
    n = min(len(x), len(Y) - i)
    if n > 0:
        Y[i:i + n] += x[:n]


def abschnitt(Y, M, a, b, climax=None):
    """Akkorde lückenlos von a bis b; mit climax beginnen dort exakt die Drums."""
    def setz(t, k, u=0.0, v=AK):
        x, r = stueck(M, k, u, v)
        lege(Y, x, t - r)
    if climax is None:
        t, k = a, 0
        while t < b:
            setz(t, k % 8)
            t += AK
            k += 1
        return
    d = climax - a
    n, r = int(d // AK), d % AK
    L = [AK] * n + ([r] if r > 0.05 else [])
    if r <= AK / 2 and n:              # zu kurzer Rest: letzte zwei Akkorde gleichmäßig kürzen
        L[-2:] = [(AK + r) / 2] * 2 if r > 0.05 else L[-2:]
    t = a
    for q, ln in enumerate(L):
        setz(t, (8 - len(L) + q) % 8, 0, ln)
        t += ln
    t = climax
    for k, u, v in [(8, 0, AK), (9, 0, AK), (8, 0, AK), (9, 0, AK), (10, 0, AK / 2), (2, AK / 2, AK)] + [(q, 0, AK) for q in range(3, 8)]:
        if t < b:
            setz(t, k, u, v)
        t += v - u


def dumpf(Z, T, cl):
    """Höhen weg: vor dem Höhepunkt sehr dumpf, mit den Drums etwas offener"""
    a = tief(Z, 1500)
    b = tief(Z, 4200)
    k = np.interp(T, [cl - 4, cl, cl + 6], [0.35, 0.75, 0.85]).astype(np.float32)[:, None]
    q = sosfiltfilt(butter(2, [80, 420], "band", fs=SR, output="sos"), Z, axis=0)
    q /= np.sqrt((q ** 2).mean()) + 1e-9
    q = np.tanh(q * 1.6 + 0.35) - math.tanh(0.35)          # Röhren-Sättigung: Obertöne vom Bass, damit er am Handy hörbar wird
    q = sosfiltfilt(butter(2, [260, 2200], "band", fs=SR, output="sos"), q, axis=0)
    return (a * (1 - k) + b * k + q * 0.42 * np.sqrt((Z ** 2).mean())).astype(np.float32)


def geister(n, t0, cl, rng):
    """unheimliche Schicht, die auch ein Handy abspielt: reibende Halbtöne (G/As), die langsam an- und abschwellen, und ferne, fallende Rufe"""
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for c in (0, 1):
        for f, v, l in ((GRUND * 8, 1.0, 0.045), (GRUND * 8 * 1.0595, 0.55, 0.071), (GRUND * 12, 0.45, 0.058), (GRUND * 16.1, 0.22, 0.083)):
            ph = rng.uniform(0, 6)
            y[:, c] += v * np.sin(2 * np.pi * f * t + 1.8 * np.sin(2 * np.pi * 0.19 * t + ph) + ph) * np.clip(np.sin(2 * np.pi * l * t + rng.uniform(0, 6)), 0, 1) ** 1.5
    q, j = t0 + 4.2, 0
    while q < n / SR - 5:
        d = 2.8
        u = np.arange(int(d * SR)) / SR
        f = GRUND * (16 if j % 2 else 12) * 2 ** (-(5 if j % 3 else 8) / 12 * (u / d) ** 1.6) * (1 + 0.006 * np.sin(2 * np.pi * 4.3 * u) * u / d)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR + 0.9 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR)) * np.sin(np.pi * u / d) ** 2
        pan = 0.25 + 0.5 * (j % 2)
        lege(y, np.stack([x * (1 - pan), x * pan], 1) * 2.6, q)
        q += 2 * AK - (1.7 if j % 2 else 0)
        j += 1
    return dunkelhall(tief(y.astype(np.float32), 2600), 0.35, 0.95)


def musik(M, total, P, c):
    """→ Musikspur (Pegel ≈ 0 dB rel. zu RMS 1) und Hüllkurve"""
    n = int(total * SR) + 1
    Y = np.zeros((n, 2), np.float32)
    t0, cl = zeit(c["start"], P), zeit(c["climax"], P)
    still = [(zeit(a, P), zeit(b, P)) for a, b in c.get("still", [])]
    gr = [t0] + [b for _, b in still]
    en = [a for a, _ in still] + [total]
    T = np.arange(n) / SR
    G = np.zeros(n, np.float32)
    hall = np.random.default_rng(1).normal(0, 1, (int(1.8 * SR), 2)).astype(np.float32) * np.exp(-np.arange(int(1.8 * SR)) / SR * 3.2)[:, None]
    hall = sosfiltfilt(butter(2, [200, 3500], "band", fs=SR, output="sos"), hall, axis=0)
    hall /= np.sqrt((hall ** 2).sum(0))
    rueck = tief(M, 900)[int((8 * AK + OFF + 0.15) * SR):int((8 * AK + OFF + 1.75) * SR)][::-1] * np.linspace(0, 1, int(1.6 * SR))[:int(1.6 * SR), None] ** 2.2
    rng = np.random.default_rng(3)
    dr, bum = droehn(n, t0, rng), einschlag()
    gs = geister(n, t0, cl, rng)
    gs /= np.sqrt((gs ** 2).mean()) + 1e-9
    for a, b in zip(gr, en):
        Z = np.zeros_like(Y)
        abschnitt(Z, M, a, b, cl if a < cl < b else None)
        i0, i1 = int(a * SR), int(b * SR)
        Z = dunkelhall(dumpf(Z, T, cl))
        d = dr[i0:i1] * np.minimum(1, np.arange(i1 - i0) / SR / (3.0 if a == t0 and t0 < 1 else 0.8))[:, None]
        Z[i0:i1] += d * 0.185 + gs[i0:i1] * 0.055 * np.minimum(1, np.arange(i1 - i0) / SR / 1.5)[:, None]
        lege(Z, bum * 0.42, a + 0.02)
        if a < cl < b:
            for q in (0, 2 * AK, 4 * AK):
                if cl + q < b - 1:
                    lege(Z, bum * (0.62 if q == 0 else 0.40), cl + q)
        if b < total:                  # hart abreißen, nur eine kurze Hallfahne bleibt
            i, f = int(b * SR), int(0.05 * SR)
            src = Z[max(0, i - int(0.5 * SR)):i].copy()
            Z[i - f:i] *= np.linspace(1, 0, f)[:, None]
            Z[i:] = 0
            for ch in (0, 1):
                w = fftconvolve(src[:, ch], hall[:, ch])[len(src) - f:] * 0.30      # Hall blendet ein, während die Musik abreißt
                w[:f] *= np.linspace(0, 1, f)
                w = w[:n - i + f]
                Z[i - f:i - f + len(w), ch] += w
        Y += Z
    f = int(0.05 * SR)
    rueck[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))[:, None] ** 2      # endet weich, sonst knackt es
    for q in [g for g in gr if g > 1.7] + [cl]:       # rückwärts anschwellender Akkord zieht in jeden Einsatz
        lege(Y, rueck * db(-7 if q == cl else -5), q - len(rueck) / SR)
    G = np.interp(T, [0, max(t0, 0.01), max(cl - 3, t0 + 1), cl, total], [db(-1), db(-1), db(0), db(1), db(1)]).astype(np.float32)
    if "ende" in c:
        a, b = [zeit(q, P) for q in c["ende"]]
    else:
        a, b = total - 1.6, total - 0.05
    G *= np.interp(T, [a, b], [1, 0]).astype(np.float32) ** 1.4
    return Y * G[:, None], dict(start=t0, climax=cl, still=still, ende=(a, b))


def main():
    slug, bild, aus = sys.argv[1:4]
    w = f"{ROOT}/cache/{slug}/"
    ton = lade(w + ("mix16.wav" if os.path.exists(w + "mix16.wav") else "mix_n.wav"))
    P = plan(slug)
    total = len(ton) / SR
    M = quelle()
    M = sosfiltfilt(butter(2, 32, "high", fs=SR, output="sos"), M, axis=0).astype(np.float32)
    Y, info = musik(M, total, P, CUES[slug])
    n = min(len(Y), len(ton))
    Y, ton = Y[:n], ton[:n]
    W = [q for _, L in P for q in L]
    rms = lambda x: float(np.sqrt((x ** 2).mean()) + 1e-9)
    st = np.median([rms(ton[int(a * SR):int(b * SR)]) for _, a, b in W if b - a > 0.15 and int(b * SR) < n])
    mu = rms(Y[int((info["start"] + 3) * SR):int(info["ende"][0] * SR)])
    T = np.arange(n) / SR
    s = np.zeros(n, np.float32)                      # 1 = es wird gesprochen
    iv = []
    for _, a, b in W:
        if iv and a - iv[-1][1] < 0.45:
            iv[-1][1] = b
        else:
            iv.append([a, b])
    for a, b in iv:                                  # 0,2 s vorher absenken, 0,55 s danach wieder hoch
        s = np.maximum(s, np.interp(T, [a - 0.22, a, b + 0.05, b + 0.6], [0, 1, 1, 0], left=0, right=0).astype(np.float32))
    unten = tief(Y, 250)                             # Bass (nur Kopfhörer) und alles, was ein Handy abspielt, getrennt einpegeln
    oben = Y - unten
    hp = butter(4, 250, "high", fs=SR, output="sos")
    sth = np.median([rms(x) for x in (sosfiltfilt(hp, ton[int(a * SR):int(b * SR)], axis=0) for _, a, b in W if b - a > 0.15 and int(b * SR) < n)])
    akt = slice(int((info["start"] + 3) * SR), int(info["ende"][0] * SR))
    muh, mul = rms(sosfiltfilt(hp, Y[akt], axis=0)), rms(unten[akt])
    k = lambda p, z: (db(p) * (1 - s) + db(z) * s)[:, None]
    mus = oben * k(*HANDY) * sth / muh + unten * k(*BASS) * st / mul
    m = ton + mus
    tmp, neu = w + "mix_musik_roh.wav", w + "mix_musik.wav"
    def schreib(p, x):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", p], input=x.astype(np.float32).tobytes(), check=True)
    schreib(tmp, m)
    lufs = lambda p: float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
    v = -14.0 - lufs(tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", f"volume={v:.2f}dB,aresample=176400,alimiter=limit=0.75:attack=3:release=80:level=false", "-ar", str(SR), "-c:a", "pcm_s16le", neu], check=True)
    schreib(w + "musik_allein.wav", mus * db(v))
    ok = (T > info["start"] + 2) & (T < info["ende"][0])
    for x, y in info["still"]:
        ok &= (T < x) | (T > y + 0.5)
    ab = [20 * np.log10(st / rms(mus[q & ok])) if (q & ok).sum() > SR // 4 else float("nan") for q in (s < 0.1, s > 0.95)]
    print(slug, {k: np.round(x, 1).tolist() for k, x in info.items()}, f"| Abstand Pause {ab[0]:.1f} dB, Sprache {ab[1]:.1f} dB | {lufs(neu):.1f} LUFS", flush=True)
    if "--nur-ton" in sys.argv:
        return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", bild, "-i", neu, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-aac_pns", "0", "-aac_tns", "0", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", aus], check=True)
    print("DONE", aus, os.path.getsize(aus) // 1000000, "MB", flush=True)


if __name__ == "__main__":
    main()
