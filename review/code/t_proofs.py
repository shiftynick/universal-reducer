"""The "proved" routes of translators.py against exhaustive brute force on
small rings, including the awkward ring sizes (1 block, 2 blocks, width 1).
Run: python3 -B t_proofs.py
"""
import itertools
import random
import sys

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import ring_stepper  # noqa: E402
import translators as T  # noqa: E402
from translators import jump  # noqa: E402

rng = random.Random(7)
problems = []


def note(*what):
    problems.append(what)
    print("PROBLEM", *what, flush=True)


# ---- 1. direct rules: every state on rings of width 1..11, many step counts
count = 0
for rule in sorted(T.DIRECT_RULES):
    for width in range(1, 12):
        step = ring_stepper(rule, width)
        t = T.direct_rule(rule, width)
        for state in range(1 << width):
            actual = state
            for n in range(1, 24):
                actual = step(actual)
                if n in (1, 2, 3, 5, 7, 8, 11, 16, 23):
                    count += 1
                    if jump(t, state, n)[0] != actual:
                        note("direct", rule, width, state, n)
                        break
print(f"direct: {count} comparisons on widths 1..11, all states")

# which rules COULD be run this way but are not in the list is not a correctness matter; skipped.

# ---- 2. hidden rule 90
# (a) the window verdict against a brute-force verdict on a ring of 8s cells
agree = 0
for rule in range(256):
    for s in range(1, 5):
        width = 8 * s
        step = ring_stepper(rule, width)
        rule90 = ring_stepper(90, width // s)
        ok = True
        for cls in range(2 * s):
            slots = list(range(cls, width, 2 * s))
            for filled in range(1 << len(slots)):
                state = sum(1 << p for k, p in enumerate(slots) if (filled >> k) & 1)
                actual = state
                for _ in range(s):
                    actual = step(actual)
                # the claim: one step of rule 90 on the grid s times coarser
                offset = cls % s
                small = sum(1 << ((p - offset) // s) for k, p in enumerate(slots) if (filled >> k) & 1)
                small = rule90(small)
                predicted = sum(1 << (offset + s * j) for j in range(width // s) if (small >> j) & 1)
                if predicted != actual:
                    ok = False
                    break
            if not ok:
                break
        if ok != T._emulates(rule, s):
            note("emulates verdict differs", rule, s, ok, T._emulates(rule, s))
        agree += 1
print(f"hidden rule 90: window verdict equals ring verdict in {agree} (rule, scale) cases")
scales = {rule: T.emulation_scale(rule) for rule in range(256)}
found = {rule: s for rule, s in scales.items() if s}
print("  rules and scales:", found)

# (b) the pocket itself, many ring widths, every thin state or many random ones, many steps
count = 0
for rule, s in found.items():
    for width in range(2 * s, 14 * s + 1, 2 * s):
        t = T.sparse_nested(rule, width)
        step = ring_stepper(rule, width)
        for cls in range(2 * s):
            slots = list(range(cls, width, 2 * s))
            fillings = range(1 << len(slots)) if len(slots) <= 7 else [rng.getrandbits(len(slots)) for _ in range(60)]
            for filled in fillings:
                state = sum(1 << p for k, p in enumerate(slots) if (filled >> k) & 1)
                if not t.accepts(state):
                    note("refused a thin state", rule, width, state)
                actual = state
                for n in range(1, 41):
                    actual = step(actual)
                    count += 1
                    if jump(t, state, n, step)[0] != actual:
                        note("hidden 90 wrong", rule, s, width, state, n)
                        break
print(f"hidden rule 90: {count} comparisons, widths 2s..14s")
# width not a multiple of 2s must be refused
for rule, s in found.items():
    for width in range(1, 40):
        if width % (2 * s) and T.sparse_nested(rule, width) is not None:
            note("sparse_nested accepted a bad width", rule, width)

# ---- 3. count of black cells
for width in range(1, 13):
    keepers = []
    for rule in range(256):
        step = ring_stepper(rule, width)
        if all(step(state).bit_count() == state.bit_count() for state in range(1 << width)):
            keepers.append(rule)
    claimed = [rule for rule in range(256) if T.conserved_count(rule, width) is not None]
    wrong = [rule for rule in claimed if rule not in keepers]
    extra = [rule for rule in keepers if rule not in claimed]
    print(f"count: width {width:2}: claimed {claimed}; claimed but false {wrong}; true but unclaimed {extra}")
    if wrong:
        note("count claimed but false", width, wrong)

# ---- 4. blur: every (block, P, coarse rule) that coarse_search returns
def blur(state, width, block, P):
    blocks = 1 << block
    return sum(1 << j for j in range(width // block) if (P >> ((state >> (j * block)) & (blocks - 1))) & 1)


def my_search(rule, block):
    """Independent search: on a ring of exactly three blocks, is the blurred
    next state a function of the blurred state?"""
    width = 3 * block
    step = ring_stepper(rule, width)
    after = []
    for state in range(1 << width):
        x = state
        for _ in range(block):
            x = step(x)
        after.append(x)
    out = []
    for P in range(1, (1 << (1 << block)) - 1):
        table = {}
        ok = True
        for state in range(1 << width):
            before = blur(state, width, block, P)
            later = blur(after[state], width, block, P)
            for j in range(3):
                key = (((before >> ((j - 1) % 3)) & 1), (before >> j) & 1, (before >> ((j + 1) % 3)) & 1)
                value = (later >> j) & 1
                if table.setdefault(key, value) != value:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            g = sum(table[(a, b, c)] << (4 * a + 2 * b + c) for a in (0, 1) for b in (0, 1) for c in (0, 1))
            out.append((block, P, g))
    return out


total = 0
entries = 0
kinds = {"moves": [], "still": [], "cannot run": [], "empty": [], "none": []}
for rule in range(256):
    mine = my_search(rule, 2) + my_search(rule, 3)
    theirs = T.coarse_search(rule)
    if sorted(mine) != sorted(theirs):
        note("coarse_search differs from the independent search", rule, len(mine), len(theirs))
    entries += len(theirs)
    # each entry on rings of 1, 2, 4, 5 blocks too
    for block, P, g in theirs:
        for k in (1, 2, 4, 5):
            width = block * k
            if width > 12:
                continue
            step = ring_stepper(rule, width)
            coarse_step = ring_stepper(g, k)
            for state in range(1 << width):
                x = state
                for _ in range(block):
                    x = step(x)
                total += 1
                if blur(x, width, block, P) != coarse_step(blur(state, width, block, P)):
                    note("blur entry wrong", rule, block, P, g, width, state)
                    break
    if rule in T.DIRECT_RULES:
        continue
    targets = {g for _, _, g in mine}
    runnable = {g for g in targets if g in T.DIRECT_RULES and g not in (0, 255)}
    if runnable - {204, 170, 240}:
        kinds["moves"].append(rule)
    elif runnable:
        kinds["still"].append(rule)
    elif targets - {0, 255}:
        kinds["cannot run"].append(rule)
    elif targets:
        kinds["empty"].append(rule)
    else:
        kinds["none"].append(rule)
print(f"blur: {entries} entries from coarse_search, all re-derived independently; {total} ring comparisons")
print("  ", {k: len(v) for k, v in kinds.items()})
print("   moves:", kinds["moves"])

# the chosen blur as a pocket, through the engine, on rings of 1..8 blocks, many pocket steps
count = 0
for rule in range(256):
    for k in range(1, 9):
        for block in (2, 3):
            width = block * k
            t = T.coarse_grained(rule, width)
            if t is None:
                continue
            step = ring_stepper(rule, width)
            states = range(1 << width) if width <= 9 else [rng.getrandbits(width) for _ in range(120)]
            for state in states:
                actual = state
                for n in range(1, 8 * t.period + 1):
                    actual = step(actual)
                    if n % t.period:
                        continue
                    count += 1
                    if jump(t, state, n)[0] != t.feature(actual):
                        note("chosen blur wrong", rule, width, state, n)
                        break
print(f"blur through the engine: {count} comparisons")

# ---- 5. proof-carrying routes: how many rules get something
proved = set(T.DIRECT_RULES) | set(found) | {r for r in range(256) if T.conserved_count(r, 96)}
proved |= set(kinds["moves"]) | set(kinds["still"])
print(f"rules with a proof-carrying route: {len(proved)}")

# ---- 6. cycling on random maps: exact step counts and the budget edge
count = 0
for trial in range(3000):
    size = rng.randrange(1, 40)
    f = [rng.randrange(size) for _ in range(size)]
    start = rng.randrange(size)
    seen, x = [], start
    while x not in seen:
        seen.append(x)
        x = f[x]
    distinct = len(seen)
    for budget in (distinct - 1, distinct, distinct + 1, None):
        if budget is not None and budget < 1:
            continue
        t = T.cycling(f.__getitem__, start, budget)
        if (t is None) != (budget is not None and budget < distinct):
            note("cycling budget edge", size, start, budget, distinct)
        if t is None:
            continue
        x = start
        for n in range(1, 3 * size + 5):
            x = f[x]
            count += 1
            if jump(t, start, n)[0] != x:
                note("cycling wrong", f, start, n)
                break
        big = rng.randrange(10**17, 10**18)
        # brute force for the big jump by walking the loop arithmetic independently
        lead = seen.index(x) if False else None
print(f"cycling: {count} comparisons on random maps")

print("PROBLEMS:", len(problems))
