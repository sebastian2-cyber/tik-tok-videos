"""Documentary-style video builder (dark cinematic space look, glitch keywords, yellow subtitles).

usage: python3 doku/make_doku.py <slug> [--still] [--preview] [--only 1,2] [--skip-render]
"""
import sys, os, json, base64, hashlib, subprocess, time, math, re, importlib.util, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
FPS = 25
OW, OH = 1920, 1080
FONTS = os.path.join(ROOT, "fonts")
GOLD = (248, 204, 28)
SR = 44100


def font(name, size):
    p = os.path.join(FONTS, name + ".ttf")
    if not os.path.exists(p):
        p = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if "Mono" in name else p
    return ImageFont.truetype(p, size)


def load_story(slug):
    p = os.path.join(ROOT, "videos", slug, "story.py")
    spec = importlib.util.spec_from_file_location("story", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ------------------------------------------------------------------ narration
def line_texts(line):
    return (line, line) if isinstance(line, str) else line


def narrate(story, work):
    lines = [line_texts(l) for sh in story.SHOTS for l in sh["lines"]]
    say = " ".join(s for _, s in lines)
    v = story.VOICE
    key = hashlib.md5((say + json.dumps(v, sort_keys=True)).encode()).hexdigest()[:12]
    mp3, js = os.path.join(work, f"voice_{key}.mp3"), os.path.join(work, f"voice_{key}.json")
    if not os.path.exists(js):
        body = dict(text=say, model_id=v["model_id"],
                    voice_settings=dict(stability=v["stability"], similarity_boost=v["similarity_boost"],
                                        style=v["style"], use_speaker_boost=True, speed=v.get("speed", 1.0)))
        r = subprocess.run(["curl", "-sS", "-f", f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}/with-timestamps"
                            "?output_format=mp3_44100_128", "-H", "xi-api-key: proxy-injected",
                            "-H", "Content-Type: application/json", "-d", json.dumps(body)],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("ElevenLabs failed: " + r.stderr[-500:] + r.stdout[-500:])
        d = json.loads(r.stdout)
        open(mp3, "wb").write(base64.b64decode(d["audio_base64"]))
        json.dump(d["alignment"], open(js, "w"))
    al = json.load(open(js))
    st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
    out, pos = [], 0
    for sub, s in lines:
        a, b = pos, pos + len(s) - 1
        words, i = [], a
        for m in re.finditer(r"\S+", s):
            ws, we = a + m.start(), a + m.end() - 1
            words.append((m.group(), st[ws], en[we]))
        out.append(dict(sub=sub, say=s, t0=st[a], t1=en[b], words=words))
        pos = b + 2
    return mp3, out


# ------------------------------------------------------------------ timing
def plan(story, lines):
    shots, li = [], 0
    for k, sh in enumerate(story.SHOTS):
        ls = lines[li:li + len(sh["lines"])]
        li += len(sh["lines"])
        shots.append(dict(k=k, sh=sh, lines=ls, t0=ls[0]["t0"]))
    shots[0]["t0"] = 0.0
    for a, b in zip(shots, shots[1:]):
        a["t1"] = b["t0"] - 0.06
        b["t0"] = a["t1"]
    shots[-1]["t1"] = shots[-1]["lines"][-1]["t1"] + shots[-1]["sh"].get("tail", 1.2)
    f = 0
    for s in shots:
        s["f0"] = f
        s["n"] = int(round(s["t1"] * FPS)) - f
        f += s["n"]
    # keyword trigger
    for s in shots:
        kw = s["sh"].get("kw")
        s["kw_t"] = None
        if kw:
            trig = kw[2].lower()
            for ln in s["lines"]:
                for w, ws, we in ln["words"]:
                    if trig in w.lower():
                        s["kw_t"] = ws
                        break
                if s["kw_t"] is not None:
                    break
            if s["kw_t"] is None:
                s["kw_t"] = s["t0"]
    return shots, f


def sub_chunks(lines):
    chunks = []
    for ln in lines:
        words = ln["words"]
        subw = ln["sub"].split()
        if ln["sub"] != ln["say"]:  # spread shown words over the spoken time
            t0, t1 = ln["t0"], ln["t1"]
            step = (t1 - t0) / len(subw)
            words = [(w, t0 + i * step, t0 + (i + 1) * step) for i, w in enumerate(subw)]
        cur = []
        for w in words:
            cur.append(w)
            if len(cur) >= 6 or re.search(r"[,:;.!?…]$", w[0]):
                chunks.append(cur)
                cur = []
        if cur:
            chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        words = [(w.replace("…", ""), ws, we) for w, ws, we in c]
        words[-1] = (re.sub(r"[.,;:!]+$", "", words[-1][0]), words[-1][1], words[-1][2])
        words = [w for w in words if w[0]]
        t0 = c[0][1] - 0.05
        t1 = chunks[i + 1][0][1] - 0.05 if i + 1 < len(chunks) else c[-1][2] + 0.6
        t1 = min(t1, c[-1][2] + 0.9)
        out.append((t0, t1, words))
    return out


# ------------------------------------------------------------------ rendering
def render_shots(slug, shots, work, preview=False, still=False, only=None):
    for s in shots:
        if s["sh"].get("photo") or (only and s["k"] not in only):
            continue
        d = os.path.join(work, f"shot_{s['k']:02d}" + ("_still" if still else ""))
        stamp = os.path.join(d, "FRAMES")
        if not still and not preview and os.path.exists(os.path.join(d, "DONE")) and \
                os.path.exists(stamp) and open(stamp).read().strip() == str(s["n"]):
            continue
        t = time.time()
        args = [sys.executable, os.path.join(HERE, "render_doku_shot.py"), slug, str(s["k"]), str(s["n"]), d]
        if preview:
            args.append("--preview")
        if still:
            args.append("--still")
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode:
            print(r.stdout[-2500:], r.stderr[-2500:])
            raise SystemExit(f"shot {s['k']} failed")
        if not still and not preview:
            open(stamp, "w").write(str(s["n"]))
        print(f"shot {s['k']:02d} rendered ({s['n']} fr, {time.time() - t:.0f}s)", flush=True)


# ------------------------------------------------------------------ compositing
class FX:
    def __init__(self):
        yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
        r = np.sqrt(((xx - OW / 2) / (OW / 2)) ** 2 + ((yy - OH / 2) / (OH / 2)) ** 2)
        self.vig = np.clip(1 - 0.55 * np.clip(r - 0.35, 0, None) ** 1.6, 0.2, 1)[..., None]
        rng = np.random.default_rng(7)
        self.grain = [rng.normal(0, 1, (OH // 2, OW // 2)).astype(np.float32) for _ in range(6)]

    def grade(self, a, f, tint=None):
        # a: float 0..1 HxWx3
        lum = a.mean(2, keepdims=True)
        a = lum + (a - lum) * 0.82                     # slightly desaturated
        a = a * 0.92 + 0.025                            # lifted blacks
        a = np.clip((a - 0.5) * 1.08 + 0.5, 0, 1)
        a[..., 0] *= 1.02
        a[..., 2] *= 1.04
        if tint is not None:
            a = a * np.array(tint, np.float32)
        a = a * self.vig
        g = self.grain[f % 6]
        g = np.repeat(np.repeat(g, 2, 0), 2, 1)[..., None]
        a = a + g * 0.028
        return np.clip(a, 0, 1)


def bloom(img, strength=1.0):
    """Glow + blue anamorphic streak from bright areas (like the sun flare in the original)."""
    small = img.resize((OW // 4, OH // 4), Image.BILINEAR)
    s = np.asarray(small, np.float32) / 255
    br = np.clip(s.max(2, keepdims=True) - 0.72, 0, None) / 0.28
    bright = (s * br * 255).astype(np.uint8)
    bi = Image.fromarray(bright)
    glow = np.asarray(bi.filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    streak_src = np.asarray(bi.filter(ImageFilter.BoxBlur(1)), np.float32) / 255
    k = 140
    ker = np.ones(k, np.float32) / k * 6
    streak = np.apply_along_axis(lambda r: np.convolve(r, ker, "same"), 1, streak_src.mean(2))
    streak = np.minimum(streak, 0.45)[..., None] * np.array([0.45, 0.6, 1.0], np.float32)
    add = (glow * 0.9 + streak * 0.9) * strength
    add = add * np.clip(1.4 - s.mean(2, keepdims=True) * 1.6, 0.15, 1)   # no extra glow where it is bright already
    add = np.asarray(Image.fromarray((np.clip(add, 0, 1) * 255).astype(np.uint8)).resize((OW, OH), Image.BILINEAR),
                     np.float32) / 255
    return add


def glitch(a, rng, amount=1.0):
    """Horizontal slice displacement, RGB split and bright scan bars."""
    out = a.copy()
    for _ in range(int(rng.integers(4, 10) * amount) + 1):
        y = rng.integers(0, OH - 10)
        h = int(rng.integers(6, 60))
        dx = int(rng.integers(-60, 60) * amount)
        out[y:y + h] = np.roll(a[y:y + h], dx, axis=1)
    sh = int(8 * amount) + 2
    out[..., 0] = np.roll(out[..., 0], sh, axis=1)
    out[..., 2] = np.roll(out[..., 2], -sh, axis=1)
    for _ in range(int(rng.integers(1, 4))):
        y = rng.integers(0, OH - 30)
        h = int(rng.integers(4, 22))
        x0 = int(rng.integers(0, OW // 2))
        out[y:y + h, x0:x0 + int(rng.integers(OW // 4, OW))] += 0.35 * amount
    return np.clip(out, 0, 1)


def text_layer(text, style):
    """RGBA numpy layer (OH x OW x 4, float) for the big keyword."""
    im = Image.new("L", (OW, OH), 0)
    d = ImageDraw.Draw(im)
    if style == "serif":
        f = font("Playfair-900", 230)
        tw = d.textlength(text, font=f)
        tmp = Image.new("L", (int(tw) + 40, 330), 0)
        ImageDraw.Draw(tmp).text((20, 10), text, font=f, fill=255)
        nw = int(tmp.width * 0.72)
        if nw > OW * 0.92:
            nw = int(OW * 0.92)
        tmp = tmp.resize((nw, int(tmp.height * (1 if nw < OW * 0.9 else 0.9))), Image.LANCZOS)
        im.paste(tmp, ((OW - tmp.width) // 2, (OH - tmp.height) // 2 - 20))
        color = (0.72, 0.72, 0.72)
    elif style == "hud":
        f = font("DejaVuSansMono-Bold", 74)
        tw = d.textlength(text, font=f)
        d.text(((OW - tw) / 2, 120), text, font=f, fill=255)
        sm = font("DejaVuSansMono-Bold", 22)
        for (x, y, t) in [(140, 250, "SCAN // SEKTOR 7G"), (140, 280, "ALTER: 13.787 ± 0.020 MRD"),
                          (1520, 250, "SIGNAL: ---"), (1520, 280, "STATUS: AKTIV")]:
            d.text((x, y), t, font=sm, fill=170)
        for (x0, y0, x1, y1) in [(120, 230, 420, 232), (1500, 230, 1800, 232), (120, 230, 122, 330),
                                 (1798, 230, 1800, 330), (OW // 2 - 300, 860, OW // 2 + 300, 862)]:
            d.rectangle([x0, y0, x1, y1], fill=150)
        d.ellipse([OW // 2 - 260, OH // 2 - 260, OW // 2 + 260, OH // 2 + 260], outline=90, width=2)
        color = (0.86, 0.88, 0.9)
    else:
        f = font("Poppins-600", 230 if style == "glitch" else 300)
        while d.textlength(text, font=f) > OW * 0.86:
            f = font("Poppins-600", f.size - 10)
        bb = d.textbbox((0, 0), text, font=f)
        d.text(((OW - (bb[2] - bb[0])) / 2 - bb[0], (OH - (bb[3] - bb[1])) / 2 - bb[1] - 30), text, font=f, fill=255)
        color = (0.88, 0.89, 0.91)
    a = np.asarray(im, np.float32) / 255
    return a, np.array(color, np.float32)


def sub_layer(words, active):
    """Word-by-word subtitle: spoken word gold, the rest white, black outline + soft shadow."""
    f = font("Oswald-600", 74)
    im = Image.new("RGBA", (OW, 170), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sp = d.textlength(" ", font=f)
    ws = [d.textlength(w, font=f) for w in words]
    x = (OW - (sum(ws) + sp * (len(words) - 1))) / 2
    y = 40
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    xx = x
    for w, wd in zip(words, ws):
        sd.text((xx + 3, y + 5), w, font=f, fill=(0, 0, 0, 200), stroke_width=6, stroke_fill=(0, 0, 0, 200))
        xx += wd + sp
    sh = sh.filter(ImageFilter.GaussianBlur(5))
    im = Image.alpha_composite(im, sh)
    d = ImageDraw.Draw(im)
    xx = x
    for i, (w, wd) in enumerate(zip(words, ws)):
        col = (*GOLD, 255) if i == active else (245, 245, 240, 255)
        d.text((xx, y), w, font=f, fill=col, stroke_width=4, stroke_fill=(0, 0, 0, 255))
        xx += wd + sp
    return np.asarray(im, np.float32) / 255


def hook_layer(text):
    """TikTok-style hook line at the top; words in *stars* are gold."""
    f = font("Montserrat-900", 78)
    im = Image.new("RGBA", (OW, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    parts = text.split()
    sp = d.textlength(" ", font=f)
    ws = [d.textlength(w.strip("*"), font=f) for w in parts]
    x = (OW - (sum(ws) + sp * (len(parts) - 1))) / 2
    for w, wd in zip(parts, ws):
        col = (*GOLD, 255) if w.startswith("*") else (255, 255, 255, 255)
        d.text((x, 50), w.strip("*"), font=f, fill=col, stroke_width=7, stroke_fill=(0, 0, 0, 255))
        x += wd + sp
    return np.asarray(im, np.float32) / 255


def paste(a, L, y0, alpha=1.0):
    region = a[y0:y0 + L.shape[0]]
    al = L[..., 3:4] * alpha
    a[y0:y0 + L.shape[0]] = region * (1 - al) + L[..., :3] * al


def photo_frame(cache, spec, t, zx=1.0, ox=0.0, oy=0.0):
    path = os.path.join(ROOT, "assets", spec["photo"])
    if path not in cache:
        im = Image.open(path).convert("RGB")
        cache[path] = im
    im = cache[path]
    z = (spec["zoom"][0] + (spec["zoom"][1] - spec["zoom"][0]) * t) * zx
    px = spec["pan"][0] + (spec["pan"][2] - spec["pan"][0]) * t
    py = spec["pan"][1] + (spec["pan"][3] - spec["pan"][1]) * t
    iw, ih = im.size
    tw = iw / z
    th = tw * OH / OW
    if th > ih / z:
        th = ih / z
        tw = th * OW / OH
    cx, cy = iw / 2 + px * iw + ox * tw, ih / 2 + py * ih + oy * th
    box = (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2)
    return im.transform((OW, OH), Image.EXTENT, box, Image.BICUBIC)


def blender_frame(d, k, n, z=1.0, ox=0.0, oy=0.0):
    """Blender rendered every 2nd frame (1,3,5,...); blend in-betweens."""
    def load(i):
        i = max(1, min(i, n if n % 2 else n - 1))
        if i % 2 == 0:
            i -= 1
        p = os.path.join(d, f"f_{i:04d}.jpg")
        return Image.open(p).convert("RGB")
    fr = k + 1
    if fr % 2 == 1 or fr + 1 > n:
        im = load(fr if fr % 2 else fr - 1)
    else:
        im = Image.blend(load(fr - 1), load(fr + 1), 0.5)
    iw, ih = im.size
    tw, th = iw / z, ih / z
    cx, cy = iw / 2 + ox * tw, ih / 2 + oy * th
    return im.transform((OW, OH), Image.EXTENT, (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2), Image.BICUBIC)


def composite(story, shots, total, work, out_video, audio):
    fx = FX()
    rng = np.random.default_rng(3)
    photos = {}
    layers = {}
    subs = sub_chunks([l for s in shots for l in s["lines"]])
    sub_cache = {}
    hook = hook_layer(story.HOOK) if getattr(story, "HOOK", None) else None
    hook_t = getattr(story, "HOOK_T", 3.0)
    bloom_k = getattr(story, "BLOOM", 1.0)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OW}x{OH}",
                           "-r", str(FPS), "-i", "-", "-i", audio, "-c:v", "libx264", "-preset", "slow", "-crf", "24",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                           out_video], stdin=subprocess.PIPE)
    for s in shots:
        sh = s["sh"]
        d = os.path.join(work, f"shot_{s['k']:02d}")
        kwf = int(round((s["kw_t"] or 0) * FPS)) if sh.get("kw") else None
        if sh.get("kw") and s["k"] not in layers:
            mk, cl = text_layer(sh["kw"][0], sh["kw"][1])
            shadow = np.asarray(Image.fromarray((mk * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(22)),
                                np.float32) / 255
            layers[s["k"]] = (mk, cl, np.clip(shadow * 1.8, 0, 1)[..., None])
        for k in range(s["n"]):
            g = s["f0"] + k
            t = g / FPS
            style = sh["kw"][1] if sh.get("kw") else None
            age = g - kwf if kwf is not None else -99
            # camera energy: slow digital push-in, punch on cut + keyword, shake on big words
            z = 1.0 + 0.05 * k / max(1, s["n"] - 1)
            if s["k"] > 0 and k < 5:
                z += 0.07 * (1 - k / 5) ** 2
            ox = oy = 0.0
            if age >= 0:
                z += (0.13 if style == "serif" else 0.08) * math.exp(-age / 2.5)
                if style in ("serif", "knock") and age < 12:
                    amp = (0.012 if style == "serif" else 0.006) * (1 - age / 12)
                    ox, oy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)
            if sh.get("photo"):
                im = photo_frame(photos, sh["photo"], k / max(1, s["n"] - 1), z, ox, oy)
                add = None
            else:
                im = blender_frame(d, k, s["n"], z, ox, oy)
                add = bloom(im, bloom_k)
            a = np.asarray(im, np.float32) / 255
            if add is not None:
                a = np.clip(a + add, 0, 1)
            if sh.get("photo"):
                a = a * 0.82
            if sh.get("blackout") and age >= 0:
                a = a * 0.03
            # keyword
            if kwf is not None and g >= kwf - 1:
                mask, col, shadow = layers[s["k"]]
                fade = min(1.0, (age + 2) / 5)
                a = a * (1 - shadow * (0.85 if style in ("hud", "serif") else 0.6) * fade)
                if style == "knock":
                    fill = np.clip(a * 2.2 + 0.18, 0, 1)
                    a = a * (1 - 0.25 * fade)
                    m = mask[..., None] * fade
                    a = a * (1 - m) + fill * m
                else:
                    m = mask[..., None] * fade * (0.9 if style != "hud" else 1.0)
                    a = a * (1 - m) + col * m
                if age < 5 or (age % 37 == 0 and age > 0):
                    a = glitch(a, rng, 1.0 if age < 5 else 0.5)
                if style == "serif" and 0 <= age < 4 and not sh.get("blackout"):
                    a = a + (1 - a) * (0.65, 0.35, 0.15, 0.05)[age]
            # cut glitch
            if k < 3 and s["k"] > 0:
                a = glitch(a, rng, 0.9 - k * 0.25)
            a = fx.grade(a, g)
            # hook line on top during the first seconds
            if hook is not None and t < hook_t:
                paste(a, hook, 40, min(1.0, (hook_t - t) / 0.3))
            # word-by-word subtitles
            for (t0, t1, words) in subs:
                if t0 <= t < t1:
                    act = 0
                    for i, (w, ws, we) in enumerate(words):
                        if t >= ws - 0.04:
                            act = i
                    key = (id(words), act)
                    if key not in sub_cache:
                        sub_cache[key] = sub_layer([w for w, _, _ in words], act)
                    paste(a, sub_cache[key], 880)
                    break
            ff.stdin.write((a * 255).astype(np.uint8).tobytes())
        print(f"  composited shot {s['k']:02d}", flush=True)
    ff.stdin.close()
    ff.wait()


# ------------------------------------------------------------------ audio
def lowpass(x, fc):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(4, fc, "low", fs=SR, output="sos"), x)


def bandpass(x, lo, hi):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)


def music(total, shots):
    n = int(total * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(11)
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * t / 9.0)
    sub = (np.sin(2 * np.pi * 36.71 * t) * 0.7 + np.sin(2 * np.pi * 55.0 * t) * 0.35) * (0.7 + 0.3 * lfo)
    pad = np.zeros(n)
    for f in (73.42, 110.0, 174.61, 220.0, 261.63):
        for det in (-0.25, 0.0, 0.3):
            ph = rng.uniform(0, 1)
            pad += 2 * ((t * (f + det) + ph) % 1) - 1
    pad = lowpass(pad / 15, 520) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 13.0 + 1))
    wind = bandpass(rng.normal(0, 1, n), 250, 1400) * 0.12 * (0.5 + 0.5 * np.sin(2 * np.pi * t / 7.0))
    shimmer = sum(np.sin(2 * np.pi * f * t) for f in (587.33, 880.0, 1174.66)) * 0.025 * (
        0.5 + 0.5 * np.sin(2 * np.pi * t / 4.3))
    m = sub * 0.55 + pad * 1.6 + wind + shimmer
    # tension: heartbeat pulses in the last third
    start = [s for s in shots if s["sh"].get("kw") and s["sh"]["kw"][0] == "vor uns"]
    if start:
        p0 = start[0]["t0"]
        beat = 1.05
        tt = p0
        while tt < shots[-1]["t0"] - 0.3:
            for off, amp in ((0, 1.0), (0.26, 0.6)):
                i = int((tt + off) * SR)
                L = int(0.35 * SR)
                if i + L < n:
                    e = np.exp(-np.arange(L) / SR * 14)
                    m[i:i + L] += np.sin(2 * np.pi * 48 * np.arange(L) / SR) * e * 0.9 * amp
            tt += beat
    fade_in = int(0.6 * SR)
    m[:fade_in] *= np.linspace(0, 1, fade_in)
    fo = int(2.5 * SR)
    m[-fo:] *= np.linspace(1, 0, fo)
    return m / (np.abs(m).max() + 1e-9)


def sfx(kind, rng):
    def tt(d):
        return np.arange(int(d * SR)) / SR
    if kind == "glitch":
        d = 0.16
        x = rng.normal(0, 1, int(d * SR))
        steps = np.repeat(rng.uniform(-1, 1, 40), int(d * SR) // 40 + 1)[:len(x)]
        x = np.sign(x) * 0.3 + steps * 0.6
        x = np.round(x * 4) / 4
        return bandpass(x, 400, 6000) * np.exp(-tt(d) * 12) * 0.7
    if kind == "whoosh":
        d = 0.7
        x = rng.normal(0, 1, int(d * SR))
        env = np.sin(np.pi * tt(d) / d) ** 3
        return bandpass(x, 300, 3500) * env * 0.5
    if kind == "boom":
        d = 2.2
        f = 55 * np.exp(-tt(d) * 2) + 28
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt(d) * 1.6)
        x += lowpass(rng.normal(0, 1, len(x)), 300) * np.exp(-tt(d) * 6) * 0.6
        return x
    if kind == "hit":
        d = 0.6
        f = 95 * np.exp(-tt(d) * 9) + 42
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt(d) * 7)
        x += bandpass(rng.normal(0, 1, len(x)), 1500, 7000) * np.exp(-tt(d) * 60) * 0.5
        return x
    if kind == "swell":
        d = 0.9
        x = bandpass(rng.normal(0, 1, int(d * SR)), 300, 4000) * (tt(d) / d) ** 3
        return x * 0.7
    if kind == "riser":
        d = 2.4
        x = rng.normal(0, 1, int(d * SR))
        x = bandpass(x, 500, 5000) * (tt(d) / d) ** 2.5
        return x * 0.6
    raise ValueError(kind)


def mix(voice_mp3, shots, total, out_wav, with_music=False):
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

    for s in shots:
        if s["k"] > 0:
            add(sfx("whoosh", rng), s["t0"] - 0.35, 0.5)
            add(sfx("glitch", rng), s["t0"], 0.35)
        if s["sh"].get("kw"):
            add(sfx("glitch", rng), s["kw_t"], 0.6)
            add(sfx("hit", rng), s["kw_t"], 0.55)
            if s["sh"]["kw"][1] == "serif":
                add(sfx("swell", rng), s["kw_t"] - 0.9, 0.8)
                add(sfx("boom", rng), s["kw_t"], 1.0)
    add(sfx("riser", rng), shots[-1]["t0"] - 2.3, 0.7)
    # Musik legt der Nutzer selbst drunter -> standardmäßig aus (story.MUSIC = True schaltet sie ein)
    mus = music(total, shots) if with_music else np.zeros(n)
    env = np.convolve(np.abs(voice), np.ones(4410) / 4410, "same")
    duck = 1 - 0.35 * np.clip(env / (env.max() + 1e-9) * 5, 0, 1)
    out = voice / (np.abs(voice).max() + 1e-9) * 0.9 + mus * 0.2 * duck + fx * 0.35
    out /= max(1.0, np.abs(out).max() / 0.95)
    import wave
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())
    norm = out_wav.replace(".wav", "_n.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out_wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar",
                    str(SR), norm], check=True)
    return norm


# ------------------------------------------------------------------ main
def main():
    a = sys.argv[1:]
    slug = a[0]
    only = {int(x) for x in a[a.index("--only") + 1].split(",")} if "--only" in a else None
    story = load_story(slug)
    work = os.path.join(ROOT, "cache", slug)
    os.makedirs(work, exist_ok=True)
    voice, lines = narrate(story, work)
    shots, total_f = plan(story, lines)
    json.dump([{k: v for k, v in s.items() if k != "sh"} for s in shots], open(os.path.join(work, "plan.json"), "w"),
              indent=1)
    print(f"{len(shots)} shots, {total_f} frames, {total_f / FPS:.1f}s", flush=True)
    for s in shots:
        print(f"  {s['k']:02d} {s['t0']:6.2f}-{s['t1']:6.2f} n={s['n']:4d} kw@{s['kw_t']}", flush=True)
    if "--skip-render" not in a:
        render_shots(slug, shots, work, "--preview" in a, "--still" in a, only)
    if "--still" in a or only:
        return
    total = total_f / FPS
    wav = mix(voice, shots, total, os.path.join(work, "mix.wav"), getattr(story, "MUSIC", False))
    out = os.path.join(ROOT, "videos", slug, f"{slug}.mp4")
    composite(story, shots, total_f, work, out, wav)
    print("DONE", out)


if __name__ == "__main__":
    main()
