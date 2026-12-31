"""VOID-Stil: minimalistische Weltall-Doku im Hochformat (1080x1920).

Dunkler, warm-schwarzer Hintergrund, entsättigte Bilder, gesperrte Titel in Montserrat Light,
dünne klein geschriebene Untertitel, animierte Linien-Grafiken, langsame Push-ins, Überblendungen.

usage: cd studio && python3 void/make_void.py <slug> [--still] [--at 1.0,5.5] [--preview]
"""
import sys, os, json, math, re, subprocess, importlib.util, wave
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "doku"))
import make_doku as MD  # narrate, plan, sub_chunks, sfx (Stimme/Timing wie bei der Doku)
import gfx
from gfx import W, H, fin, ease, clamp

FPS = MD.FPS
SR = MD.SR
BG = np.array([24, 18, 22], np.float32) / 255
XF = 0.42  # Überblendung (s)
SUB_Y = 1430
TITLE_RGB = np.array([0.93, 0.92, 0.92], np.float32)
SUB_RGB = np.array([0.80, 0.78, 0.79], np.float32)

STORY = SHOTS = SUBS = None


class S:
    """Infos über die aktuelle Szene für die vis-Funktion."""

    def __init__(self, s):
        self.__dict__.update(s)
        self.dur = s["t1"] - s["t0"]

    def w(self, word, nth=0):
        """lokale Zeit (s), zu der das Wort gesprochen wird."""
        k = 0
        for ln in self.lines:
            for ww, ws, we in ln["words"]:
                if word.lower() in ww.lower():
                    if k == nth:
                        return ws - self.t0
                    k += 1
        return 0.0


