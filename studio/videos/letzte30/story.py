"""Deine letzten 30 Sekunden – was das Gehirn beim Sterben tut (VOID-Stil).

Fakten:
- Vicente, Zemmar et al. 2022, Frontiers in Aging Neuroscience: EEG eines 87-jährigen Patienten (Sturz,
  subdurales Hämatom), der während der Aufzeichnung einen Herzstillstand erlitt. Mehr Gamma-Aktivität;
  laut Berichten (Scientific American) in den 30 s vor und nach dem letzten Herzschlag. Zemmar: Muster wie
  bei Erinnerungsabruf/Träumen, möglicherweise ein letzter Lebensrückblick. Einzelfall, vorläufig.
- Xu, Borjigin et al. 2023, PNAS (University of Michigan): 4 komatöse Sterbende, bei 2 von 4 Gamma-Anstieg
  in der hinteren "Hot Zone" (temporo-parieto-okzipital), die mit Bewusstsein in Verbindung gebracht wird.
"""
import math
from gfx import fin, ease, lerp, clamp, W

VOICE = dict(voice_id="ZbrLkeK64iMQ0miuliH4", model_id="eleven_v3", stability=0.5, similarity_boost=0.75, style=0.0)
TEMPO = 1.08
CX, CY = 540, 800
BEAT = 0.82

MEM = ["AFRC2025-0168-103", "iss040e080833", "iss072e159172", "AFRC2026-0071-09", "iss070e062746",
       "iss030e162344", "iss071e046021"]


# ---------------------------------------------------------------- Signale
def pqrst(dt):
    g = lambda m, w, a: a * math.exp(-((dt - m) / w) ** 2)
    return g(0.0, 0.03, 0.12) + g(0.12, 0.010, -0.12) + g(0.145, 0.011, 1.0) + g(0.17, 0.011, -0.28) + \
        g(0.36, 0.045, 0.26)


def ecg_val(tau, t_beat0, flat):
    if tau < t_beat0 - 1:
        return 0.0
    k = math.floor((tau - t_beat0) / BEAT)
    v = 0.0
    for j in (k, k - 1):
        b = t_beat0 + j * BEAT
        if b <= tau and b < flat - 0.05:
            v += pqrst(tau - b)
    return v


def eeg_val(tau, row, gamma):
    ph = row * 1.7
    base = (math.sin(2 * math.pi * 3.1 * tau + ph) * 0.5 + math.sin(2 * math.pi * 6.7 * tau + ph * 2.3) * 0.3 +
            math.sin(2 * math.pi * 9.9 * tau + ph * 0.7) * 0.2 + math.sin(2 * math.pi * 1.3 * tau + ph * 3.1) * 0.25)
    gam = (math.sin(2 * math.pi * 19.0 * tau + ph) + math.sin(2 * math.pi * 23.3 * tau + ph * 1.9) * 0.7) * 0.5
    return base * 0.55 + gam * gamma


def trace(g, f, t, x0, x1, y, amp, pxps=330.0, v=0.8, step=3, head=True, width=1.8):
    """laufende Monitor-Kurve: rechts ist "jetzt"."""
    pts = []
    x = x0
    while x <= x1:
        tau = t - (x1 - x) / pxps
        pts.append((x, y - f(tau) * amp))
        x += step
    g.poly(pts, v, width)
    if head:
        g.dot(pts[-1][0], pts[-1][1], 5, min(1, v + 0.15))
        g.glow(pts[-1][0], pts[-1][1], 14, 0.25 * v)


def beat_times(t0, t1, start, flat):
    out, b = [], start
    while b < min(t1, flat - 0.05):
        if b >= t0:
            out.append(b + 0.145)  # Piep auf der R-Zacke
        b += BEAT
    return out


