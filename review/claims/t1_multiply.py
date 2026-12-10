"""Target 1: does fast multiplication fit the form?

Three translations of "multiply two n-bit numbers" that all go through the
project's unchanged engine.fast_forward with more than zero combines, all
counted in clever.py's unit (Meter: single-bit additions; shifts and
splitting are free there, so they are free here).

K2  seed + generic executor.  The step object is a constant-size table (a
    "seed"): how to multiply two d-digit numbers using r digit products.
    combine(A, B) is "A's levels, then B's levels" (tuple concatenation: an
    associative composition, the object stays small). apply is a generic
    executor that has no three-way split in its code. Karatsuba is the seed
    with d=2, r=3. Handing the SAME combine and apply the school seed (d=2,
    r=4) gives the school method. So whether the total is sub-quadratic is
    decided by a 3x2 table, not by anything in combine or apply.

K1  recipes, mirroring reuse.py.  The step object is a recipe for "multiply
    one-digit numbers"; combine records "a, then b" exactly as Reuse.then
    does; apply walks the recipe the engine built, using the first part once
    and the second part twice, the way Reuse.run uses `first` three times
    and `second` twice. N is the number of 32-bit digits.

K0  the engine as a clock.  N = 2**T makes fast_forward call
    combine(power, power) exactly T times and nothing else. combine does one
    linear pass of the level-by-level Karatsuba machine per call.

Run with: python3 -B t1_multiply.py
"""

import math
import random
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, "/home/shifty/Work/universal-reducer")

from clever import Meter, fast, repeated_addition, school  # noqa: E402
from engine import Pocket, fast_forward  # noqa: E402
from translators import jump  # noqa: E402

random.seed(5)


# --------------------------------------------------------------------------
# K2: seeds and the generic executor
# --------------------------------------------------------------------------

class Seed:
    """A way to multiply two d-digit numbers with r digit products.
    U, V (r x d) say which digits to add up before each product; W ((2d-1) x r)
    says how to add and subtract the products to get each output digit."""

    def __init__(self, name, U, V, W):
        self.name, self.U, self.V, self.W = name, U, V, W
        self.d, self.r = len(U[0]), len(U)
        assert len(V) == self.r and len(W) == 2 * self.d - 1 and all(len(row) == self.r for row in W)
        assert all(x >= 0 for row in U + V for x in row)


KARATSUBA = Seed("Karatsuba seed (2 digits, 3 products)",
                 [[1, 0], [1, 1], [0, 1]], [[1, 0], [1, 1], [0, 1]],
                 [[1, 0, 0], [-1, 1, -1], [0, 0, 1]])
SCHOOL = Seed("school seed (2 digits, 4 products)",
              [[1, 0], [1, 0], [0, 1], [0, 1]], [[1, 0], [0, 1], [1, 0], [0, 1]],
              [[1, 0, 0, 0], [0, 1, 1, 0], [0, 0, 0, 1]])
