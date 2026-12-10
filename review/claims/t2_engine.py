"""Target 2: what the engine contributes, row by row, and where "run any program" enters.

1. The engine as a for-loop: rule 30 itself "fits" the unextended form.
2. Repetition row: the engine's 82 combines replaced by one remainder.
3. Reuse rows: the same jumps with zero engine combines.
4. Where the time goes in every scoreboard row: translator, combine, apply.

Run with: python3 -B t2_engine.py
"""

import dataclasses
import random
import resource
import sys
import time

resource.setrlimit(resource.RLIMIT_AS, (4 * 2**30, 4 * 2**30))  # never take more than 4 GB on the shared machine

sys.dont_write_bytecode = True
sys.path.insert(0, "/home/shifty/Work/universal-reducer")

from engine import Pocket, fast_forward  # noqa: E402
from finder import ring_step  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import (  # noqa: E402
    additive_ca, averaged_walk, coarse_grained, coarse_search, conserved_count, cycling,
    direct_rule, emulation_scale, jump, linear, sparse_nested,
)

BIG = 10**18
random.seed(3)

# ---------------------------------------------------------------------------
print("1. The engine as a for-loop (the form before any addition: step, combine, apply, size)")
WIDTH = 257
step30 = ring_step(30, WIDTH)
start = random.getrandbits(WIDTH)
for steps in (10, 100, 1000):
    calls = [0]

    def advance(state, _same):
        calls[0] += 1
        return step30(state)

    pocket = Pocket(step=start, combine=advance, apply=lambda obj, _state: obj, size=lambda obj: WIDTH)
    result = fast_forward(pocket, 2 ** steps)
    truth = start
    for _ in range(steps):
        truth = step30(truth)
    assert pocket.apply(result.obj, None) == truth
    print(f"   rule 30, ring of {WIDTH}: fast_forward(pocket, 2**{steps}) returned the row after {steps} real steps; "
          f"combines {result.combines}, largest object {result.largest} bits, rule applications {calls[0]}")
print("   The engine accepted it and the answer is right. No pocket of rule 30 was used: one combine is one real step.\n")

# ---------------------------------------------------------------------------
print("2. Repetition row (rule 30 on a ring of 18): what the 82 combines compute")
W30 = 18
full = (1 << W30) - 1


def rule30(cells):
    left = ((cells << 1) | (cells >> (W30 - 1))) & full
    right = ((cells >> 1) | (cells << (W30 - 1))) & full
    return left ^ (cells | right)


t = cycling(rule30, 1)
path = t.decode.__self__                      # the list of states the translator recorded
lead_in = t.encode.__self__[rule30(path[-1])]  # where the loop re-enters the path
period = len(path) - lead_in
for n in (BIG, BIG + 7, 12345678901234567, 3 * 10**17 + 1):
    by_engine, result = jump(t, 1, n)
    by_remainder = path[n if n < len(path) else lead_in + (n - lead_in) % period]
    assert by_engine == by_remainder
print(f"   translator ran {t.steps_run:,} real steps and stored them; loop of {period:,} after a lead-in of {lead_in:,}")
print(f"   engine: {result.combines} combines, each `wrap(a + b)` on step counts. Same four answers from one line:")
print("   path[lead_in + (n - lead_in) % period]. The engine's output is n reduced round the loop.\n")

# ---------------------------------------------------------------------------
print("3. Reuse rows: the engine's recipe against recipes the translator builds itself (zero engine combines)")
CAP = 300_000  # table entries; a run that passes this is stopped and shown as "over"