# ---------------------------------------------------------------- Szenen
def hook(g, u, t, S):
    flat = S.w("stehen") + 0.1
    g.label("HERZ", 120, 610, 22, 0.7, anchor="lm")
    trace(g, lambda x: ecg_val(x, -2.0, flat), t, 120, 960, 760, 170)
    gam = lambda x: 0.25 + 1.1 * fin(x, flat + 0.4, 1.2)
    g.label("GEHIRN", 120, 960, 22, 0.7 * fin(t, flat, 0.4) + 0.25, anchor="lm")
    trace(g, lambda x: eeg_val(x, 0, gam(x)), t, 120, 960, 1080, 55, pxps=240, step=2,
          v=0.55 + 0.3 * fin(t, flat, 0.6))


def patient(g, u, t, S):
    g.dust(n=120, seed=6, gain=0.25, t=t)
    g.circle(CX, CY, 16, 1, 0.8, fill=0.9 * fin(t, 0.1, 0.4))
    g.label("87 JAHRE", CX, CY + 70, 28, 0.8 * fin(t, S.w("87") - 0.1, 0.4))
    g.label("STURZ", CX, CY - 80, 24, 0.65 * fin(t, S.w("stürzt") - 0.1, 0.4))
    g.label("KLINIK", CX, CY + 130, 24, 0.65 * fin(t, S.w("Klinik") - 0.2, 0.4))


ELEC = [(-0.3, -0.8), (0.3, -0.8), (-0.7, -0.45), (-0.35, -0.4), (0, -0.4), (0.35, -0.4), (0.7, -0.45),
        (-0.85, 0), (-0.42, 0), (0, 0), (0.42, 0), (0.85, 0), (-0.7, 0.45), (-0.35, 0.4), (0, 0.4), (0.35, 0.4),
        (0.7, 0.45), (-0.3, 0.8), (0.3, 0.8)]


def head(g, t, cx=CX, cy=700, r=220, p=1.0, elec=1.0, v=0.6):
    g.circle(cx, cy, r, p, v, 1.8)
    q = fin(p, 0.7, 0.3)
    g.line(cx - 26, cy - r + 4, cx, cy - r - 30, q, v, 1.8)
    g.line(cx, cy - r - 30, cx + 26, cy - r + 4, q, v, 1.8)
    for sx in (-1, 1):
        g.line(cx + sx * r, cy - 40, cx + sx * (r + 18), cy - 30, q, v, 1.6)
        g.line(cx + sx * (r + 18), cy - 30, cx + sx * (r + 18), cy + 30, q, v, 1.6)
        g.line(cx + sx * (r + 18), cy + 30, cx + sx * r, cy + 40, q, v, 1.6)
    n = int(elec * len(ELEC) + 0.999)
    for i, (ex, ey) in enumerate(ELEC[:n]):
        g.circle(cx + ex * r * 0.92, cy + ey * r * 0.92, 9, 1, 0.8, fill=0.75)


def electrodes(g, u, t, S):
    e = fin(t, S.w("Elektroden") - 0.3, 1.6)
    head(g, t, p=fin(t, 0, 0.9), elec=e)
    m = fin(t, S.w("Hirnströme") - 0.4, 0.6)
    for i in range(3):
        trace(g, lambda x, i=i: eeg_val(x, i + 1, 0.15), t, 160, 920, 1060 + i * 70, 22, pxps=240, step=2,
              v=0.6 * m, head=m > 0.5, width=1.4)


def arrest(g, u, t, S):
    flat = S.w("Herzstillstand") + 0.25
    g.label("HERZ", 120, 610, 22, 0.7, anchor="lm")
    trace(g, lambda x: ecg_val(x, -3.0, flat), t, 120, 960, 760, 170)
    g.label("EEG", 120, 960, 22, 0.7, anchor="lm")
    for i in range(3):
        trace(g, lambda x, i=i: eeg_val(x, i + 1, 0.15), t, 120, 960, 1060 + i * 60, 22, pxps=240, step=2,
              v=0.55, width=1.4)


