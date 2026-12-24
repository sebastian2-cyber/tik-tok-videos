"""Wie lange steht jeder große Titel? usage: python3 tests/titel.py <slug…>  (unter 0,9 s = zu kurz zum Lesen)"""
import json, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path[:0] = [os.path.join(R, "void"), os.path.join(R, "doku")]
import wide as V, make_doku as MD
for slug in sys.argv[1:]:
    st = MD.load_story(slug)
    shots = json.load(open(f"{R}/cache/{slug}/plan16.json"))["shots"]
    for q in V.build_titles(shots, st):
        d = q["off"] - q["on"]
        print(f"{slug} Szene {q['k']:2d} {q['text']:20s} {q['on']:6.2f} s  {d:4.1f} s {'  <-- ZU KURZ' if d < 0.9 else ''}")
