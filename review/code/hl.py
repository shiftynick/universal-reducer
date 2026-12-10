"""An independent one-dimensional Hashlife, written for the review.

It differs from the project's reuse.py in how time is handled: there are no
recipes. A piece can only be advanced by a power of two steps, and a jump of
n steps is done as one jump per binary digit of n, each on a freshly padded
row. A rule whose white background blinks is handled by first composing the
rule with itself into a rule of twice the radius; a background that turns
black by running one brute-force step and then the colour-swapped rule.

Used to check the project's jumps to step 10**18, which brute force cannot
reach: the number of black cells and a position-exact hash of the row.
"""
from brute import Line, table_of

PRIME = (1 << 61) - 1
BASE = 0x1F3A5C7E9B2D4F61 % PRIME  # the same hash the project uses, so the two can be compared


class TooBig(Exception):
    pass


def compose(table, radius):
    """The table of the rule applied twice, as a rule of twice the radius."""
    span = 2 * radius + 1
    wide = 4 * radius + 1
    out = []
    for index in range(1 << wide):
        cells = [(index >> (wide - 1 - j)) & 1 for j in range(wide)]  # left to right
        mid = []
        for i in range(span):
            k = 0
            for j in range(span):
                k = k * 2 + cells[i + j]
            mid.append(table[k])
        k = 0
        for c in mid:
            k = k * 2 + c
        out.append(table[k])
    return out


class Hashlife:
    def __init__(self, table, radius, limit=3_000_000):
        assert table[0] == 0
        self.table = table
        self.R = radius
        self.span = 2 * radius + 1
        self.base = (4 * radius).bit_length() - 1
        assert 1 << self.base == 4 * radius
        self.kids = [None, None]
        self.lvl = [0, 0]
        self.pop = [0, 1]
        self.hash = [0, 1]
        self.index = {}
        self.memo = {}
        self.white = [0]
        self.limit = limit
        self.pw = [BASE]

    def join(self, a, b):
        node = self.index.get((a, b))
        if node is None:
            node = len(self.kids)
            k = self.lvl[a]
            while len(self.pw) <= k:
                self.pw.append(self.pw[-1] * self.pw[-1] % PRIME)
            self.kids.append((a, b))
            self.lvl.append(k + 1)
            self.pop.append(self.pop[a] + self.pop[b])
            self.hash.append((self.hash[a] + self.pw[k] * self.hash[b]) % PRIME)
            self.index[(a, b)] = node
        return node

    def blank(self, level):
        while len(self.white) <= level:
            self.white.append(self.join(self.white[-1], self.white[-1]))
        return self.white[level]

    def cells(self, node):
        if self.lvl[node] == 0:
            return [node]
        a, b = self.kids[node]
        return self.cells(a) + self.cells(b)

    def build(self, cells):
        if len(cells) == 1:
            return cells[0]
        half = len(cells) // 2
        return self.join(self.build(cells[:half]), self.build(cells[half:]))

    def forward(self, node, j):
        """The middle half of `node`, 2**j steps later."""
        key = (node, j)
        out = self.memo.get(key)
        if out is not None:
            return out
        k = self.lvl[node]
        quarter = 1 << (k - 2)
        assert quarter >= self.R << j
        if self.pop[node] == 0:
            out = self.blank(k - 1)
        elif k == self.base:
            cells = self.cells(node)
            new = []
            for i in range(self.R, len(cells) - self.R):
                index = 0
                for c in cells[i - self.R:i + self.R + 1]:
                    index = index * 2 + c
                new.append(self.table[index])
            out = self.build(new)
        else:
            (a, b), (c, d) = self.kids[self.kids[node][0]], self.kids[self.kids[node][1]]
            west, mid, east = self.kids[node][0], self.join(b, c), self.kids[node][1]
            if quarter > self.R << j:
                p, q, r = self.forward(west, j), self.forward(mid, j), self.forward(east, j)
                out = self.join(self.join(self.kids[p][1], self.kids[q][0]),
                                self.join(self.kids[q][1], self.kids[r][0]))
            else:
                p, q, r = self.forward(west, j - 1), self.forward(mid, j - 1), self.forward(east, j - 1)
                out = self.join(self.forward(self.join(p, q), j - 1), self.forward(self.join(q, r), j - 1))
        self.memo[key] = out
        if len(self.memo) > self.limit:
            raise TooBig
        return out

    def jump(self, start, n):
        """(node, origin) after n steps from (offset, bits)."""
        offset, bits = start
        length = max(bits.bit_length(), 1)
        level = 2
        while (1 << level) < length:
            level += 1
        node = self.build([(bits >> i) & 1 for i in range(1 << level)])
        origin = offset
        j = n.bit_length() - 1
        while j >= 0:  # biggest jump first
            if (n >> j) & 1:
                size = 1 << self.lvl[node]
                want = 2 * size + 4 * (self.R << j)
                while (1 << self.lvl[node]) < want:
                    k = self.lvl[node]
                    a, b = self.kids[node]
                    z = self.blank(k - 1)
                    node = self.join(self.join(z, a), self.join(b, z))
                    origin -= 1 << (k - 1)
                origin += 1 << (self.lvl[node] - 2)
                node = self.forward(node, j)
                while self.lvl[node] > 3:  # drop blank outer quarters so the row stays small
                    (a, b), (c, d) = self.kids[self.kids[node][0]], self.kids[self.kids[node][1]]
                    if self.pop[a] or self.pop[d]:
                        break
                    origin += 1 << (self.lvl[node] - 2)
                    node = self.join(b, c)
            j -= 1
        return node, origin

    def summary(self, state):
        node, origin = state
        return self.pop[node], pow(BASE, origin % (PRIME - 1), PRIME) * self.hash[node] % PRIME

    def bits(self, node):
        if self.pop[node] == 0:
            return 0
        if self.lvl[node] == 0:
            return 1
        a, b = self.kids[node]
        return self.bits(a) | (self.bits(b) << (1 << (self.lvl[node] - 1)))

    def row(self, state):
        node, origin = state
        bits = self.bits(node)
        if not bits:
            return (0, 0)
        shift = (bits & -bits).bit_length() - 1
        return (origin + shift, bits >> shift)


