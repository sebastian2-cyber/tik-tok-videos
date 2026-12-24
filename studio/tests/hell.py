"""Wie hell ist das Bild? usage: hell.py <video…>  (Vorbild zuerst angeben). Werte 0–255, nur das Bildfeld ohne schwarze Balken."""
import sys, subprocess
import numpy as np
for p in sys.argv[1:]:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "fps=2,scale=320:180", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    F = np.frombuffer(r, np.uint8).reshape(-1, 180, 320, 3).astype(np.float32)
    Y = F @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    m = Y.mean((1, 2))
    mx, mn = F.max(3), F.min(3)
    sat = ((mx - mn) / (mx + 1))[Y > 25].mean()
    warm = (F[..., 0] - F[..., 2])[Y > 25].mean()
    print(f"{p.split('/')[-1][:34]:34s} Mittel {m.mean():5.1f} | Median-Bild {np.median(m):5.1f} | hellste 10 % Bilder {np.percentile(m, 90):5.1f} | fast schwarz {100 * (Y < 16).mean():4.0f} % | hell>128 {100 * (Y > 128).mean():4.1f} % | >200 {100 * (Y > 200).mean():4.1f} % | Sättigung {sat:.2f} | Rot-Blau {warm:+.0f}")
