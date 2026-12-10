"""The radius-2 part of t_reuse_small.py again, with a cap on the cache so
chaotic rules cannot eat the machine: when a jump passes the cap, the rest
of that start is skipped (and counted).
Run: python3 -B t_reuse_wide.py [workers]
"""
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import at_steps  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import jump  # noqa: E402
from t_reuse_small import ODD_STEPS, starts_for, totalistic  # noqa: E402

CAP = 400_000


def job(args):
    rule, seed, upto = args
    rng = random.Random(seed)
    checked = skipped = 0
    for start in starts_for(rng):
        ns = list(range(1, upto + 1)) + rng.sample(ODD_STEPS, 4) + [rng.randrange(1300, 2600)]
        if start[1].bit_length() > 400:
            ns = [n for n in ns if n <= 300]
        truth = at_steps(rule, 2, start, ns)
        whole, counting, world = reuse_line(rule, CAP, radius=2)  # one cache for all the step counts
        try:
            for n in ns:
                if n < whole.lead or (n - whole.lead) % whole.period:
                    continue
                got = jump(whole, start, n)[0]
                if got != truth[n]:
                    return ("MISMATCH", rule, start, n, "row")
                if jump(counting, start, n)[0] != truth[n][1].bit_count():
                    return ("MISMATCH", rule, start, n, "count")
                checked += 1
        except OverBudget:
            skipped += 1
    return ("ok", checked, skipped, "white" if not rule & 1 else "blink" if not rule >> 31 else "black")


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    rng = random.Random(4242)
    wide = [totalistic(code) for code in range(64)] + [rng.getrandbits(32) for _ in range(240)]
    jobs = [(rule, rng.getrandbits(32), 70) for rule in wide]
    total = cut = bad = 0
    kinds = {}
    with Pool(workers) as pool:
        for k, result in enumerate(pool.imap_unordered(job, jobs)):
            if result[0] != "ok":
                bad += 1
                print(result, flush=True)
                continue
            total += result[1]
            cut += result[2]
            kinds[result[3]] = kinds.get(result[3], 0) + 1
            if k % 20 == 0:
                print(f"{k}/{len(jobs)} rules, {total} comparisons, {cut} starts cut short by the cap, {bad} mismatches", flush=True)
    print(f"done: {len(jobs)} radius-2 rules {kinds}, {total} comparisons, {cut} starts cut short, {bad} mismatches")
