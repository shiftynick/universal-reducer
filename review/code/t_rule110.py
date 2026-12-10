"""Two statements FINDINGS.md makes about rule 110.

1. "The search here found none [blurred versions] for blocks of two to four
   cells, and at five cells only a trivial one."
   coarse_search cannot reach blocks of five in reasonable time (it loops
   over 2**32 candidate blurs), so this uses a different, exact method: a
   blur into two colours is a way of splitting the block patterns into two
   sets that the block map respects (a two-class congruence). All such
   splits are found by forced merging. The method is first checked against
   coarse_search on all 256 rules for blocks of 2 and 3.

2. "one start on a 976-cell ring had not settled after 200 ring-widths of
   steps".
Run: python3 -B t_rule110.py
"""
import sys
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import ring_stepper, table_of  # noqa: E402
import translators as T  # noqa: E402


def block_map(rule, block):
    """F[l][m][r]: the middle block after `block` steps, as a number (cell i = bit i)."""
    table = table_of(rule, 1)
    n = 1 << block
    out = [[[0] * n for _ in range(n)] for _ in range(n)]
    for w in range(1 << (3 * block)):
        row = [(w >> i) & 1 for i in range(3 * block)]
        for _ in range(block):
            row = [table[4 * row[i - 1] + 2 * row[i] + row[i + 1]] for i in range(1, len(row) - 1)]
        out[w & (n - 1)][(w >> block) & (n - 1)][w >> (2 * block)] = sum(b << i for i, b in enumerate(row))
    return out


def two_class_splits(F):
    """Every split of the block patterns into two non-empty sets A (holding
    pattern 0) and B such that the set of F(l, m, r) depends only on the
    sets of l, m and r. Returned as the list of sets A."""
    n = len(F)
    found = []

    def find(parent, x):
        while parent[x] != x:
            x = parent[x]
        return x

    def merge(parent, x, y):
        """Merge x with y and everything that forces. Returns a new parent list."""
        parent = parent[:]
        todo = [(x, y)]
        while todo:
            a, b = todo.pop()
            ra, rb = find(parent, a), find(parent, b)
            if ra == rb:
                continue
            parent[rb] = ra
            for u in range(n):
                for v in range(n):
                    todo.append((F[a][u][v], F[b][u][v]))
                    todo.append((F[u][a][v], F[u][b][v]))
                    todo.append((F[u][v][a], F[u][v][b]))
        return parent

    def search(parent, other):
        # `other` is a pattern known to be in B, or None while B is still empty
        a_root = find(parent, 0)
        b_root = find(parent, other) if other is not None else None
        if b_root == a_root:
            return
        for x in range(n):
            root = find(parent, x)
            if root != a_root and root != b_root:
                search(merge(parent, 0, x), other)          # x joins A
                if other is None:
                    search(parent, x)                        # x starts B
                else:
                    search(merge(parent, other, x), other)   # x joins B
                return
        if b_root is not None:
            found.append(frozenset(x for x in range(n) if find(parent, x) == a_root))

    search(list(range(n)), None)
    return set(found)


def coarse_rule(F, A):
    """The coarse rule when patterns in A are white (0) and the rest black."""
    n = len(F)
    colour = [0 if x in A else 1 for x in range(n)]
    table = {}
    for l in range(n):
        for m in range(n):
            for r in range(n):
                key = 4 * colour[l] + 2 * colour[m] + colour[r]
                value = colour[F[l][m][r]]
                assert table.setdefault(key, value) == value
    return sum(table[k] << k for k in range(8))


# --- the method against coarse_search, all rules, blocks 2 and 3
for rule in range(256):
    theirs = T.coarse_search(rule)
    for block in (2, 3):
        F = block_map(rule, block)
        splits = two_class_splits(F)
        mine = set()
        for A in splits:
            P_black_outside = sum(1 << x for x in range(1 << block) if x not in A)
            P_black_inside = sum(1 << x for x in A)
            mine.add(P_black_outside)
            mine.add(P_black_inside)
        assert mine == {P for b, P, g in theirs if b == block}, (rule, block)
print("the split search finds exactly coarse_search's blurs for all 256 rules, blocks 2 and 3")

# --- rule 110
for block in (2, 3, 4, 5, 6):
    F = block_map(110, block)
    splits = two_class_splits(F)
    print(f"rule 110, blocks of {block}: {len(splits)} two-colour blur(s)")
    for A in splits:
        g = coarse_rule(F, A)
        other = [x for x in range(1 << block) if x not in A]
        small = other if len(other) <= len(A) else sorted(A)
        cells = [format(x, f"0{block}b")[::-1] for x in small]
        print(f"   one side of the split: {cells}; coarse rule {g} (or its colour swap)")

# --- the 976-cell ring
width, limit = 976, 200 * 976
step = ring_stepper(110, width)
rng = Random(110)
unsettled = 0
for trial in range(12):
    state = rng.getrandbits(width)
    seen = {}
    n = 0
    while state not in seen and n < limit:
        seen[state] = n
        state = step(state)
        n += 1
    settled = state in seen
    unsettled += not settled
    print(f"rule 110, ring of 976, start {trial}: "
          + (f"in a loop after {n} steps ({n / width:.0f} ring-widths)" if settled else "not in a loop after 200 ring-widths"),
          flush=True)
print(f"{unsettled} of 12 starts had not settled")
