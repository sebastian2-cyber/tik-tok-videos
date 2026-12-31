"""Schnelltest VOID WIDE: jede Szene am Anfang (auch negative Zeit durch Überblendung), Mitte, Ende rendern.
usage: python3 tests/edges.py <slug>   (braucht cache/<slug>/plan16.json, also vorher --voice)"""
import sys, os, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "void"))
import numpy as np
from multiprocessing import Pool
import wide as V


def one(a):
    k, t = a
    try:
        s = V.SHS[k]
        c = V.C()
        c.S, c.t = s, t
        V.STORY.SHOTS[k]["vis"](c, V.clamp(t / s.dur), t, s)
        if not np.isfinite(c.img).all():
            return f"Shot {k} t={t:.2f}: NaN/Inf"
        return None
    except Exception:
        return f"Shot {k} t={t:.2f}: " + traceback.format_exc().strip().splitlines()[-3] + " | " + traceback.format_exc().strip().splitlines()[-1]


if __name__ == "__main__":
    slug = sys.argv[1]
    V.init(slug)
    J = [(k, t) for k, s in enumerate(V.SHS) for t in (-V.XF, -0.03, 0.0, 0.05, s.dur * 0.25, s.dur * 0.5, s.dur * 0.75, s.dur - 0.02)]
    with Pool(4, initializer=V.init, initargs=(slug,)) as p:
        bad = [r for r in p.imap_unordered(one, J) if r]
    print("\n".join(sorted(bad)) or f"{slug}: alle {len(J)} Prüfungen ok")
