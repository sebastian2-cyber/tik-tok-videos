"""Endabnahme eines fertigen Videos: Länge, Größe, Lautheit, Helligkeit, Bildwechsel, Standbilder, Kontaktbogen.
usage: python3 tests/abnahme.py <slug> [handy]   → cache/<slug>/abnahme.jpg"""
import sys, os, subprocess, re
import numpy as np, cv2

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
slug = sys.argv[1]
f = f"{ROOT}/videos/{slug}/{slug}{'_handy' if 'handy' in sys.argv else ''}.mp4"
info = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height,r_frame_rate,duration", "-of", "compact", f], capture_output=True, text=True).stdout
print(info.strip())
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
print("Lautheit", re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1], "LUFS, Peak", re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)[-1], "dBFS")
w, h = 480, 270
p = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps=5,scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
A = np.frombuffer(p, np.uint8).reshape(-1, h, w, 3)
g = A.astype(np.float32).mean(3)
hell = (g > 110).mean((1, 2))
print(f"{len(A)} Bilder à 0,2 s | heller Anteil {hell.mean() * 100:.0f} % | fast schwarz: {[round(i / 5, 1) for i in np.where(g.max((1, 2)) < 40)[0]]}")
d = np.abs(np.diff(g, axis=0)).mean((1, 2))
st, run = [], 0
for i, x in enumerate(d):
    run = run + 1 if x < 0.25 else 0
    if run == 5:
        st.append(round(i / 5, 1))
print("Stillstand über 1 s bei:", st or "nirgends")
idx = np.linspace(0, len(A) - 1, 36).astype(int)
S = np.vstack([np.hstack([cv2.putText(A[j].copy(), f"{j / 5:.1f}", (6, 18), 0, 0.5, (0, 230, 255), 1) for j in idx[k:k + 6]]) for k in range(0, 36, 6)])
cv2.imwrite(f"{ROOT}/cache/{slug}/abnahme.jpg", S, [1, 85])
