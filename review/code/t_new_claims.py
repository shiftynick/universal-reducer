"""Claims that are new in the revised FINDINGS.md and that no script in the
project folder produces, re-derived here.
Run: python3 -B t_new_claims.py
"""
import sys
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import ring_stepper  # noqa: E402
from hl import far  # noqa: E402
import finder  # noqa: E402
import translators as T  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import jump  # noqa: E402

FAR = 10**18

# (a) one black cell at step 10^18: how much pattern is left?
died = small = big = failed = disagree = 0
for rule in range(256):
    _, counting, world = reuse_line(rule, 100_000)
    try:
        count = jump(counting, (0, 1), FAR)[0]
    except OverBudget:
        failed += 1
        continue
    mine = far(rule, 1, (0, 1), FAR)
    disagree += mine[0] != count
    if count == 0:
        died += 1
    elif count < 200:
        small += 1
    else:
        big += 1
print(f"(a) one black cell at step 1e18: no answer {failed}; nothing differs from the background {died}; "
      f"1 to 199 cells {small}; 200 or more {big}; counts differing from the independent Hashlife: {disagree}")

# (b) the blurred pictures of the 35 rules whose blur "moves"
rng = Random(11)
width = 96
keeps = []
for rule in range(256):
    if rule in T.DIRECT_RULES:
        continue
    targets = {g for _, _, g in T.coarse_search(rule)}
    runnable = {g for g in targets if g in T.DIRECT_RULES and g not in T.EMPTY_RULES}
    if not runnable - set(T.STILL_RULES):
        continue
    t = T.coarse_grained(rule, width)
    cells = width // t.period
    worst = 0
    for _ in range(40):
        state = rng.getrandbits(width)
        k = 0
        while True:
            picture = jump(t, state, k * t.period)[0] if k else t.feature(state)
            if picture in (0, (1 << cells) - 1) or k > 60:
                break
            k += 1
        worst = max(worst, k)
    if worst > 7:
        keeps.append((rule, worst if worst <= 60 else ">60"))
print(f"(b) of the 35 rules, blurred picture NOT all one colour within 7 blurred steps from some random start: {keeps}")

# (c) wider patches for the 15 rules of the census's second row
second_row = [18, 105, 107, 110, 122, 124, 126, 129, 146, 153, 161, 165, 182, 183, 195]
rng = Random(12)
for length in (80, 160, 320):
    fails = {}
    for rule in second_row:
        bad = 0
        for _ in range(12):
            start = (rng.randrange(-50, 50), rng.getrandbits(length) | 1 | (1 << (length - 1)))
            bad += finder.reaches(rule, start) is None
        if bad:
            fails[rule] = bad
    print(f"(c) {length}-cell patches, 12 each: rules with failures (out of 12): {fails}", flush=True)

# (d) the eleven "nothing found" rules at twenty times the reuse budget, one cell and 3 patches
rng = Random(13)
still = []
for rule in (30, 45, 73, 75, 86, 89, 101, 135, 149, 169, 225):
    _, counting, world = reuse_line(rule, 2_000_000)
    try:
        jump(counting, (0, 1), FAR)
        still.append((rule, "one cell now reaches 1e18", world.filled))
    except OverBudget:
        pass
print(f"(d) of the 11 'nothing found' rules, reaching 1e18 from one cell with 2,000,000 entries: {still}")
