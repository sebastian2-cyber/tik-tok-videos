"""render_doku_shot.py <slug> <idx> <frames> <outdir> [--preview] [--still]
Renders every 2nd frame (1,3,5,...); the compositor blends the in-betweens."""
import sys, os, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import space as S
import bpy

slug, idx, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
root = os.path.dirname(HERE)
p = os.path.join(root, "videos", slug, "story.py")
spec = importlib.util.spec_from_file_location("story", p)
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
S.reset("preview" if "--preview" in sys.argv else "final")
story.SHOTS[idx]["scene"](n)
sc = bpy.context.scene
os.makedirs(out, exist_ok=True)
if "--still" in sys.argv:
    for f in (1, max(1, n // 2) | 1):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(out, f"still_{f:04d}.jpg")
        bpy.ops.render.render(write_still=True)
else:
    sc.frame_start, sc.frame_end, sc.frame_step = 1, n, 2
    sc.render.filepath = os.path.join(out, "f_")
    bpy.ops.render.render(animation=True)
    open(os.path.join(out, "DONE"), "w").write("ok")