def recording(g, u, t, S, gamma_from=None):
    blink = 0.5 + 0.5 * (math.sin(t * 5) > 0)
    g.dot(130, 470, 7, 0.9 * blink)
    g.label("REC", 150, 470, 22, 0.75, anchor="lm")
    for i in range(5):
        def f(x, i=i):
            gm = 0.12 + (1.25 * fin(x, gamma_from, 0.9) if gamma_from is not None else 0)
            return eeg_val(x, i + 2, gm)
        trace(g, f, t, 120, 960, 600 + i * 130, 40, pxps=240, step=2, v=0.7, width=1.5)


def gamma_wave(g, u, t, S):
    x0, x1, y0 = 140, 940, 1100
    g.line(x0, y0, x1, y0, fin(t, 0, 0.8), 0.45)
    for lab, x in (("−30 S", x0), ("0", CX), ("+30 S", x1)):
        g.line(x, y0 - 10, x, y0 + 10, 1, 0.45)
        g.label(lab, x, y0 + 44, 22, 0.7 * fin(t, 0.3, 0.5))
    g.label("LETZTER HERZSCHLAG", CX, y0 + 88, 18, 0.6 * fin(t, S.w("Herzschlag") - 0.2, 0.5))
    p = fin(t, S.w("30") - 0.2, 2.2)
    pts = []
    N = 160
    for k in range(int(N * p) + 1):
        xx = k / N
        env = math.exp(-((xx - 0.5) / 0.2) ** 2)
        wig = math.sin(xx * 130) * 0.5 + math.sin(xx * 177) * 0.5
        yy = y0 - 40 - env * 380 * (0.65 + 0.35 * abs(wig)) - abs(wig) * 25
        pts.append((x0 + xx * (x1 - x0), yy))
    g.poly(pts, 0.85, 1.6)
    if pts:
        g.dot(*pts[-1], 5, 0.9)


def network(g, u, t, S):
    import numpy as np
    rng = np.random.default_rng(42)
    n = 70
    pts = [(CX + rng.normal(0, 260), CY + rng.normal(0, 300)) for _ in range(n)]
    pts = [(clamp(x, 80, 1000), clamp(y, 420, 1230)) for x, y in pts]
    appear = fin(t, 0, 1.0)
    for i in range(n):
        for j in range(i + 1, n):
            d = math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1])
            if d < 150:
                g.line(*pts[i], *pts[j], appear, 0.18)
    rate = 3 + 6 * u
    for i, (x, y) in enumerate(pts):
        ph = (t * rate * 0.35 + rng.uniform(0, 1)) % 1.0
        fire = math.exp(-ph * 9) if rng.uniform() < 0.6 else 0.0
        g.dot(x, y, 3 + 3 * fire, (0.45 + 0.55 * fire) * appear)
        if fire > 0.3:
            g.glow(x, y, 16, 0.18 * fire)
    g.label("TRÄUMEN", CX, 380, 26, 0.8 * fin(t, S.w("Träumen") - 0.2, 0.4))
    g.label("ERINNERN", CX, 1290, 26, 0.8 * fin(t, S.w("Erinnern") - 0.2, 0.4))


