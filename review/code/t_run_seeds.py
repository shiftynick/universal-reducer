"""run.py's own checks with other seeds for its global random stream (the
file itself is not touched: its text is read, the seed line swapped in
memory, and the result executed). Do any checks pass only with seed 1?
Run: python3 -B t_run_seeds.py seed [seed ...]
"""
import contextlib
import io
import sys
import traceback

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True
source = open("/home/shifty/Work/universal-reducer/run.py").read()
assert source.count("random.seed(1)") == 1
for seed in sys.argv[1:]:
    text = source.replace("random.seed(1)", f"random.seed({seed})")
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            exec(compile(text, "run.py", "exec"), {"__name__": "__main__"})
        lines = out.getvalue().splitlines()
        keep = [l for l in lines if "random walkers: largest" in l or l.startswith("  1,000") or "All checks" in l
                or "the whole row" in l or l.startswith("    nothing") or "rule 30, ring" in l]
        print(f"seed {seed}: " + " | ".join(k.strip()[:110] for k in keep), flush=True)
    except Exception:
        print(f"seed {seed}: FAILED\n{traceback.format_exc()[-1500:]}", flush=True)
