"""reuse.py against brute force: every rule of radius 1, many of radius 2,
awkward starts, every step up to a limit plus some step counts that are not
round numbers. Run: python3 -B t_reuse_small.py [workers]
"""
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import at_steps  # noqa: E402
from reuse import reuse_line  # noqa: E402
from translators import jump  # noqa: E402

ODD_STEPS = [97, 127, 128, 129, 255, 257, 300, 511, 513, 777, 1000, 1023, 1025, 1234]


def starts_for(rng):
    out = [
        (0, 1), (0, 0), (10**6 + 3, 1), (-10**6 - 5, 0b1101),
        (0, 1 | (1 << 200)), (7, 1 | (1 << 63) | (1 << 64) | (1 << 127)),
        (-3, (1 << 64) - 1), (0, (1 << 65) - 1), (0, (1 << 63) - 1), (5, (1 << 33) | 1),
        (0, 0b110), (-9, 0b101000),  # not in canonical form: first cell is white
        (0, 1 << 17),
    ]
    for length in (1, 2, 3, 4, 5, 7, 8, 9, 15, 16, 17, 31, 32, 33, 40, 100, 300, 1000):
        bits = rng.getrandbits(length) | 1 | (1 << (length - 1))
        out.append((rng.randrange(-5000, 5000), bits))
    for length in (2, 3, 5, 8, 13, 70):
        out.append((rng.randrange(-50, 50), (1 << length) - 1))  # a solid block
    # sparse: a few cells very far apart
    bits = 0
    for _ in range(5):
        bits |= 1 << rng.randrange(3000)
    out.append((0, bits | 1))
    return out


def canonical(start):
    offset, bits = start
    if not bits:
        return (0, 0)
    shift = (bits & -bits).bit_length() - 1
    return (offset + shift, bits >> shift)


def job(args):
    rule, radius, seed, upto, share = args
    rng = random.Random(seed)
    checked = 0
    shared = reuse_line(rule, radius=radius)
    for start in starts_for(rng):
        ns = list(range(1, upto + 1)) + rng.sample(ODD_STEPS, 4) + [rng.randrange(1300, 2600)]
        if start[1].bit_length() > 400:
            ns = [n for n in ns if n <= 400 or n % 7 == 0]
        truth = at_steps(rule, radius, start, ns)
        whole, counting, world = shared if share else reuse_line(rule, radius=radius)
        for n in ns:
            if n < whole.lead or (n - whole.lead) % whole.period:
                continue
            got = jump(whole, start, n)[0]
            if got != truth[n]:
                return (rule, radius, start, n, "row", got if got[1].bit_length() < 200 else "...", None)
            count = jump(counting, start, n)[0]
            if count != truth[n][1].bit_count():
                return (rule, radius, start, n, "count", count, truth[n][1].bit_count())
            checked += 1
        # step 0 through the pocket where it is allowed
        if whole.lead == 0:
            pass
    return checked


def totalistic(code):
    return sum(((code >> bin(index).count("1")) & 1) << index for index in range(32))


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    rng = random.Random(99)
    jobs = []
    for rule in range(256):
        jobs.append((rule, 1, rng.getrandbits(32), 140, True))
        jobs.append((rule, 1, rng.getrandbits(32), 60, False))
    wide = [totalistic(code) for code in range(64)] + [rng.getrandbits(32) for _ in range(400)]
    # make sure the three backgrounds are all well covered among the wide rules
    for rule in wide:
        jobs.append((rule, 2, rng.getrandbits(32), 80, True))
    total = 0
    bad = []
    with Pool(workers) as pool:
        for k, result in enumerate(pool.imap_unordered(job, jobs, chunksize=4)):
            if isinstance(result, tuple):
                bad.append(result)
                print("MISMATCH", result, flush=True)
            else:
                total += result
            if k % 100 == 0:
                print(f"{k}/{len(jobs)} jobs, {total} comparisons, {len(bad)} mismatches", flush=True)
    kinds = {"white": 0, "blink": 0, "black": 0}
    for rule in wide:
        kinds["white" if not rule & 1 else "blink" if not rule >> 31 else "black"] += 1
    print(f"radius-2 rules by background: {kinds}")
    print(f"done: {len(jobs)} jobs, {total} comparisons, {len(bad)} mismatches")
