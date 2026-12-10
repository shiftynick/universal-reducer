"""A measured scale of reducibility, in place of pass or fail.

For each rule and each starting patch, jump to step 2, 4, 8, ... with reuse,
each time from an empty cache, and record how many cache entries the jump
fills. How fast that number grows with the number of steps n is the measure,
summarised as a power of n fitted over the last few doublings measured:

  digits    the cache grows only with the number of digits of n: reuse
            reduces the rule fully. Either the jump to 2**TOP succeeded, or
            the cap stopped a cache that was adding a fixed amount per doubling.
  between   the cache grows like a power of n below 1: reuse exploits part of
            the pattern.
  baseline  the cache grows like n to the power of about 1.5 at the sizes
            measured. Rules with no known pocket, such as 30 and 45, all land
            here with nearly the same counts, so this is what reuse does on
            patternless rows. Running every cell would be the power 2.

Run with: python3 spectrum.py elementary        about 3 minutes
          python3 spectrum.py wider             about 45 minutes
          python3 spectrum.py show FILE.json    summarise an earlier run
The first two write the raw numbers to spectrum_<family>.json, then summarise.
"""

import json
import math
import random
import sys
import time
from multiprocessing import Pool

from finder import patch
from reuse import OverBudget, reuse_line
from translators import jump

CAP = 2_000_000    # stop a rule once one jump fills more cache entries than this
TOP = 60           # largest jump tried is 2**TOP steps
PATCHES = 3        # random 40-cell patches per rule, besides the single black cell
TAIL = 6           # measurements the power is fitted over
FLAT_BELOW = 0.2   # a fitted power under this counts as growing with the digits of n
WORKERS = 8
REGIMES = ("digits", "between", "baseline")


def series(rule, radius, start):
    """Cache entries filled by a jump to 2**k steps, for k = 1, 2, ... A final
    None marks the first jump that passed the cap."""
    filled = []
    for k in range(1, TOP + 1):
        _, counting, world = reuse_line(rule, CAP, radius)
        try:
            jump(counting, start, 1 << k)
        except OverBudget:
            filled.append(None)
            break
        filled.append(world.filled)
    return filled


def power(filled):
    """The cache grows like n to this power: a straight-line fit of log(entries)
    against log(steps) over the last TAIL jumps that finished."""
    points = [(k, math.log2(max(entries, 1))) for k, entries in enumerate(filled) if entries is not None][-TAIL:]
    if len(points) < 3:
        return None
    mean_k = sum(k for k, _ in points) / len(points)
    mean_e = sum(e for _, e in points) / len(points)
    return (sum((k - mean_k) * (e - mean_e) for k, e in points)
            / sum((k - mean_k) ** 2 for k, _ in points))


def regime(filled):
    if filled[-1] is not None:
        return "digits"
    fitted = power(filled)
    if fitted is None:
        return "baseline"
    return "digits" if fitted < FLAT_BELOW else "between" if fitted < 1 else "baseline"


def measure(job):
    rule, radius, starts = job
    return rule, [series(rule, radius, start) for start in starts]


def totalistic(code):
    return sum(((code >> index.bit_count()) & 1) << index for index in range(32))


def summarise(record):
    names = ["one black cell"] + [f"random patch {i}" for i in range(1, len(record["starts"]))]
    filled = record["filled"]
    if record["radius"] == 1:
        groups = {"elementary": list(filled)}
    else:
        counted = {str(totalistic(code)) for code in range(64)}
        groups = {"wider, depending only on the number of black cells": [r for r in filled if r in counted],
                  "wider, random": [r for r in filled if r not in counted]}
    for group, rules in groups.items():
        print(f"\n{group}: {len(rules)} rules, jumps up to 2^{record['top']} steps, cap {record['cap']:,} cache entries")
        print(f"  {'start':<22}" + "".join(f"{name:>10}" for name in REGIMES))
        rows = [(name, [regime(filled[r][i]) for r in rules]) for i, name in enumerate(names)]
        # a rule is only as reducible as its worst random patch
        rows.append(("worst of the patches",
                     [max((regime(series) for series in filled[r][1:]), key=REGIMES.index) for r in rules]))
        for name, regimes in rows:
            print(f"  {name:<22}" + "".join(f"{regimes.count(which):>10}" for which in REGIMES))
        powers = sorted(power(series) for r in rules for series in filled[r] if regime(series) == "baseline")
        if powers:
            inner = powers[len(powers) // 20:len(powers) - len(powers) // 20]
            print(f"  baseline powers: lowest {powers[0]:.2f}, middle {powers[len(powers) // 2]:.2f}, highest {powers[-1]:.2f};"
                  f" nine in ten lie between {inner[0]:.2f} and {inner[-1]:.2f}")
        between = [(int(r), names[i], f"n^{power(series):.2f}", f"stopped after 2^{len(series) - 1}")
                   for r in rules for i, series in enumerate(filled[r]) if regime(series) == "between"]
        for case in between:
            print("  between:", *case)


def main():
    family = sys.argv[1] if len(sys.argv) > 1 else "elementary"
    if family == "show":
        with open(sys.argv[2]) as handle:
            summarise(json.load(handle))
        return
    out = sys.argv[2] if len(sys.argv) > 2 else f"spectrum_{family}.json"
    rng = random.Random(2028)
    if family == "elementary":
        rules, radius = list(range(256)), 1
    else:
        rules = [totalistic(code) for code in range(64)] + [rng.getrandbits(32) for _ in range(300)]
        radius = 2
    starts = [(0, 1)] + [patch(rng) for _ in range(PATCHES)]
    t0 = time.perf_counter()
    with Pool(WORKERS) as pool:
        results = dict(pool.imap_unordered(measure, [(rule, radius, starts) for rule in rules]))
    record = {
        "family": family, "radius": radius, "cap": CAP, "top": TOP,
        "starts": [list(start) for start in starts],
        "filled": {str(rule): results[rule] for rule in rules},
    }
    with open(out, "w") as handle:
        json.dump(record, handle)
    print(f"{family}: {len(rules)} rules measured in {time.perf_counter() - t0:.0f} seconds, written to {out}")
    summarise(record)


if __name__ == "__main__":
    main()
