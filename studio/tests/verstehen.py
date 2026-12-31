"""Versteht man die Stimme noch? Whisper hört den Mix mit und ohne Musik, verglichen mit dem Skript. usage: verstehen.py <slug…>"""
import sys, os, json, re, subprocess, difflib
import numpy as np
from faster_whisper import WhisperModel
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")
m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=2)
norm = lambda s: re.sub(r"[^a-zäöüß0-9 ]", " ", s.lower()).split()
for s in sys.argv[1:]:
    p = f"{R}/{s}/plan16.json"
    alt = os.path.exists(p)
    P = json.load(open(p if alt else f"{R}/{s}/plan.json"))
    P = P["shots"] if isinstance(P, dict) else P
    soll = norm(" ".join(w[0] if isinstance(w, list) else str(list(w.values())[0]) for q in P for l in q["lines"] for w in l["words"]))
    o = []
    for f in ("mix16.wav" if alt else "mix_n.wav", "mix_musik.wav"):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{R}/{s}/{f}", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
        ist = norm(" ".join(q.text for q in m.transcribe(x, language="de", beam_size=1, condition_on_previous_text=False)[0]))
        sm = difflib.SequenceMatcher(None, soll, ist, autojunk=False)
        o.append((sum(b.size for b in sm.get_matching_blocks()) / len(soll) * 100, [(" ".join(soll[a:b]), " ".join(ist[c:d])) for t, a, b, c, d in sm.get_opcodes() if t != "equal"]))
    print(f"{s}: ohne Musik {o[0][0]:.0f} %, mit Musik {o[1][0]:.0f} % | nur mit Musik anders: {[q for q in o[1][1] if q not in o[0][1]][:8]}", flush=True)