def halved(world, n, memo):
    """n = floor(n/2) + ceil(n/2), all the way down."""
    if n == 1:
        return world.base
    if n not in memo:
        memo[n] = world.then(halved(world, n // 2, memo), halved(world, n - n // 2, memo))
    return memo[n]


def power_first(world, n, memo):
    """n = (largest power of two below n) + the rest: the engine's own pieces, joined in the opposite order."""
    if n == 1:
        return world.base
    if n not in memo:
        top = 1 << ((n - 1).bit_length() - 1)
        memo[n] = world.then(power_first(world, top, memo), power_first(world, n - top, memo))
    return memo[n]


def without_engine(rule, start_state, build):
    _, counting, world = reuse_line(rule, CAP)
    n = BIG - (BIG - counting.lead) % counting.period
    recipe = build(world, (n - counting.lead) // counting.period, {})
    lazy = dataclasses.replace(counting.pocket, step=recipe)   # the step object is already the whole jump
    idle = fast_forward(lazy, 1)                               # so the engine has nothing to combine
    assert idle.combines == 0
    try:
        return counting.decode(lazy.apply(idle.obj, counting.encode(start_state))), world.filled
    except OverBudget:
        return None, None


rows = [("rule", "start", "engine: combines", "entries", "power first, 0 combines: entries", "same answer",
         "halved, 0 combines: entries", "same answer")]
patch = (-17, random.getrandbits(40) | 1 | (1 << 39))
for rule, start_state, name in ((90, (0, 1), "one cell"), (126, (0, 1), "one cell"), (110, (0, 1), "one cell"),
                                (105, (0, 1), "one cell"), (129, (0, 1), "one cell"), (18, patch, "40-cell patch"),
                                (126, patch, "40-cell patch"), (146, patch, "40-cell patch")):
    _, counting, world = reuse_line(rule)
    n = BIG - (BIG - counting.lead) % counting.period
    answer, result = jump(counting, start_state, n)
    a1, e1 = without_engine(rule, start_state, power_first)
    a2, e2 = without_engine(rule, start_state, halved)
    rows.append((str(rule), name, str(result.combines), f"{world.filled:,}",
                 "over 300,000" if e1 is None else f"{e1:,}", "-" if e1 is None else str(a1 == answer),
                 "over 300,000" if e2 is None else f"{e2:,}", "-" if e2 is None else str(a2 == answer)))
    print("   ...", rows[-1], flush=True)
widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
for r in rows:
    print("   " + "  ".join(cell.ljust(w) for cell, w in zip(r, widths)))
print("   A combine in these rows is Reuse.then: one dictionary lookup that records a pair of recipes.\n")

# ---------------------------------------------------------------------------
print("4. Where the time goes, per scoreboard row, for one jump (microseconds; best of 5)")


def timed(make, start_state, n, real_step=None):
    best = None
    for _ in range(5):
        emulation_scale.cache_clear()
        coarse_search.cache_clear()
        t0 = time.perf_counter_ns()
        translation = make()
        build = time.perf_counter_ns() - t0
        spent = {"combine": 0, "apply": 0, "calls": 0}
        pocket = translation.pocket

        def combine(a, b, pocket=pocket, spent=spent):
            t1 = time.perf_counter_ns()
            out = pocket.combine(a, b)
            spent["combine"] += time.perf_counter_ns() - t1
            spent["calls"] += 1
            return out

        def apply(obj, state, pocket=pocket, spent=spent):
            t1 = time.perf_counter_ns()
            out = pocket.apply(obj, state)
            spent["apply"] += time.perf_counter_ns() - t1
            return out

        wrapped = dataclasses.replace(translation, pocket=Pocket(pocket.step, combine, apply, pocket.size))
        n_ok = n - (n - translation.lead) % translation.period
        t0 = time.perf_counter_ns()
        jump(wrapped, start_state, n_ok, real_step)
        total = time.perf_counter_ns() - t0
        row = (build, spent["combine"], spent["apply"], total - spent["combine"] - spent["apply"], spent["calls"])
        if best is None or sum(row[:4]) < sum(best[:4]):
            best = row
    return best


fib = [[0, 1], [1, 1]]
blot = random.getrandbits(99)
cases = [
    ("self-combining: Fibonacci mod 1e9+7", lambda: linear(fib, 1_000_000_007), (0, 1), BIG),
    ("self-combining: rule 90, ring of 101", lambda: additive_ca((-1, 1), 101), random.getrandbits(101), BIG),
    ("self-combining: rule 128, ring of 101", lambda: direct_rule(128, 101), random.getrandbits(101), BIG),
    ("repetition: rule 30, ring of 18", lambda: cycling(rule30, 1), 1, BIG),
    ("nesting: rule 18, ring of 96", lambda: sparse_nested(18, 96), 1 << 48, BIG),
    ("invariant: rule 184, ring of 100", lambda: conserved_count(184, 100), random.getrandbits(100), BIG),
    ("blurring: rule 146, ring of 99", lambda: coarse_grained(146, 99), blot, BIG),
    ("averaging: walkers, ring of 51", lambda: averaged_walk(51, 20_000), [25] * 20_000, BIG),
    ("reuse: rule 90 from one cell", lambda: reuse_line(90)[1], (0, 1), BIG),
    ("reuse: rule 126 from one cell", lambda: reuse_line(126)[1], (0, 1), BIG),
    ("reuse: rule 110 from one cell", lambda: reuse_line(110)[1], (0, 1), BIG),
]
table = [("row", "translator", "combine (engine)", "apply", "encode/decode/other", "combines", "combine share")]
for name, make, start_state, n in cases:
    build, combine, apply, other, calls = timed(make, start_state, n)
    whole = build + combine + apply + other
    table.append((name, f"{build / 1000:,.0f}", f"{combine / 1000:,.0f}", f"{apply / 1000:,.0f}",
                  f"{other / 1000:,.0f}", str(calls), f"{100 * combine / whole:.0f}%"))
widths = [max(len(r[i]) for r in table) for i in range(len(table[0]))]
for r in table:
    print("   " + "  ".join(cell.ljust(w) for cell, w in zip(r, widths)))
print("   'translator' is the time to build the translation (proof search, or running the real system).")

# what the far predictions of three rows actually say
print("\n5. What the jump to 1e18 predicts in three rows")
t128 = direct_rule(128, 101)
outs = {jump(t128, random.getrandbits(101), BIG)[0] for _ in range(200)}
print(f"   rule 128, ring of 101, 200 random starts: distinct predictions at 1e18 = {len(outs)} (value {outs})")
t146 = coarse_grained(146, 99)
outs = {jump(t146, random.getrandbits(99), BIG - BIG % 3)[0] for _ in range(200)}
print(f"   rule 146 blurred, ring of 99, 200 random starts: distinct predictions at 1e18 = {len(outs)} (value {outs})")
tw = averaged_walk(51, 20_000)
pred = jump(tw, [25] * 20_000, BIG)[0]
print(f"   walkers, ring of 51: prediction at 1e18 ranges from {min(pred):.6f} to {max(pred):.6f} (1/51 = {1 / 51:.6f})")
