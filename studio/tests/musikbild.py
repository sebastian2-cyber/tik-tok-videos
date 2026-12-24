"""Musikmix ansehen: Pegel von Stimme+Effekten (grau) und Musik (orange), dazu Musik-Spektrum. usage: musikbild.py <aus.png> <slug…>"""
import sys, os, wave, subprocess
import numpy as np
import cv2
from scipy.signal import stft
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")
B = []
for s in sys.argv[2:]:
    d = lambda p: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "22050", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    t = d(f"{R}/{s}/" + ("mix16.wav" if os.path.exists(f"{R}/{s}/mix16.wav") else "mix_n.wav"))
    m = d(f"{R}/{s}/musik_allein.wav")
    im = np.full((330, 1800, 3), 20, np.uint8)
    h = 2205 // 2
    for x, c in ((t, (150, 150, 150)), (m, (40, 150, 255))):
        n = len(x) // h
        l = 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-6)
        p = np.stack([np.arange(n) * 1800 / n, 160 - (np.clip(l, -60, 0) + 60) * 2.6], 1)
        cv2.polylines(im, [p.astype(np.int32)], False, c, 1, cv2.LINE_AA)
    f, _, Z = stft(m, 22050, nperseg=1024)
    P = np.clip((20 * np.log10(np.abs(Z[:280]) + 1e-6) + 95) / 60, 0, 1)[::-1]
    im[170:330] = cv2.applyColorMap((cv2.resize(P, (1800, 160)) * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    T = len(t) / 22050
    for q in range(0, int(T), 5):
        cv2.putText(im, str(q), (int(q * 1800 / T), 326), 0, 0.4, (255, 255, 255), 1)
    cv2.putText(im, s, (6, 16), 0, 0.5, (0, 230, 255), 1)
    B.append(im)
cv2.imwrite(sys.argv[1], np.vstack(B))