def far(rule, radius, start, n, limit=3_000_000, want_row=False):
    """(number of cells that differ from the background, hash of their
    positions) at step n, or the row itself. None where the project also
    gives no answer (odd steps of a blinking rule, step 0 of a rule whose
    background turns black)."""
    table = table_of(rule, radius)
    if not table[0]:
        life = Hashlife(table, radius, limit)
        state = life.jump(start, n)
    elif not table[-1]:
        if n % 2:
            return None
        life = Hashlife(compose(table, radius), 2 * radius, limit)
        state = life.jump(start, n // 2)
    else:
        if n < 1:
            return None
        line = Line(rule, radius, start)
        line.step()
        twin = [1 - table[len(table) - 1 - i] for i in range(len(table))]
        life = Hashlife(twin, radius, limit)
        state = life.jump(line.state(), n - 1)
    return life.row(state) if want_row else life.summary(state)


if __name__ == "__main__":
    import random
    from brute import at_steps
    rng = random.Random(31)
    checked = 0
    for trial in range(900):
        radius = 1 if trial % 3 else 2
        rule = rng.getrandbits(1 << (2 * radius + 1))
        start = (rng.randrange(-40, 40), rng.getrandbits(rng.randrange(1, 60)) | 1)
        ns = [rng.randrange(1, 300 if radius == 1 else 90) for _ in range(5)]
        truth = at_steps(rule, radius, start, ns)
        for n in ns:
            got = far(rule, radius, start, n, want_row=True)
            if got is None:
                continue
            assert got == truth[n], (rule, radius, start, n)
            checked += 1
    for rule in range(256):
        ns = [1, 2, 3, 64, 100, 257, 1000, 1001]
        truth = at_steps(rule, 1, (0, 1), ns)
        for n in ns:
            got = far(rule, 1, (0, 1), n, want_row=True)
            if got is not None:
                assert got == truth[n], (rule, n)
                checked += 1
    # a few long ones
    for rule, radius in ((90, 1), (110, 1), (30, 1), (105, 1), (129, 1), (45, 1), (150, 1)):
        ns = [1500, 2049] if rule in (30, 45) else [20000, 33333, 65537]
        ns = [n - n % 2 for n in ns] if rule in (105, 45) else ns
        truth = at_steps(rule, radius, (0, 1), ns)
        for n in ns:
            assert far(rule, radius, (0, 1), n, want_row=True) == truth[n], (rule, n)
            checked += 1
    print(f"hl.py: {checked} rows equal to brute force")
