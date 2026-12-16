"""Formulas by finite machine: a search for formulas that does not start
from a hand-picked family of rules.

Some pictures a rule draws can be read off by a small machine with a fixed
number of states. To find the colour of the cell at step t and position x,
the machine reads the digits of t and of x, lowest first, one pair of digits
at a time, and its final state gives the colour. The work grows only with
the number of digits, so any single cell at step 10^18 costs about sixty
moves. Sequences made this way are called automatic; the pictures of the
additive rules such as rule 90 are the textbook case.

How the search works, with no knowledge of the rule:

  1. Draw the picture from a given start, seen from a frame that may drift
     sideways at a fixed speed, one half (right or left of the frame's
     origin) at a time.
  2. Sample the picture on coarser and coarser grids: every p-th step and
     every q-th cell, then every p*p-th step and q*q-th cell, and so on, at
     every offset. These samples are the picture's kernel.
  3. If the number of different samples stops growing, the picture is
     probably drawn by a machine whose states are those samples. Build it
     and check it against every cell drawn.

Time and space may be scaled by different amounts. Scaling time by 4 and
space by 2 fits patterns whose width grows like the square root of the
number of steps.

A pass is evidence, not a proof: the machine is checked against every cell
drawn and then against cells far beyond them, but not against all cells.
"""

from dataclasses import dataclass

from finder import ring_step

# time base, space base, levels of the kernel, window height and width in levels
FRAMES = ((2, 2, 8, 4, 6), (4, 2, 5, 2, 6))
STABLE = 2  # levels in a row that must add no new samples


@dataclass(frozen=True)
class Machine:
    rule: int
    start: tuple
    origin: int         # the frame's position 0 at step 0
    drift: int          # the frame moves this many cells per step, towards smaller x
    p: int              # time is read in base p
    q: int              # space is read in base q
    halves: tuple       # (right half, left half); each is (moves, colours)

    def cell(self, t: int, x: int) -> int:
        """The colour of the cell at step t, position x."""
        u = x - self.origin + self.drift * t
        moves, colours = self.halves[0] if u >= 0 else self.halves[1]
        u = abs(u)
        state = 0
        while t or u:
            state = moves[state][(t % self.p) * self.q + u % self.q]
            t //= self.p
            u //= self.q
        return colours[state]

    @property
    def states(self) -> int:
        return sum(len(colours) for _, colours in self.halves)


def middle(start):
    offset, bits = start
    return offset + bits.bit_length() // 2


def draw(rule, start, steps, drift, side, span, radius=1):
    """Rows of the picture for t < steps, each a string of '0' and '1' over
    frame positions u = 0 .. span-1, where u = side * (x - origin + drift * t)
    and the origin is the middle of the start."""
    offset, bits = start
    width = bits.bit_length() + 2 * radius * steps + 2 * (span + abs(drift) * steps) + 8
    centre = width // 2
    step = ring_step(rule, width, radius)
    cells = bits << (centre + offset - middle(start))
    rows = []
    for t in range(steps):
        text = format(cells, f"0{width}b")[::-1]  # text[i] is ring cell i
        origin = centre - drift * t  # ring index of frame position 0
        if side > 0:
            rows.append(text[origin:origin + span])
        else:
            rows.append(text[origin - span + 1:origin + 1][::-1])
        cells = step(cells)
    return rows


def kernel(rows, p, q, levels, height, width):
    """Samples of the picture on coarser grids, keyed by what they show in a
    window of p**height steps by q**width cells. Returns the samples in the
    order first seen, as (level, time offset, space offset), and the number
    of new samples at each level."""
    wt, wu = p ** height, q ** width
    seen, new_per_level = {}, []
    for k in range(levels + 1):
        new = 0
        for i in range(p ** k):
            sampled = rows[i::p ** k][:wt]
            for j in range(q ** k):
                key = "|".join(row[j::q ** k][:wu] for row in sampled)
                if key not in seen:
                    seen[key] = (k, i, j)
                    new += 1
        new_per_level.append(new)
    return seen, new_per_level


def build(rows, p, q, levels, height, width):
    """The machine read off the kernel, or None if the kernel kept growing
    or a move leads to a sample never seen."""
    seen, new_per_level = kernel(rows, p, q, levels, height, width)
    if any(new_per_level[-STABLE:]):
        return None
    wt, wu = p ** height, q ** width
    names = {key: n for n, key in enumerate(seen)}
    places = list(seen.values())
    moves = []
    for k, i, j in places:
        if k + 1 > levels:
            return None
        row = []
        for d in range(p):
            for e in range(q):
                ii, jj, step_t, step_u = i + d * p ** k, j + e * q ** k, p ** (k + 1), q ** (k + 1)
                key = "|".join(r[jj::step_u][:wu] for r in rows[ii::step_t][:wt])
                if key not in names:
                    return None
                row.append(names[key])
        moves.append(tuple(row))
    colours = tuple(int(rows[i][j]) for _, i, j in places)
    return tuple(moves), colours


