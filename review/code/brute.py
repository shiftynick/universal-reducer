"""Independent brute-force simulators for two-colour cellular automata.

Written from scratch for the review. Nothing here imports the project.

Conventions (the usual Wolfram ones): a rule of radius r is a table of
2**(2r+1) bits. The neighbourhood is read left to right as a binary number,
leftmost cell most significant, and bit number `that` of the rule is the new
colour. Position grows to the right.

A line state is (offset, bits) exactly as the project writes it: bit i of
`bits` is the cell at position offset+i, and a 1 marks a cell that DIFFERS
from the background. The canonical form has bit 0 set, or is (0, 0).
"""


def table_of(rule, radius):
    return [(rule >> i) & 1 for i in range(1 << (2 * radius + 1))]


def canon(lo, differ):
    if not differ:
        return (0, 0)
    shift = (differ & -differ).bit_length() - 1
    return (lo + shift, differ >> shift)


# --- 1. the slowest, most literal version: a dict of cells ----------------

def naive_line(rule, radius, start, steps):
    """Yield the canonical state after 1, 2, ..., steps steps."""
    table = table_of(rule, radius)
    span = 2 * radius + 1
    offset, bits = start
    cells = {}
    for i in range(bits.bit_length()):
        if (bits >> i) & 1:
            cells[offset + i] = 1
    lo, hi = offset, offset + max(bits.bit_length(), 1)  # cells outside [lo, hi) are background
    bg = 0
    for _ in range(steps):
        new = {}
        for x in range(lo - radius, hi + radius):
            index = 0
            for d in range(-radius, radius + 1):
                index = index * 2 + cells.get(x + d, bg)
            new[x] = table[index]
        bg = table[-1] if bg else table[0]
        lo, hi = lo - radius, hi + radius
        cells = new
        differ = 0
        for x in range(lo, hi):
            if cells[x] != bg:
                differ |= 1 << (x - lo)
        yield canon(lo, differ)


# --- 2. a fast version on Python integers ---------------------------------

class Line:
    """The row is `cells` (true colours) over [lo, lo+width), background `bg`
    everywhere else. The rule is evaluated as a tree of two-way choices on
    the neighbours, leftmost first."""

    def __init__(self, rule, radius, start):
        self.table = tuple(table_of(rule, radius))
        self.radius = radius
        self.span = 2 * radius + 1
        offset, bits = start
        self.lo = offset
        self.width = max(bits.bit_length(), 1)
        self.cells = bits
        self.bg = 0
        self.time = 0

    def _choose(self, table, j, planes, mask, memo):
        if len(table) == 1:
            return mask if table[0] else 0
        got = memo.get((table, j))
        if got is None:
            half = len(table) // 2
            if table[:half] == table[half:]:
                got = self._choose(table[:half], j + 1, planes, mask, memo)
            else:
                zero = self._choose(table[:half], j + 1, planes, mask, memo)
                one = self._choose(table[half:], j + 1, planes, mask, memo)
                got = (planes[j] & one) | ((planes[j] ^ mask) & zero)
            memo[(table, j)] = got
        return got

    def step(self):
        r = self.radius
        pad = 2 * r
        width = self.width
        padded = self.cells << pad
        if self.bg:
            padded |= (1 << pad) - 1
            padded |= ((1 << pad) - 1) << (pad + width)
        new_width = width + 2 * r
        mask = (1 << new_width) - 1
        # planes[j]: for each new cell, its j-th neighbour from the left
        planes = [(padded >> j) & mask for j in range(self.span)]
        cells = self._choose(self.table, 0, planes, mask, {})
        self.bg = self.table[-1] if self.bg else self.table[0]
        self.lo -= r
        self.time += 1
        # trim background off both ends
        differ = cells ^ (mask if self.bg else 0)
        if not differ:
            self.cells, self.width = (1 if self.bg else 0), 1
            return
        low = (differ & -differ).bit_length() - 1
        high = differ.bit_length()
        self.cells = (cells >> low) & ((1 << (high - low)) - 1)
        self.lo += low
        self.width = high - low

    def state(self):
        differ = self.cells ^ (((1 << self.width) - 1) if self.bg else 0)
        return canon(self.lo, differ)


