"""Per-rule pass rates behind the census's all-or-nothing tests.

  patches   how many of N random 40-cell patches reach step 1e18 within the
            finder's budget (the census needs 12 out of 12)
  settles   how many of N random ring starts fall into a loop within the
            finder's budget, per ring size (the census needs 6 of 6 on each
            of three sizes)
Run: python3 -B t_rates.py [workers]
"""
import sys
from multiprocessing import Pool
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from finder import RING_WIDTHS, SETTLE_WITHIN, patch, reaches, ring_step  # noqa: E402
from translators import cycling  # noqa: E402

N_PATCH = 120
N_RING = 60
PATCH_RULES = [18, 122, 126, 146, 182, 105, 107, 110, 124, 129, 153, 161, 165, 183, 195,
               22, 54, 106, 109, 120, 137, 147, 151, 193, 73, 94, 133, 41, 97, 121]
SETTLE_RULES = [41, 97, 107, 121, 73, 109, 181, 110, 124, 137, 193, 54, 147, 94, 133, 62, 118, 131, 145]


def patch_rate(rule):
    rng = Random(5000 + rule)
    passed = sum(reaches(rule, patch(rng)) is not None for _ in range(N_PATCH))
    return ("patch", rule, passed)


def settle_rate(rule):
    rng = Random(9000 + rule)
    out = []
    for width in RING_WIDTHS:
        step = ring_step(rule, width)
        ok = sum(cycling(step, rng.getrandbits(width), budget=SETTLE_WITHIN * width) is not None
                 for _ in range(N_RING))
        out.append(ok)
    return ("settle", rule, out)


def run(job):
    kind, rule = job
    return patch_rate(rule) if kind == "patch" else settle_rate(rule)


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    jobs = [("settle", r) for r in SETTLE_RULES] + [("patch", r) for r in PATCH_RULES]
    with Pool(workers) as pool:
        for result in pool.imap(run, jobs):
            if result[0] == "patch":
                _, rule, passed = result
                p = passed / N_PATCH
                print(f"patches  rule {rule:3}: {passed}/{N_PATCH} pass  ->  chance of 12 out of 12: {p ** 12:.2f}", flush=True)
            else:
                _, rule, oks = result
                chance = 1.0
                for ok in oks:
                    chance *= (ok / N_RING) ** 6
                print(f"settles  rule {rule:3}: {oks} of {N_RING} on rings {RING_WIDTHS}  ->  chance of passing the census test: {chance:.2f}", flush=True)