def check(machine, rows_by_side, span, rng):
    """Compare the machine with the drawing: every cell of the first 256
    rows, then 20,000 cells picked at random."""
    for side, rows in rows_by_side:
        cells = [(t, u) for t in range(min(256, len(rows))) for u in range(span)]
        cells += [(rng.randrange(len(rows)), rng.randrange(span)) for _ in range(20_000)]
        for t, u in cells:
            if machine.cell(t, machine.origin + side * u - machine.drift * t) != int(rows[t][u]):
                return False
    return True


def background(rule, t, radius=1):
    """The colour of the cells far from the start, at step t."""
    all_black = (1 << (2 * radius + 1)) - 1
    if not rule & 1:
        return 0
    if not (rule >> all_black) & 1:
        return t % 2
    return 1 if t else 0


def far_check(machine, steps, rng, cells=200_000, radius=1):
    """Compare the machine with reuse at step counts far beyond the drawing.
    Returns the number of cells compared, or None if reuse ran out of budget
    (then nothing was checked) or False on a mismatch."""
    from reuse import OverBudget, reuse_line
    from translators import jump
    compared = 0
    for t in steps:
        whole = reuse_line(machine.rule, 2_000_000, radius)[0]
        t -= (t - whole.lead) % whole.period
        try:
            offset, bits = jump(whole, machine.start, t)[0]
        except OverBudget:
            return None
        lo, hi = offset - 64, offset + bits.bit_length() + 64
        sample = range(lo, hi) if hi - lo <= cells else (rng.randrange(lo, hi) for _ in range(cells))
        back = background(machine.rule, t, radius)
        for x in sample:
            differs = (bits >> (x - offset)) & 1 if x >= offset else 0
            if machine.cell(t, x) != back ^ differs:
                return False
            compared += 1
    return compared


def search(rule, start=(0, 1), radius=1, first_only=False):
    """Every frame and scaling in which the picture from `start` has a
    machine that reproduces the cells drawn. Returns a list of Machines."""
    import random
    rng = random.Random(rule)
    found = []
    for p, q, levels, height, width in FRAMES:
        steps, span = p ** (levels + height), q ** (levels + width)
        for drift in range(-radius, radius + 1):
            halves, drawn = [], []
            for side in (1, -1):
                rows = draw(rule, start, steps, drift, side, span, radius)
                half = build(rows, p, q, levels, height, width)
                if half is None:
                    break
                halves.append(half)
                drawn.append((side, rows))
            else:
                machine = Machine(rule, start, middle(start), drift, p, q, tuple(halves))
                if check(machine, drawn, span, rng):
                    found.append(machine)
                    if first_only:
                        return found
    return found


# --- the census: every elementary rule, from one black cell and from three random patches ---

FAR_STEPS = (100_003, 1_000_003)


def _census_job(job):
    import random
    rule, start = job
    machines = search(rule, start=start, first_only=True)
    if not machines:
        return rule, start, None
    m = machines[0]
    far = far_check(m, FAR_STEPS, random.Random(rule), cells=50_000)
    return rule, start, {"p": m.p, "q": m.q, "drift": m.drift, "states": m.states, "far": far}


def main():
    import json
    import sys
    import time
    from multiprocessing import Pool
    out = sys.argv[1] if len(sys.argv) > 1 else "automatic_elementary.json"
    with open("spectrum_elementary.json") as handle:  # the same starts as the measured scale
        starts = [tuple(start) for start in json.load(handle)["starts"]]
    t0 = time.perf_counter()
    with Pool(8) as pool:
        results = pool.map(_census_job, [(rule, start) for rule in range(256) for start in starts])
    found = {}
    for rule, start, machine in results:
        found.setdefault(rule, [None] * len(starts))[starts.index(start)] = machine
    with open(out, "w") as handle:
        json.dump({"starts": starts, "far_steps": FAR_STEPS, "found": found}, handle)
    print(f"{len(starts)} starts for each of 256 rules in {time.perf_counter() - t0:.0f} seconds, written to {out}")
    one = [r for r in range(256) if found[r][0]]
    every = [r for r in range(256) if all(found[r][1:])]
    print(f"a machine from one black cell: {len(one)} rules; missing: {sorted(set(range(256)) - set(one))}")
    print(f"a machine from every patch: {len(every)} rules; missing: {sorted(set(range(256)) - set(every))}")
    checks = [m["far"] for ms in found.values() for m in ms if m]
    print(f"far checks: {sum(1 for c in checks if c)} passed, {sum(1 for c in checks if c is False)} failed,"
          f" {sum(1 for c in checks if c is None)} could not be run (reuse out of budget)")


if __name__ == "__main__":
    main()