def filmstrip(g, t, speed=60.0, y=CY, w=330, h=230, gain=1.0, empty=None, glow_i=None, off=0.0):
    gap = 40
    pitch = w + gap
    shift = (t * speed + off) % (pitch * len(MEM))
    k0 = int(shift // pitch)
    x = -(shift % pitch) - pitch
    i = k0 - 1
    g.line(0, y - h / 2 - 34, W, y - h / 2 - 34, 1, 0.35 * gain)
    g.line(0, y + h / 2 + 34, W, y + h / 2 + 34, 1, 0.35 * gain)
    for hx in range(-int(shift % 60), W, 60):
        g.rrect(hx + 20, y - h / 2 - 24, hx + 38, y - h / 2 - 12, 3, 0.3 * gain, 1.2)
        g.rrect(hx + 20, y + h / 2 + 12, hx + 38, y + h / 2 + 24, 3, 0.3 * gain, 1.2)
    while x < W + pitch:
        name = MEM[i % len(MEM)]
        cxf = x + w / 2
        focus = 1 - min(1, abs(cxf - CX) / 700)
        if empty is not None and abs(cxf - CX) < pitch / 2:
            g.rrect(x, y - h / 2, x + w, y + h / 2, 6, 0.9 * gain, 2.0)
            g.glow(cxf, y, 90, 0.18 * empty * gain)
        else:
            g.pic(name, x, y - h / 2, w, h, gain * (0.35 + 0.75 * focus), sat=0.2)
        x += pitch
        i += 1


def review(g, u, t, S):
    filmstrip(g, t, speed=70, gain=fin(t, -0.3, 0.8))


def review_fast(g, u, t, S):
    tr = S.w("Rückblick") - 0.3
    filmstrip(g, t, speed=70, gain=1.0, off=520 * max(0.0, t - tr) ** 2)


def four(g, u, t, S):
    g.dust(n=100, seed=6, gain=0.25, t=t)
    one = 1 - fin(t, S.w("Doch") - 0.2, 0.6)
    g.circle(CX, CY, 16, 1, 0.8 * one, fill=0.9 * one)
    g.label("1 PATIENT", CX, CY + 70, 26, 0.8 * one)
    q = fin(t, S.w("Doch"), 0.8)
    pos = [(340, 640), (740, 640), (340, 1000), (740, 1000)]
    hi = fin(t, S.w("zwei") - 0.1, 0.6)
    for i, (x, y) in enumerate(pos):
        g.circle(x, y, 110, q, 0.55, 1.6)
        lit = hi if i in (0, 3) else 0.0
        trace(g, lambda xx, i=i, lit=lit: eeg_val(xx, i + 4, 0.1 + 1.3 * lit), t, x - 85, x + 85, y, 18 + 10 * lit,
              pxps=150, step=2, v=(0.4 + 0.5 * lit) * q, head=False, width=1.3)
        if lit > 0:
            g.glow(x, y, 70, 0.12 * lit)
    g.label("2 VON 4", CX, 820, 30, 0.85 * hi)
    g.label("MICHIGAN · 2023", CX, 1200, 22, 0.65 * fin(t, S.w("Michigan") - 0.2, 0.5))


def hotzone(g, u, t, S):
    head(g, t, cy=760, p=fin(t, -0.2, 0.8), elec=0, v=0.55)
    z = fin(t, S.w("Hirnregion") - 0.2, 0.8)
    pulse = 0.8 + 0.2 * math.sin(t * 6)
    for sx in (-1, 1):
        g.glow(CX + sx * 95, 760 + 110, 70, 0.32 * z * pulse)
        g.circle(CX + sx * 95, 760 + 110, 52, z, 0.5)
    g.label("BEWUSSTSEIN", CX, 1080, 28, 0.85 * fin(t, S.w("Bewusstsein") - 0.2, 0.5))


def light_out(g, u, t, S):
    fade = 1 - fin(t, S.w("ausgeht") - 0.1, 1.2)
    g.dust(n=200, seed=14, gain=0.3 * (0.4 + 0.6 * fade), t=t)
    g.star(CX, CY, 5.0, 1.3 * fade + 0.01, 1.1 * fade)


def film_last(g, u, t, S):
    filmstrip(g, t, speed=45, gain=fin(t, -0.3, 0.8))


def phone(g, u, t, S):
    a = fin(t, -0.2, 0.8)
    x0, y0, x1, y1 = CX - 170, CY - 330, CX + 170, CY + 330
    g.rrect(x0, y0, x1, y1, 42, 0.7 * a, 2.0)
    g.rrect(CX - 40, y0 + 18, CX + 40, y0 + 32, 7, 0.5 * a, 1.2)
    # das Video im Video: Mini-Version genau dieses Videos
    g.label("DEINE LETZTEN 30 SEKUNDEN", CX, CY - 190, 13, 0.75 * a, track=0.45)
    trace(g, lambda x: ecg_val(x, -2.0, 99), t, x0 + 34, x1 - 34, CY - 20, 70, pxps=130, step=2, v=0.75 * a,
          width=1.4)
    trace(g, lambda x: eeg_val(x, 0, 0.6), t, x0 + 34, x1 - 34, CY + 80, 18, pxps=110, step=2, v=0.5 * a,
          head=False, width=1.2)
    g.label("DU · JETZT", CX, CY + 160, 22, 0.75 * fin(t, S.w("Moment") - 0.3, 0.5))


def outro(g, u, t, S):
    filmstrip(g, t, speed=35, gain=fin(t, -0.3, 0.8), empty=0.7 + 0.3 * math.sin(t * 3))


SHOTS = [
    dict(lines=["Wenn dein Herz stehen bleibt, ist dein Gehirn noch nicht fertig."], vis=hook,
         title=("DEINE LETZTEN 30 SEKUNDEN", None, dict(y=400, fade=0.25))),
    dict(lines=["Ein 87-jähriger Mann stürzt und landet in der Klinik."], vis=patient),
    dict(lines=["Ärzte kleben ihm Elektroden auf den Kopf, um seine Hirnströme zu messen."], vis=electrodes),
    dict(lines=["Und dann: Herzstillstand. Mitten in der Messung."], vis=arrest),
    dict(lines=["So zeichnen die Geräte auf, was ein menschliches Gehirn beim Sterben tut."], vis=recording),
    dict(lines=["Und es wird nicht still."], vis=lambda g, u, t, S: recording(g, u, t, S, S.w("nicht") - 0.2),
         title=("ES WIRD NICHT STILL", "nicht", dict(y=400, fade=0.4))),
    dict(lines=["In den 30 Sekunden vor und nach dem letzten Herzschlag feuert es Gamma-Wellen."], vis=gamma_wave,
         title=("GAMMA", "feuert", dict(y=470, size=56))),
    dict(lines=["Dieselben Wellen wie beim Träumen. Und beim Erinnern."], vis=network),
    dict(lines=["Die Forscher halten es für möglich, dass er sein Leben noch einmal gesehen hat."], vis=review),
    dict(lines=["Ein letzter Rückblick. In wenigen Sekunden."], vis=review_fast,
         title=("EIN LETZTER RÜCKBLICK", "Rückblick", dict(y=470))),
    dict(lines=["Es war nur ein einziger Patient. Doch 2023 sahen Forscher in Michigan bei zwei von vier Patienten im Sterben dasselbe."],
         vis=four),
    dict(lines=["In der Hirnregion, die mit Bewusstsein verbunden wird."], vis=hotzone),
    dict(lines=["Vielleicht ist Sterben also nicht wie ein Licht, das ausgeht."], vis=light_out),
    dict(lines=["Sondern wie ein Film, der ein letztes Mal läuft."], vis=film_last,
         title=("EIN LETZTES MAL", "letztes", dict(y=470))),
    dict(lines=["Und vielleicht ist genau dieser Moment eine der Szenen."], vis=phone,
         title=("GENAU DIESER MOMENT", "Moment", dict(y=330))),
    dict(lines=["Welche Szene willst du zuletzt sehen?"], vis=outro, tail=2.0,
         title=("WAS WILLST DU ZULETZT SEHEN?", None, dict(y=470))),
]


def sfx_events(shots):
    """Herzmonitor-Piepen in Hook und Herzstillstand-Szene, danach Nulllinien-Ton."""
    ev = []
    s0 = shots[0]
    flat = s0.t0 + s0.w("stehen") + 0.1
    for b in beat_times(0.0, s0.t1, s0.t0 - 2.0, flat):
        ev.append(("beep", b, 0.30))
    ev.append(("flat", flat, 0.22))
    s3 = shots[3]
    flat3 = s3.t0 + s3.w("Herzstillstand") + 0.25
    for b in beat_times(s3.t0 - 0.2, s3.t1, s3.t0 - 3.0, flat3):
        ev.append(("beep", b, 0.26))
    ev.append(("flat", flat3, 0.2))
    return ev
