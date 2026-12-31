"""Klangfarbe der Musik gegen @logan.void (Messwerte aus den Sprechpausen seiner vier Hits). usage: baender.py <slug…>"""
import sys, os, subprocess
import numpy as np
from scipy.signal import welch
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")
B = [(20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 7900)]
print("Bänder (Hz)  ", " ".join(f"{a:>6}" for a, b in B))
print("Vorbild      ", "  -2.7  -10.5   -7.3   -9.3  -11.9  -30.0  -38.5  -31.0 | Schwerpunkt 155 Hz")
for s in sys.argv[1:]:
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{R}/{s}/musik_allein.wav", "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    f, P = welch(x, 44100, nperseg=8192)
    m = (f > 20) & (f < 7900)
    print(f"{s:13s}", " ".join(f"{10 * np.log10(P[(f >= a) & (f < b)].sum() / P[m].sum() + 1e-9):6.1f}" for a, b in B), f"| Schwerpunkt {(f * P)[m].sum() / P[m].sum():.0f} Hz")
