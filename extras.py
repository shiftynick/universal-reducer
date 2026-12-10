"""The checks behind numbers in FINDINGS.md that run.py, wider.py and
spectrum.py do not print. Each came out of the review of the first write-up.

  1. What one black cell has become by step 10^18.
  2. How soon a blurred picture goes all one colour.
  3. How much the census rows move with the random starts drawn.
  4. Whether small-patch pockets survive wider patches.
  5. How often single patches pass, for the rules near a budget.
  6. How the share of rules that settle depends on how long the test waits.

Run with: python3 extras.py      about two minutes on eight processor cores
"""

import random
from multiprocessing import Pool

import finder
from finder import GROUPS, ONE_CELL, find, group, patch, reaches, ring_step
from reuse import OverBudget, reuse_line
from translators import DIRECT_RULES, EMPTY_RULES, STILL_RULES, coarse_grained, coarse_search, jump

WORKERS = 8
FAR = 10**18
SEEDS = (2026, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11)   # 2026 is the seed run.py uses
BLUR_RING, BLUR_STARTS, BLUR_PATIENCE = 96, 200, 200
WIDE = (40, 80, 160, 320)
WIDE_PATCHES = 12
RATE_PATCHES = 120
WAITS = (5, 20, 80, 320)   # ring-widths of steps allowed before a row must be in a loop
WIDER_SAMPLE = 300


def one_cell(rule):
    """Black cells left at step FAR from one black cell, or None if reuse runs out of budget."""
    try:
        return jump(reuse_line(rule, finder.REUSE_BUDGET)[1], ONE_CELL, FAR)[0]
    except OverBudget:
        return None


def moving_blur(rule):
    if rule in DIRECT_RULES:
        return False
    runnable = {coarse for _, _, coarse in coarse_search(rule)
                if coarse in DIRECT_RULES and coarse not in EMPTY_RULES}
    return bool(runnable - set(STILL_RULES))


def blur_life(rule):
    """The longest, over random starts, that the blurred picture kept two colours."""
    rng = random.Random(rule)
    translation = coarse_grained(rule, BLUR_RING)
    step = ring_step(rule, BLUR_RING)
    uniform = (0, (1 << (BLUR_RING // translation.period)) - 1)
    longest = 0
    for _ in range(BLUR_STARTS):
        state, lived = rng.getrandbits(BLUR_RING), 0
        while translation.feature(state) not in uniform and lived < BLUR_PATIENCE:
            for _ in range(translation.period):
                state = step(state)
            lived += 1
        longest = max(longest, lived)
    return rule, longest


def census(seed):
    rng = random.Random(seed)
    return seed, [GROUPS.index(group(find(rule, rng))) for rule in range(256)]


def wide_patches(job):
    """How many random patches of this width reuse carries to step FAR."""
    rule, width, count = job
    rng = random.Random(1000 * rule + width)
    passed = 0
    for _ in range(count):
        start = (rng.randrange(-50, 50), rng.getrandbits(width) | 1 | (1 << (width - 1)))
        passed += reaches(rule, start) is not None
    return rule, width, passed


def first_wait(job):
    """The shortest wait in WAITS within which every start settles, and what reuse finds."""
    rule, radius, with_reuse = job
    settled = None
    for wait in WAITS:
        finder.SETTLE_WITHIN = wait
        if finder.settles(rule, random.Random(rule), radius) is not None:
            settled = wait
            break
    if not with_reuse:
        return settled, None, None
    rng = random.Random(rule + 1)
    one = reaches(rule, ONE_CELL, radius) is not None
    every = one and all(reaches(rule, patch(rng), radius) is not None for _ in range(finder.PATCHES))
    return settled, one, every


def main():
    with Pool(WORKERS) as pool:
        left = pool.map(one_cell, range(256))
        reached = [count for count in left if count is not None]
        print(f"1. One black cell at step 10^18: reuse got there for {len(reached)} rules."
              f" The cell had died out in {sum(1 for c in reached if c == 0)},"
              f" fewer than 200 black cells were left in {sum(1 for c in reached if 0 < c < 200)},"
              f" and 200 or more in {sum(1 for c in reached if c >= 200)}.")

        lives = dict(pool.map(blur_life, [rule for rule in range(256) if moving_blur(rule)]))
        kept = sorted(rule for rule, life in lives.items() if life >= BLUR_PATIENCE)
        short = [life for life in lives.values() if life < BLUR_PATIENCE]
        print(f"\n2. Blurred pictures, {BLUR_STARTS} random starts on a ring of {BLUR_RING} cells:"
              f" {len(lives)} rules have a blurred version that moves."
              f" For {len(short)} the picture was all one colour within {max(short)} blurred steps from every start."
              f" Still two colours after {BLUR_PATIENCE} blurred steps: {kept}.")

        rows = dict(pool.map(census, SEEDS))
        base = rows[SEEDS[0]]
        sizes = [[row.count(g) for row in rows.values()] for g in range(len(GROUPS))]
        movers = sorted(rule for rule in range(256) if len({row[rule] for row in rows.values()}) > 1)
        print(f"\n3. The census over {len(SEEDS)} seeds. Rules in each row, smallest to largest:")
        for name, size in zip(GROUPS, sizes):
            if max(size):
                print(f"     {name}: {min(size)} to {max(size)}")
        print(f"   rules that change row: {movers}")

        second_row = [rule for rule in range(256) if base[rule] == 1]
        results = pool.map(wide_patches, [(rule, width, WIDE_PATCHES) for rule in second_row for width in WIDE])
        print(f"\n4. The {len(second_row)} rules reducible only from small patches, {WIDE_PATCHES} random patches at each width:")
        for width in WIDE:
            failed = sorted((rule, WIDE_PATCHES - passed) for rule, w, passed in results if w == width and passed < WIDE_PATCHES)
            print(f"     {width} cells: {len(second_row) - len(failed)} rules pass every patch;"
                  f" (rule, patches failed): {failed}")

        near = sorted(set(movers) | {rule for rule in range(256) if base[rule] == 2})
        rates = pool.map(wide_patches, [(rule, 40, RATE_PATCHES) for rule in near])
        print(f"\n5. Share of {RATE_PATCHES} random 40-cell patches that pass, for rules that change row or sit in the third row:")
        print("     " + ", ".join(f"rule {rule}: {100 * passed / RATE_PATCHES:.0f}%" for rule, _, passed in rates))

        rng = random.Random(2027)
        sample = [rng.getrandbits(32) for _ in range(WIDER_SAMPLE)]
        narrow = pool.map(first_wait, [(rule, 1, False) for rule in range(256)])
        wide = pool.map(first_wait, [(rule, 2, True) for rule in sample])
        print("\n6. Share that settles, by how long the test waits (in ring-widths of steps):")
        for wait in WAITS:
            share = sum(1 for settled, _, _ in narrow if settled is not None and settled <= wait) / 256
            print(f"     elementary, wait {wait}: {100 * share:.1f}%")
        print(f"   {WIDER_SAMPLE} random wider rules: settles / restless but reducible from every patch /"
              " only from one cell / nothing found")
        for wait in WAITS:
            split = [0, 0, 0, 0]
            for settled, one, every in wide:
                split[0 if settled is not None and settled <= wait else 1 if every else 2 if one else 3] += 1
            print(f"     wait {wait}: " + " / ".join(f"{100 * count / WIDER_SAMPLE:.1f}%" for count in split))


if __name__ == "__main__":
    main()
