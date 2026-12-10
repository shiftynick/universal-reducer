"""Targets 4 and 5: statements checked against a control the write-up did not run.

a. Averaging row: is the jump to 1e18 right?  (control: the shares must add up to 1)
b. "Rule 30 gets no help" from reuse: growth of the cache over more than two sizes.
c. Blurring row: how long does the blurred picture carry any information?
d. "Chaotic rules turned predictable from small starts": is that the hidden-rule-90 pocket again?

Run with: python3 -u -B t4_checks.py
"""

import math
import random
import resource
import sys

resource.setrlimit(resource.RLIMIT_AS, (4 * 2**30, 4 * 2**30))
sys.dont_write_bytecode = True
sys.path.insert(0, "/home/shifty/Work/universal-reducer")

from finder import ring_step  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import (  # noqa: E402
    DIRECT_RULES, EMPTY_RULES, STILL_RULES, averaged_walk, coarse_grained, coarse_search,
    emulation_scale, jump,
)

random.seed(8)

# ---------------------------------------------------------------------------
print("a. Averaging row: 20,000 walkers on a ring of 51, the engine's prediction far out")
WIDTH, CROWD = 51, 20_000
t = averaged_walk(WIDTH, CROWD)
start = [WIDTH // 2] * CROWD
rng = random.Random(1)
print("   After about 10,000 steps every walker is equally likely to be in any cell (the slowest mode has")
print(f"   shrunk by {math.cos(math.pi / WIDTH) ** 10_000:.0e}), so from then on the true share of each cell is 1/51 = {1 / WIDTH:.5f},")
print("   and a real crowd is 20,000 independent uniform positions. The pocket's own `close` is the judge.")
print(f"   {'steps':>8}  {'predicted shares add up to':>27}  {'smallest':>9}  {'largest':>9}  passes its own tolerance against 20 real crowds")
for exponent in (4, 6, 9, 12, 13, 14, 15, 16, 17, 18):
    n = 10 ** exponent
    predicted, result = jump(t, start, n)
    passes = sum(t.close(predicted, t.feature([rng.randrange(WIDTH) for _ in range(CROWD)])) for _ in range(20))
    print(f"   {'1e' + str(exponent):>8}  {sum(predicted):>27.6f}  {min(predicted):>9.5f}  {max(predicted):>9.5f}  {passes}/20")
print("   Cause: combining two spreads multiplies their totals, so a total of 1 - e becomes 1 - 2e at every doubling.\n")

# ---------------------------------------------------------------------------
print("b. Reuse from one black cell: cache entries against steps (write-up: rule 30 'gets no help')")
print("   If reuse gave no help at all the cache would grow like the number of cells computed, steps squared:")
print("   exponent 2. Exponent = log(ratio of entries) / log(ratio of steps) between consecutive rows.")
for rule in (90, 110, 30, 45):
    previous = None
    line = []
    for k in range(0, 8):
        n = 250 * 2 ** k
        _, counting, world = reuse_line(rule, 2_500_000)
        try:
            jump(counting, (0, 1), n)
        except OverBudget:
            line.append(f"{n:>6}: over 2,500,000")
            break
        slope = "" if previous is None else f" (exp {math.log(world.filled / previous[1]) / math.log(n / previous[0]):.2f})"
        line.append(f"{n:>6}: {world.filled:>9,}{slope}")
        previous = (n, world.filled)
    print(f"   rule {rule:>3}  " + "  ".join(line), flush=True)
print()

# ---------------------------------------------------------------------------
print("c. Blurring: the 35 rules with 'an exact blurred version that moves and that the algorithm can run'")
MOVES = [44, 100, 105, 130, 132, 134, 140, 144, 146, 148, 152, 153, 156, 158, 162, 165, 176, 178, 182, 186, 188,
         190, 194, 195, 196, 198, 203, 206, 214, 217, 220, 222, 230, 242, 246]
RING = 96
kinds = {"cancel": [], "spread": []}
life = {}
for rule in MOVES:
    targets = {g for _, _, g in coarse_search(rule)}
    runnable = {g for g in targets if g in DIRECT_RULES and g not in EMPTY_RULES and g not in STILL_RULES}
    families = {DIRECT_RULES[g][0] for g in runnable}
    kinds["cancel" if "cancel" in families else "spread"].append(rule)
    tr = coarse_grained(rule, RING)
    real = ring_step(rule, RING)
    coarse_cells = RING // tr.period
    uniform = (0, (1 << coarse_cells) - 1)
    lifetimes = []
    for _ in range(40):
        state = random.getrandbits(RING)
        last = 0
        for coarse_step in range(1, 4 * coarse_cells):
            for _ in range(tr.period):
                state = real(state)
            if tr.feature(state) not in uniform:
                last = coarse_step
        lifetimes.append(last if tr.feature(random.getrandbits(RING)) is not None else last)
    life[rule] = (sorted(lifetimes)[len(lifetimes) // 2], max(lifetimes), tr.note)
print(f"   every runnable blurred rule is a spreading rule (all-black or any-black wins): {len(kinds['spread'])} rules")
print(f"   at least one is a cancelling (XOR) rule: {len(kinds['cancel'])} rules: {kinds['cancel']}")
print(f"   From 40 random starts on a ring of {RING}: the last blurred step (out of {4 * RING // 3}+ tried) at which the TRUE blurred")
print("   picture was anything other than all white or all black (median, worst):")
dead = [r for r in MOVES if life[r][1] <= 3]
print(f"   blank within 3 blurred steps from every random start: {len(dead)} rules: {dead}")
for rule in MOVES:
    if rule not in dead:
        print(f"     rule {rule}: median {life[rule][0]}, worst {life[rule][1]}   [{life[rule][2]}]")
print(f"   rule 146 (the write-up's example): median {life[146][0]}, worst {life[146][1]}   [{life[146][2]}]\n")

# ---------------------------------------------------------------------------
print("d. Rules 18 and 146 from random 40-cell patches: when does the row enter the thinly-spread set")
print("   (all black cells an even distance apart), where the proof says the rule IS rule 90 for ever?")
for rule in (18, 146, 126, 122, 182):
    scale = emulation_scale(rule)
    if not scale:
        print(f"   rule {rule}: no hidden rule 90 of the kind the proof searches for (scales 1 to 4)")
        continue
    steps, width = 6000, 12200
    step = ring_step(rule, width)
    entered = []
    for _ in range(12):
        cells = (random.getrandbits(40) | 1 | (1 << 39)) << (width // 2)
        last_bad = 0
        for n in range(1, steps + 1):
            cells = step(cells)
            low = (cells & -cells).bit_length() - 1
            aligned = cells >> low
            # thin: every black cell sits an even distance from the lowest one
            if aligned & int("10" * (aligned.bit_length() // 2 + 1), 2):
                last_bad = n
        entered.append(last_bad)
    print(f"   rule {rule}: last step (of {steps}) at which a patch was NOT thinly spread, 12 patches: {sorted(entered)}")