KARATSUBA3 = Seed("3-digit seed (3 digits, 6 products)",
                  [[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1]],
                  [[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [1, 0, 1], [0, 1, 1]],
                  [[1, 0, 0, 0, 0, 0], [-1, -1, 0, 1, 0, 0], [-1, 1, -1, 0, 1, 0],
                   [0, -1, -1, 0, 0, 1], [0, 0, 1, 0, 0, 0]])


def spread(matrix, values, meter):
    """One level down: split the list into d equal parts and form each row's sum of parts."""
    d, r = len(matrix[0]), len(matrix)
    m = len(values) // d
    parts = [values[j * m:(j + 1) * m] for j in range(d)]
    out = [0] * (m * r)
    for row_index, row in enumerate(matrix):
        used = [parts[j] for j in range(d) if row[j]]
        column = used[0]
        for other in used[1:]:
            column = [meter.add(p, q) for p, q in zip(column, other)]
        out[row_index::r] = column
    return out


def gather(matrix, products, weight, meter):
    """One level up: each group of r products becomes one number, digit `weight` bits wide."""
    r = len(matrix[0])
    out = []
    for g in range(0, len(products), r):
        group = products[g:g + r]
        total = None
        for j, row in enumerate(matrix):
            digit = None
            for index in range(r):  # the positive terms first, so nothing starts from a bare minus
                if row[index] > 0:
                    digit = group[index] if digit is None else meter.add(digit, group[index])
            for index in range(r):
                if row[index] < 0:
                    digit = meter.sub(digit, group[index])
            total = digit if total is None else meter.add(total, digit << (j * weight))
        out.append(total)
    return out


def execute(levels, x, y, meter):
    """Carry out a tower of seeds on two numbers. Knows nothing about any particular seed."""
    digits = math.prod(seed.d for seed in levels)
    width = -(-max(x.bit_length(), y.bit_length(), 1) // digits)
    mask = (1 << width) - 1
    xs = [(x >> (width * i)) & mask for i in range(digits)]
    ys = [(y >> (width * i)) & mask for i in range(digits)]
    for seed in levels:
        xs, ys = spread(seed.U, xs, meter), spread(seed.V, ys, meter)
    products = [school(p, q, meter) for p, q in zip(xs, ys)]
    for seed in reversed(levels):
        products = gather(seed.W, products, width, meter)
        width *= seed.d
    return products[0]


def seed_pocket(seed, meter):
    return Pocket(
        step=(seed,),
        combine=lambda a, b: a + b,                       # a's levels, then b's levels
        apply=lambda levels, state: execute(levels, state[0], state[1], meter),
        size=lambda levels: 64 * len(levels),
    )


def k2(seed, a, b, levels, meter):
    pocket = seed_pocket(seed, meter)
    result = fast_forward(pocket, levels)
    return pocket.apply(result.obj, (a, b)), result


# --------------------------------------------------------------------------
# K1: recipes, mirroring reuse.py
# --------------------------------------------------------------------------

DIGIT = 32


class Recipe:
    __slots__ = ("steps", "first", "second")

    def __init__(self, steps, first=None, second=None):
        self.steps, self.first, self.second = steps, first, second


def k1(a, b, meter):
    def carry_out(recipe, x, y):
        if recipe.first is None:
            return school(x, y, meter)
        cut = recipe.first.steps * DIGIT
        mask = (1 << cut) - 1
        x_low, x_high, y_low, y_high = x & mask, x >> cut, y & mask, y >> cut
        low = carry_out(recipe.first, x_low, y_low)
        high = carry_out(recipe.second, x_high, y_high)
        cross = carry_out(recipe.second, meter.add(x_low, x_high), meter.add(y_low, y_high))
        cross = meter.sub(meter.sub(cross, low), high)
        return meter.add(meter.add(low, cross << cut), high << (2 * cut))

    pocket = Pocket(Recipe(1), lambda p, q: Recipe(p.steps + q.steps, p, q),
                    lambda recipe, state: carry_out(recipe, *state), lambda recipe: recipe.steps)
    n = -(-max(a.bit_length(), b.bit_length()) // DIGIT)
    result = fast_forward(pocket, n)
    return pocket.apply(result.obj, (a, b)), result


# --------------------------------------------------------------------------
# K0: the engine as a clock
# --------------------------------------------------------------------------

def k0(seed, a, b, levels, meter):
    digits = seed.d ** levels
    width = -(-max(a.bit_length(), b.bit_length(), 1) // digits)
    mask = (1 << width) - 1
    start = ("split", 0, [(a >> (width * i)) & mask for i in range(digits)],
             [(b >> (width * i)) & mask for i in range(digits)], width)

    def one_pass(config, _same):
        stage, done, xs, ys, weight = config
        if stage == "split":
            xs, ys, done = spread(seed.U, xs, meter), spread(seed.V, ys, meter), done + 1
            return ("multiply" if done == levels else "split", done, xs, ys, weight)
        if stage == "multiply":
            return ("merge", done, [school(p, q, meter) for p, q in zip(xs, ys)], None, weight)
        return ("merge", done - 1, gather(seed.W, xs, weight, meter), None, weight * seed.d)

    pocket = Pocket(start, one_pass, lambda config, _state: config[2][0], lambda config: 1)
    result = fast_forward(pocket, 2 ** (2 * levels + 1))
    return pocket.apply(result.obj, None), result


# --------------------------------------------------------------------------
# checks
# --------------------------------------------------------------------------

def big(bits):
    return random.getrandbits(bits) | (1 << (bits - 1)) | 1


for _ in range(300):
    a, b = random.getrandbits(random.randrange(1, 700)), random.getrandbits(random.randrange(1, 700))
    for seed in (KARATSUBA, SCHOOL, KARATSUBA3):
        for levels in (1, 2, 3, 5):
            assert k2(seed, a, b, levels, Meter())[0] == a * b
    assert k2(KARATSUBA, a, b, 7, Meter())[0] == a * b
    if a and b:
        assert k1(a, b, Meter())[0] == a * b
    assert k0(KARATSUBA, a, b, 3, Meter())[0] == a * b
# mixed towers: the engine is never asked for these, but the executor and combine accept them
mixed = seed_pocket(KARATSUBA, Meter())
tower = mixed.combine(mixed.combine((KARATSUBA,), (KARATSUBA3,)), (SCHOOL,))
a, b = big(900), big(900)
assert mixed.apply(tower, (a, b)) == a * b
# associativity of combine, which is what lets the engine's order of combining not matter
assert mixed.combine(mixed.combine((KARATSUBA,), (SCHOOL,)), (KARATSUBA3,)) == \
    mixed.combine((KARATSUBA,), mixed.combine((SCHOOL,), (KARATSUBA3,)))
print("checks passed: K0, K1, K2 all give exact products\n")


# --------------------------------------------------------------------------
# measurements
# --------------------------------------------------------------------------

def levels_for(bits, d):
    return max(1, math.ceil(math.log(bits / 32, d) - 1e-9))


print("A. The write-up's three sizes, in clever.py's unit (single-bit additions)")
head = ("bits", "engine+repeated add", "school", "fast (clever.py)", "K2 Karatsuba seed", "combines",
        "K1 recipes", "combines", "K0 clock", "combines", "school/K2", "K2/fast")
rows = [head]
for bits in (1_000, 10_000, 100_000):
    a, b = big(bits), big(bits)
    m_eng, m_school, m_fast, m_k2, m_k1, m_k0 = (Meter() for _ in range(6))
    assert jump(repeated_addition(a, m_eng), 0, b)[0] == a * b
    assert school(a, b, m_school) == a * b
    assert fast(a, b, m_fast) == a * b
    levels = levels_for(bits, 2)
    product, r2 = k2(KARATSUBA, a, b, levels, m_k2)
    assert product == a * b
    product, r1 = k1(a, b, m_k1)
    assert product == a * b
    product, r0 = k0(KARATSUBA, a, b, levels, m_k0)
    assert product == a * b
    rows.append((f"{bits:,}", f"{m_eng.bits:,}", f"{m_school.bits:,}", f"{m_fast.bits:,}", f"{m_k2.bits:,}",
                 str(r2.combines), f"{m_k1.bits:,}", str(r1.combines), f"{m_k0.bits:,}", str(r0.combines),
                 f"{m_school.bits / m_k2.bits:.1f}", f"{m_k2.bits / m_fast.bits:.2f}"))
widths = [max(len(r[i]) for r in rows) for i in range(len(head))]
for r in rows:
    print("  " + "  ".join(cell.rjust(w) for cell, w in zip(r, widths)))

print("\nB. Same combine, same apply, same engine; only the seed changes.")
print("   Growth exponent = log(cost ratio) / log(size ratio) between consecutive sizes.")
for seed, sizes in ((SCHOOL, [32 * 2 ** k for k in range(4, 10)]),
                    (KARATSUBA, [32 * 2 ** k for k in range(4, 13)]),
                    (KARATSUBA3, [32 * 3 ** k for k in range(2, 8)])):
    print(f"   {seed.name}: expected exponent {math.log(seed.r, seed.d):.3f}")
    previous = None
    for bits in sizes:
        a, b = big(bits), big(bits)
        meter = Meter()
        levels = levels_for(bits, seed.d)
        t0 = time.perf_counter()
        product, result = k2(seed, a, b, levels, meter)
        assert product == a * b
        slope = "" if previous is None else \
            f"exponent {math.log(meter.bits / previous[1]) / math.log(bits / previous[0]):.3f}"
        print(f"     {bits:>8,} bits  levels {levels:>2}  combines {result.combines}  "
              f"cost {meter.bits:>15,}  cost/n^2 {meter.bits / bits ** 2:6.3f}  {slope}"
              f"   ({time.perf_counter() - t0:.1f}s)")
        previous = (bits, meter.bits)

print("\nC. Where the engine's own count on repeated addition comes from (clever.py's 'engine' column).")
print("   A doubling is combine(power, power): adding a number to itself, which is a shift. Shifts are")
print("   free in the school and fast columns, but Meter.add charges the doubling at full length.")
for bits in (1_000, 10_000, 100_000):
    a, b = big(bits), big(bits)

    class Split(Meter):
        def __init__(self):
            super().__init__()
            self.doubling = 0

        def add(self, p, q):
            if p is q:
                self.doubling += max(p.bit_length(), 1)
            return super().add(p, q)

    meter, m_school, m_fast = Split(), Meter(), Meter()
    assert jump(repeated_addition(a, meter), 0, b)[0] == a * b
    school(a, b, m_school)
    fast(a, b, m_fast)
    rest = meter.bits - meter.doubling
    print(f"   {bits:>7,} bits: engine total {meter.bits:,} = doublings {meter.doubling:,} + other additions {rest:,};"
          f"  engine/fast {meter.bits / m_fast.bits:.1f}, without the doublings {rest / m_fast.bits:.1f},"
          f"  school/fast {m_school.bits / m_fast.bits:.1f}")