# ------------------------------------------------------------------ static layers
def _static():
    rng = np.random.default_rng(7)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.45) / (H * 0.62)) ** 2)
    vig = (1 - 0.55 * np.clip(d - 0.35, 0, 1) ** 1.3)[..., None]
    grain = [rng.normal(0, 0.016, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    grain = [np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None] for g in grain]
    # feiner Sternenstaub im Hintergrund
    g = gfx.G()
    g.dust(n=520, seed=11, gain=0.22)
    g.dust(n=40, seed=12, gain=0.55)
    dust = g.finish()
    return vig, grain, dust


# ------------------------------------------------------------------ text layers
_cache = {}


def title_mask(text, size):
    k = ("T", text, size)
    if k not in _cache:
        m = gfx.wrap_tracked(text, size, maxw=980)
        a = np.asarray(m).astype(np.float32) / 255
        gl = np.asarray(m.filter(ImageFilter.GaussianBlur(9))).astype(np.float32) / 255
        _cache[k] = (m, a, gl)
    return _cache[k]


def sub_mask(text):
    k = ("S", text)
    if k not in _cache:
        lines, cur = [], ""
        f = gfx.font("RobotoCondensed-300", 50)
        for w_ in text.split():
            c = (cur + " " + w_).strip()
            if cur and f.getlength(c) > 900:
                lines.append(cur)
                cur = w_
            else:
                cur = c
        lines.append(cur)
        from PIL import ImageDraw
        im = Image.new("L", (W, 70 * len(lines) + 20), 0)
        d = ImageDraw.Draw(im)
        for i, l in enumerate(lines):
            d.text((W / 2, 10 + 70 * i + 30), l, font=f, fill=255, anchor="mm")
        a = np.asarray(im).astype(np.float32) / 255
        sh = np.asarray(im.filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
        _cache[k] = (a, sh)
    return _cache[k]


def put_mask(img, a, y0, rgb, alpha, x0=0):
    h, w = a.shape
    y0 = int(y0)
    x0 = int(x0)
    reg = img[y0:y0 + h, x0:x0 + w]
    m = a[:reg.shape[0], :reg.shape[1], None] * alpha
    reg[:] = reg * (1 - m) + rgb * m


def title_layer(img, sh, t):
    tt = sh.get("title")
    if not tt:
        return
    text = tt[0]
    opts = tt[2] if len(tt) > 2 else {}
    sc = SHOTS_S[sh["_k"]]
    t_on = sc.w(tt[1]) if tt[1] else 0.0
    if sh["_k"] == 0 and not tt[1]:
        t_on = -0.2
    a = fin(t, t_on, opts.get("fade", 0.55))
    if a <= 0.004:
        return
    size = opts.get("size", 50)
    m, arr, gl = title_mask(text, size)
    if a < 0.98:  # weich aus der Unschärfe
        r = 7 * (1 - a) ** 2
        mm = m.filter(ImageFilter.GaussianBlur(r)) if r > 0.3 else m
        arr = np.asarray(mm).astype(np.float32) / 255
    y = opts.get("y", sh.get("ty", 800)) - arr.shape[0] / 2
    x = (W - arr.shape[1]) / 2
    put_mask(img, gl * 0.45, y, TITLE_RGB * 0.7, a * 0.5, x)
    put_mask(img, arr, y, TITLE_RGB, a, x)


def subtitle_layer(img, T):
    for t0, t1, words in SUBS:
        if t0 - 0.05 <= T < t1 + 0.12:
            text = " ".join(w for w, _, _ in words)
            text = re.sub(r"[.,;:!?…\"„“]", "", text).lower().strip()
            if not text:
                return
            a = min(fin(T, t0 - 0.05, 0.14), 1 - fin(T, t1 - 0.02, 0.14))
            arr, shd = sub_mask(text)
            put_mask(img, shd, SUB_Y - 40, np.zeros(3, np.float32), a * 0.6)
            put_mask(img, arr, SUB_Y - 40, SUB_RGB, a)
            return


# ------------------------------------------------------------------ frame
def shot_frame(k, T):
    s = SHOTS[k]
    sc = SHOTS_S[k]
    t = T - s["t0"]
    u = clamp(t / sc.dur)
    g = gfx.G()
    s["sh"]["vis"](g, u, t, sc)
    img = g.finish()
    title_layer(img, s["sh"], t)
    return img


def frame(i):
    T = i / FPS
    k = 0
    while k + 1 < len(SHOTS) and T >= SHOTS[k]["t1"]:
        k += 1
    img = shot_frame(k, T)
    s = SHOTS[k]
    if k + 1 < len(SHOTS) and T > s["t1"] - XF:
        wgt = ease((T - (s["t1"] - XF)) / XF)
        img = img * (1 - wgt) + shot_frame(k + 1, T) * wgt
    vig, grain, dust = STATIC
    # Bloom
    small = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).reduce(8)
    bl = np.asarray(small.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    img = img + bl * 0.28
    out = 1 - (1 - BG) * (1 - dust) * (1 - np.clip(img, 0, 1))
    out = out * vig
    subtitle_layer(out, T)
    out = out + grain[i % len(grain)]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def init_worker(slug):
    global STORY, SHOTS, SUBS, SHOTS_S, STATIC
    STORY = MD.load_story(slug)
    work = os.path.join(ROOT, "cache", slug)
    SHOTS = json.load(open(os.path.join(work, "plan.json")))
    for k, s in enumerate(SHOTS):
        s["sh"] = STORY.SHOTS[k]
        s["sh"]["_k"] = k
    SHOTS_S = [S(s) for s in SHOTS]
    SUBS = MD.sub_chunks([ln for s in SHOTS for ln in s["lines"]])
    STATIC = _static()


def frame_bytes(i):
    return frame(i).tobytes()


# ------------------------------------------------------------------ audio
def monitor_sfx(kind):
    """Herzmonitor: kurzer Piep oder langer Nulllinien-Ton."""
    d = 0.11 if kind == "beep" else 3.2
    t = np.arange(int(d * SR)) / SR
    x = np.sin(2 * np.pi * 1000 * t) * 0.8 + np.sin(2 * np.pi * 2000 * t) * 0.12
    env = np.minimum(1, t / 0.004) * np.minimum(1, (d - t) / (0.02 if kind == "beep" else 0.9))
    return x * env


def mix(voice_mp3, shots, total, out_wav, story):
    rng = np.random.default_rng(5)
    v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", voice_mp3, "-ac", "1", "-ar", str(SR), "-f", "s16le",
                                      "-"], capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    n = int(total * SR)
    voice = np.zeros(n)
    voice[:min(n, len(v))] = v[:n]
    fx = np.zeros(n)

    def add(x, at, g=1.0):
        i = int(at * SR)
        if 0 <= i < n:
            k = min(len(x), n - i)
            fx[i:i + k] += x[:k] * g

    for k, s in enumerate(shots):
        if k > 0:
            add(MD.lowpass(MD.sfx("whoosh", rng), 1800), s["t0"] - 0.45, 0.22)
        tt = story.SHOTS[k].get("title")
        if tt:
            sc = S(s)
            t_on = s["t0"] + (sc.w(tt[1]) if tt[1] else 0.0)
            add(MD.lowpass(MD.sfx("boom", rng), 160), max(0.0, t_on), 0.55)
            if t_on > 1.0:
                add(MD.lowpass(MD.sfx("swell", rng), 2500), t_on - 0.9, 0.35)
    add(MD.lowpass(MD.sfx("riser", rng), 3000), shots[-1]["t0"] - 2.3, 0.4)
    # story-eigene Effekte, z. B. Herzmonitor-Piepen
    if hasattr(story, "sfx_events"):
        for kind, at, g in story.sfx_events([S(s) for s in shots]):
            add(monitor_sfx(kind), at, g)
    out = voice / (np.abs(voice).max() + 1e-9) * 0.9 + fx * 0.3
    out /= max(1.0, np.abs(out).max() / 0.95)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
    norm = out_wav.replace(".wav", "_n.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out_wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar",
                    str(SR), norm], check=True)
    return norm


