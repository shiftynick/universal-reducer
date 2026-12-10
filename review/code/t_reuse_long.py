"""reuse.py against brute force a long way out: tens of thousands of steps,
step counts that are not round numbers, one cell and random patches, all
three kinds of background, radius 1 and 2. Also the "a steps, then b more"
path through one shared cache.
Run: python3 -B t_reuse_long.py [workers]
"""
import random
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import at_steps  # noqa: E402
from engine import fast_forward  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import jump  # noqa: E402

FAR_STEPS = [9999, 10007, 16383, 16385, 23456, 32767, 32769, 40001, 50000, 65535, 65537,
             77777, 99991, 100003, 131071, 131073, 200003]
MID_STEPS = [1999, 3001, 4097, 6007, 8191, 9973]
BUDGET = 1_500_000


def job(args):
    rule, radius, start, steps, label = args
    t0 = time.perf_counter()
    whole, counting, world = reuse_line(rule, BUDGET, radius)
    ns = sorted({n - (n - whole.lead) % whole.period for n in steps})
    truth = at_steps(rule, radius, start, ns)
    done = []
    previous = None  # (n, world state) from the last jump, for the two-leg check
    for n in ns:
        try:
            got = jump(whole, start, n)[0]
            if got != truth[n]:
                return ("MISMATCH row", rule, radius, start, n, label)
            if jump(counting, start, n)[0] != truth[n][1].bit_count():
                return ("MISMATCH count", rule, radius, start, n, label)
            # two legs through the same cache: to the previous n, then on to this one
            pocket = whole.pocket
            if previous is not None:
                m, state_m = previous
                legs = (n - m) // whole.period
                onward = pocket.apply(fast_forward(pocket, legs).obj, state_m)
                if whole.decode(onward) != truth[n]:
                    return ("MISMATCH two legs", rule, radius, start, (m, n), label)
            pocket_steps = (n - whole.lead) // whole.period
            previous = (n, pocket.apply(fast_forward(pocket, pocket_steps).obj, whole.encode(start)))
            done.append(n)
        except OverBudget:
            break
    return ("ok", rule, radius, label, done, world.filled, round(time.perf_counter() - t0, 1))


def totalistic(code):
    return sum(((code >> bin(index).count("1")) & 1) << index for index in range(32))


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rng = random.Random(2468)
    jobs = []

    def patch(length=40):
        return (rng.randrange(-50, 50), rng.getrandbits(length) | 1 | (1 << (length - 1)))

    tame = [90, 150, 60, 102, 18, 22, 126, 54, 110, 124, 62, 94, 105, 129, 1, 57, 137, 193, 147, 151,
            182, 146, 122, 161, 183, 107, 109, 120, 106, 153, 165, 195, 26, 154, 184, 41, 97, 121, 133, 73]
    wild = [30, 45, 86, 135, 149, 225, 169, 75, 89, 101, 73]
    for rule in tame:
        jobs.append((rule, 1, (0, 1), FAR_STEPS, "one cell"))
        jobs.append((rule, 1, patch(), FAR_STEPS, "patch 40"))
        jobs.append((rule, 1, patch(300), FAR_STEPS[:11], "patch 300"))
    for rule in wild:
        jobs.append((rule, 1, (0, 1), MID_STEPS, "one cell"))
        jobs.append((rule, 1, patch(), MID_STEPS, "patch 40"))
    for code in range(64):
        jobs.append((totalistic(code), 2, (0, 1), MID_STEPS + FAR_STEPS[:8], "totalistic one cell"))
        jobs.append((totalistic(code), 2, patch(), MID_STEPS + FAR_STEPS[:4], "totalistic patch"))
    for _ in range(120):
        rule = rng.getrandbits(32)
        jobs.append((rule, 2, (0, 1), MID_STEPS + FAR_STEPS[:6], "random wide one cell"))
        jobs.append((rule, 2, patch(), MID_STEPS + FAR_STEPS[:4], "random wide patch"))
    rng.shuffle(jobs)
    checked = 0
    furthest = 0
    bad = 0
    cut = 0
    with Pool(workers) as pool:
        for k, result in enumerate(pool.imap_unordered(job, jobs)):
            if result[0] != "ok":
                bad += 1
                print(result, flush=True)
                continue
            _, rule, radius, label, done, filled, seconds = result
            checked += len(done)
            if done:
                furthest = max(furthest, done[-1])
            print(f"{k + 1}/{len(jobs)} rule {rule} r{radius} {label}: {len(done)} step counts, "
                  f"last {done[-1] if done else None}, {filled:,} entries, {seconds}s", flush=True)
    print(f"done: {len(jobs)} jobs, {checked} step counts compared (each: row, count, two legs), "
          f"furthest step {furthest}, mismatches {bad}")
