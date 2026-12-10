"""The project's jumps to step 10**18 (and to other huge, not-round step
counts) against the independent Hashlife in hl.py: number of cells that
differ from the background, and a hash that pins down their positions.
Run: python3 -B t_far.py [workers]
"""
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from engine import fast_forward  # noqa: E402
from hl import TooBig, far  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402

FAR = 10**18


def project(rule, radius, start, n, budget=100_000):
    whole, counting, world = reuse_line(rule, budget, radius)
    if n < whole.lead or (n - whole.lead) % whole.period:
        return None
    pocket = whole.pocket
    steps = (n - whole.lead) // whole.period
    state = whole.encode(start)
    if steps:
        state = pocket.apply(fast_forward(pocket, steps).obj, state)
    return world.black(state), world.fingerprint(state)


def job(args):
    rule, radius, start, n = args
    try:
        theirs = project(rule, radius, start, n)
    except OverBudget:
        return ("over budget", rule, radius, start, n)
    try:
        mine = far(rule, radius, start, n)
    except TooBig:
        return ("mine too big", rule, radius, start, n)
    if theirs != mine:
        return ("MISMATCH", rule, radius, start, n, theirs, mine)
    return ("ok", rule, radius, start, n, theirs[0] if theirs else None)


def totalistic(code):
    return sum(((code >> bin(index).count("1")) & 1) << index for index in range(32))


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rng = random.Random(1357)

    def patch():
        return (rng.randrange(-50, 50), rng.getrandbits(40) | 1 | (1 << 39))

    def odd_far():
        return 2 * rng.randrange(10**17, 5 * 10**17) + rng.choice((0, 0, 1))

    jobs = []
    for rule in range(256):
        jobs.append((rule, 1, (0, 1), FAR))
        jobs.append((rule, 1, (0, 1), odd_far()))
        for _ in range(3):
            jobs.append((rule, 1, patch(), FAR))
        jobs.append((rule, 1, patch(), odd_far()))
    wide = [totalistic(code) for code in range(64)] + [rng.getrandbits(32) for _ in range(150)]
    for rule in wide:
        jobs.append((rule, 2, (0, 1), FAR))
        jobs.append((rule, 2, patch(), FAR))
        jobs.append((rule, 2, patch(), odd_far()))
    tally = {}
    agreed_rules = {1: set(), 2: set()}
    with Pool(workers) as pool:
        for k, result in enumerate(pool.imap_unordered(job, jobs, chunksize=2)):
            tally[result[0]] = tally.get(result[0], 0) + 1
            if result[0] == "MISMATCH":
                print(result, flush=True)
            if result[0] == "ok" and result[5] is not None:
                agreed_rules[result[2]].add(result[1])
            if k % 200 == 0:
                print(k, tally, flush=True)
    print("done", tally)
    print("rules with at least one far jump confirmed: radius 1:", len(agreed_rules[1]),
          "radius 2:", len(agreed_rules[2]))
    # the headline one-cell jumps
    for rule in (90, 126, 110, 105, 129, 18, 150):
        print(rule, job((rule, 1, (0, 1), FAR)))