def tempo(mp3, lines, f):
    """Stimme minimal schneller (Tonhöhe bleibt), Zeitmarken mitskalieren."""
    if abs(f - 1.0) < 1e-3:
        return mp3, lines
    out = mp3.replace(".mp3", f"_t{int(f * 100)}.mp3")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-af", f"atempo={f}", "-b:a", "192k", out], check=True)
    for ln in lines:
        ln["t0"] /= f
        ln["t1"] /= f
        ln["words"] = [(w, a / f, b / f) for w, a, b in ln["words"]]
    return out, lines


# ------------------------------------------------------------------ main
def main():
    a = sys.argv[1:]
    slug = a[0]
    story = MD.load_story(slug)
    work = os.path.join(ROOT, "cache", slug)
    os.makedirs(work, exist_ok=True)
    voice, lines = MD.narrate(story, work)
    voice, lines = tempo(voice, lines, getattr(story, "TEMPO", 1.0))
    shots, total_f = MD.plan(story, lines)
    json.dump([{k: v for k, v in s.items() if k != "sh"} for s in shots], open(os.path.join(work, "plan.json"), "w"),
              indent=1)
    print(f"{len(shots)} shots, {total_f} frames, {total_f / FPS:.1f}s", flush=True)
    for s in shots:
        print(f"  {s['k']:02d} {s['t0']:6.2f}-{s['t1']:6.2f}  {s['lines'][0]['sub'][:60]}", flush=True)
    if "--still" in a or "--at" in a:
        init_worker(slug)
        if "--at" in a:
            ts = [float(x) for x in a[a.index("--at") + 1].split(",")]
        else:
            ts = []
            for s in SHOTS:
                sc = S(s)
                tt = s["sh"].get("title")
                ts.append(s["t0"] + (sc.w(tt[1]) + 0.9 if tt and tt[1] else sc.dur * 0.6))
        ims = []
        for T in ts:
            ims.append(Image.fromarray(frame(int(T * FPS))))
            print(f"  still {T:.2f}s", flush=True)
        cols = 6
        rows = (len(ims) + cols - 1) // cols
        sw, shh = W // 4, H // 4
        sheet = Image.new("RGB", (sw * cols, shh * rows))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((sw, shh)), ((i % cols) * sw, (i // cols) * shh))
        sheet.save(os.path.join(work, "stills.jpg"), quality=88)
        for i, im in enumerate(ims):
            im.save(os.path.join(work, f"still_{i:02d}.jpg"), quality=90)
        print("stills ->", os.path.join(work, "stills.jpg"))
        return
    total = total_f / FPS
    wav = mix(voice, shots, total, os.path.join(work, "mix.wav"), story)
    out = os.path.join(ROOT, "videos", slug, f"{slug}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
                           str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "22",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                           out], stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(int(os.environ.get("VOID_PROCS", "4")), initializer=init_worker, initargs=(slug,)) as pool:
        for i, b in enumerate(pool.imap(frame_bytes, range(total_f), chunksize=4)):
            ff.stdin.write(b)
            if i % 250 == 0:
                print(f"  frame {i}/{total_f}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("DONE", out)


if __name__ == "__main__":
    main()
