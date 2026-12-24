"""Fertiges (älteres) Video in den Düster-Look bringen, ohne neu zu rendern: große helle Flächen runter, Ränder schwarz, weniger Farbe,
kalte Tiefen, ziehender Nebel. Schrift und feine Lichter (dünne helle Strukturen) bleiben hell.

usage: cd studio && python3 void/nachdunkeln.py <ein.mp4> <aus.mp4> [--mb 45] [--bild 3.0,12.5 kontrolle.png]
"""
import sys, os, json, subprocess
import numpy as np
import cv2

cv2.setNumThreads(1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duester as D

W, H = 1920, 1080
_v = np.sqrt(((np.arange(W)[None] - W / 2) / (W * 0.60)) ** 2 + ((np.arange(H)[:, None] - H / 2) / (H * 0.66)) ** 2).astype(np.float32)
VIG = 1 - 0.72 * np.clip(_v - 0.42, 0, 1) ** 1.2
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))


def look(a):
    b, T = a
    x = np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    mx = x.max(2)
    h = cv2.resize(mx, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    grund = cv2.morphologyEx(h, cv2.MORPH_OPEN, K)                       # Bild ohne Schrift
    schrift = np.clip((h - grund - 0.16) / 0.22, 0, 1) * np.clip((h - 0.50) / 0.2, 0, 1)
    schrift = cv2.resize(cv2.GaussianBlur(cv2.dilate(schrift, np.ones((3, 3))), (0, 0), 1.0), (W, H))
    kl = cv2.resize(grund, (W // 16, H // 16), interpolation=cv2.INTER_AREA)
    f = cv2.GaussianBlur(kl, (0, 0), 6)
    ges = float(kl.mean())
    v = min(1.0, max(0.0, (ges - 0.16) / 0.16))        # 0 = Motiv im Schwarzen (soll glühen), 1 = helles Foto füllt das Bild
    d = min(1.0, max(0.0, (0.115 - ges) / 0.075))       # 1 = Szene ist schon dunkel: Motiv sogar leicht anheben statt verschlucken
    g = np.minimum(1, (0.19 / np.maximum(f, 0.19)) ** (0.10 + 0.52 * v)) * min(1.0, (0.13 / max(ges, 0.13)) ** 0.6)
    g = cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC) * (VIG + (1 - VIG) * 0.6 * d) * (1 - 0.30 * (1 - 0.7 * d) * cv2.resize(D.nebel(T), (W, H)))
    L = (x @ np.array([0.30, 0.55, 0.15], np.float32))[..., None]
    y = L + (x - L) * (0.76 + 0.14 * d)
    y = np.clip(y, 0, 1) ** (1.45 - 0.30 * v - 0.63 * d) * g[..., None]
    kalt = np.array([0.84, 1.0, 1.07], np.float32)
    y = y * (kalt + (1 - kalt) * np.clip(L * 1.8, 0, 1))
    y += cv2.resize(D.nebel(T, 26, -5, 1.1), (W, H))[..., None] * np.array([0.010, 0.0135, 0.0155], np.float32) + 0.006
    s = schrift[..., None]
    y = y * (1 - s) + x * 0.96 * s
    y += cv2.resize(np.random.default_rng(int(T * 100) % 6).normal(0, 0.010, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None]
    return (np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes()


def bild(p, t):
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", p, "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout


def main():
    a = sys.argv[1:]
    ein, aus = a[:2]
    if "--bild" in a:
        i = a.index("--bild")
        R = []
        for t in a[i + 1].split(","):
            b = bild(ein, t)
            R.append(np.vstack([cv2.resize(np.frombuffer(q, np.uint8).reshape(H, W, 3), (640, 360), interpolation=cv2.INTER_AREA) for q in (b, look((b, float(t))))]))
        cv2.imwrite(a[i + 2], cv2.cvtColor(np.hstack(R), cv2.COLOR_RGB2BGR))
        return
    mb = float(a[a.index("--mb") + 1]) if "--mb" in a else 45
    p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=r_frame_rate,width,height,duration", "-of", "json", ein], capture_output=True).stdout)["streams"][0]
    assert (p["width"], p["height"]) == (W, H), "nur 1920x1080"
    z, n = map(int, p["r_frame_rate"].split("/"))
    fps, dauer = z / n, float(p["duration"])
    zw = aus + ".master.mp4"
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", ein, "-map", "0:v", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", p["r_frame_rate"], "-i", "-", "-i", ein, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", "-x264-params", "aq-mode=3:aq-strength=1.0", "-c:a", "copy", zw], stdin=subprocess.PIPE)

    def lies():
        i = 0
        while len(b := dec.stdout.read(W * H * 3)) == W * H * 3:
            yield b, i / fps
            i += 1
    from multiprocessing import Pool
    import itertools
    with Pool(4) as pool:
        it = lies()
        while teil := list(itertools.islice(it, 32)):           # stückweise, sonst läuft der Speicher voll
            for b in pool.imap(look, teil, chunksize=2):
                enc.stdin.write(b)
    enc.stdin.close()
    if enc.wait() or dec.wait():
        raise SystemExit("ffmpeg fehlgeschlagen")
    kb = int(min(5200, mb * 8000 / dauer - 140))
    base = ["ffmpeg", "-v", "error", "-y", "-i", zw, "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kb}k", "-pix_fmt", "yuv420p", "-x264-params", "aq-mode=3:aq-strength=1.0:deblock=-1,-1", "-passlogfile", aus + ".2p"]
    subprocess.run(base + ["-pass", "1", "-an", "-f", "null", "-"], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "copy", "-movflags", "+faststart", aus], check=True)
    for q in (zw, aus + ".2p-0.log", aus + ".2p-0.log.mbtree"):
        os.path.exists(q) and os.remove(q)
    print("DONE", aus, os.path.getsize(aus) // 1000000, "MB")


if __name__ == "__main__":
    main()