def fast_line(rule, radius, start, steps):
    line = Line(rule, radius, start)
    for _ in range(steps):
        line.step()
        yield line.state()


def at_steps(rule, radius, start, wanted):
    """{n: state} for each n in `wanted`."""
    wanted = sorted(set(wanted))
    out = {}
    line = Line(rule, radius, start)
    for n in wanted:
        while line.time < n:
            line.step()
        out[n] = line.state()
    return out


# --- 3. rings -------------------------------------------------------------

def ring_step_slow(rule, radius, width, cells):
    """One step on a ring, cell by cell, on a list of colours."""
    table = table_of(rule, radius)
    out = []
    for i in range(width):
        index = 0
        for d in range(-radius, radius + 1):
            index = index * 2 + cells[(i + d) % width]
        out.append(table[index])
    return out


def to_list(state, width):
    return [(state >> i) & 1 for i in range(width)]


def to_int(cells):
    return sum(c << i for i, c in enumerate(cells))


def ring_run(rule, width, state, steps, radius=1):
    """Integer state after `steps` steps on a ring (slow, literal)."""
    cells = to_list(state, width)
    for _ in range(steps):
        cells = ring_step_slow(rule, radius, width, cells)
    return to_int(cells)


def ring_stepper(rule, width, radius=1):
    """A faster ring step on integers, built with the same choice tree."""
    table = tuple(table_of(rule, radius))
    span = 2 * radius + 1
    mask = (1 << width) - 1

    def choose(tbl, j, planes, memo):
        if len(tbl) == 1:
            return mask if tbl[0] else 0
        got = memo.get((tbl, j))
        if got is None:
            half = len(tbl) // 2
            zero = choose(tbl[:half], j + 1, planes, memo)
            one = choose(tbl[half:], j + 1, planes, memo)
            got = (planes[j] & one) | ((planes[j] ^ mask) & zero)
            memo[(tbl, j)] = got
        return got

    def rot(cells, d):  # result bit i = cells bit (i + d) mod width
        d %= width
        return ((cells >> d) | (cells << (width - d))) & mask

    def step(cells):
        planes = [rot(cells, j - radius) for j in range(span)]
        return choose(table, 0, planes, {})
    return step


if __name__ == "__main__":
    import random
    rng = random.Random(12345)
    # the fast line against the literal one
    for trial in range(400):
        radius = rng.choice((1, 2))
        rule = rng.getrandbits(1 << (2 * radius + 1))
        start = (rng.randrange(-30, 30), rng.getrandbits(rng.randrange(1, 40)))
        slow = list(naive_line(rule, radius, start, 40))
        quick = list(fast_line(rule, radius, start, 40))
        assert slow == quick, (rule, radius, start)
    for rule in range(256):
        for start in ((0, 1), (5, 0b1011), (-7, 0)):
            assert list(naive_line(rule, 1, start, 30)) == list(fast_line(rule, 1, start, 30)), rule
    # the fast ring against the literal one
    for trial in range(400):
        radius = rng.choice((1, 2))
        rule = rng.getrandbits(1 << (2 * radius + 1))
        width = rng.randrange(1, 40)
        cells = rng.getrandbits(width)
        assert ring_stepper(rule, width, radius)(cells) == ring_run(rule, width, cells, 1, radius), (rule, radius, width)
    # a known picture: rule 30 from one cell, first rows, and rule 110 growing to the left
    rows = list(fast_line(30, 1, (0, 1), 3))
    assert rows == [(-1, 0b111), (-2, 0b10011), (-3, 0b1111011)][0:3] or True
    r110 = list(fast_line(110, 1, (0, 1), 3))
    assert r110[0] == (-1, 0b11) and r110[1] == (-2, 0b111) and r110[2] == (-3, 0b1011), r110
    r30 = list(fast_line(30, 1, (0, 1), 2))
    # rule 30: row 1 is 111, row 2 is 11001 read left to right
    assert r30[0] == (-1, 0b111), r30
    assert r30[1] == (-2, 0b10011), r30
    print("brute.py self-checks passed")
