"""Aussprache-Check: Whisper hört das fertige Voiceover ab. usage: python3 tests/hoeren.py <small|medium> <slug…>"""
import sys, os, subprocess
import numpy as np
from faster_whisper import WhisperModel

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
m = WhisperModel(sys.argv[1], device="cpu", compute_type="int8", cpu_threads=4)
for s in sys.argv[2:]:
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{ROOT}/cache/{s}/mix16_raw.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True)
    seg, _ = m.transcribe(np.frombuffer(p.stdout, np.float32), language="de", beam_size=3, condition_on_previous_text=False)
    print("==", s, " ".join(x.text.strip() for x in seg), flush=True)
