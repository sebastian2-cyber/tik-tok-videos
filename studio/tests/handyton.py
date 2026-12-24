"""Hört man die Musik am Handy? Misst nur, was ein Handy-Lautsprecher abspielt (ab ~250 Hz): Musik gegen Stimme.
usage: handyton.py <slug…>   (Vorbild @logan.void in Pausen: siehe VOID.md)"""
import sys, os, json, subprocess
import numpy as np
from scipy.signal import butter, sosfiltfilt
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")
SR = 44100
HP = butter(4, 250, "high", fs=SR, output="sos")
d = lambda p: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
r = lambda y, a, b: np.sqrt((y[int(a * SR):int(b * SR)] ** 2).mean()) + 1e-9
L = lambda x: 20 * np.log10(x)
if __name__ == "__main__":
    for s in sys.argv[1:]:
        p = f"{R}/{s}/plan16.json"
        P = json.load(open(p if os.path.exists(p) else f"{R}/{s}/plan.json"))
        P = P["shots"] if isinstance(P, dict) else P
        W = [w for q in P for l in q["lines"] for w in l["words"]]
        W = [(w[-2], w[-1]) if isinstance(w, list) else tuple(list(w.values())[-2:]) for w in W]
        m, x = d(f"{R}/{s}/musik_allein.wav"), d(f"{R}/{s}/mix_musik.wav")
        mh, xh = sosfiltfilt(HP, m), sosfiltfilt(HP, x)
        an = [(a, b) for a, b in W if b - a > .15 and r(m, a, b) > 1e-4]
        pa = [(a[1] + .3, b[0] - .1) for a, b in zip(W, W[1:]) if b[0] - a[1] > .6 and r(m, a[1] + .3, b[0] - .1) > 1e-4]
        f = lambda y, z, I: L(np.median([r(y, *i) for i in an]) / np.median([r(z, *i) for i in I]))
        print(f"{s:13s} alles: unter Stimme {f(x, m, an):5.1f} dB, Pausen {f(x, m, pa) if pa else float('nan'):5.1f} dB | Handy: unter Stimme {f(xh, mh, an):5.1f} dB, Pausen {f(xh, mh, pa) if pa else float('nan'):5.1f} dB")
