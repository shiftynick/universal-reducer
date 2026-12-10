"""Is the count of single-bit additions like for like between the three
multiplication routes of clever.py?
Run: python3 -B t_clever.py
"""
import random
import sys

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

import clever  # noqa: E402
from clever import Meter, fast, repeated_addition, school  # noqa: E402
from engine import fast_forward  # noqa: E402
from translators import jump  # noqa: E402

rng = random.Random(5)


def big(bits):
    return rng.getrandbits(bits) | (1 << (bits - 1)) | 1


def school_metered(a, b, meter):
    """The school method charged the way Meter charges everything else:
    one addition per black digit of b, at the length of the longer number."""
    total = 0
    for i in range(b.bit_length()):
        if (b >> i) & 1:
            total = meter.add(total, a << i)
    return total


def engine_split(a, b):
    """The engine's cost split into doublings (power + power) and the rest."""
    doublings = Meter()
    others = Meter()

    def combine(x, y):
        return (doublings if x == y else others).add(x, y)

    from engine import Pocket
    pocket = Pocket(a, combine, others.add, lambda x: max(1, x.bit_length()))
    result = fast_forward(pocket, b)
    assert others.add(result.obj, 0) == a * b
    return doublings.bits, others.bits


original_school = clever.school
print(f"{'bits':>8} {'engine':>16} {'school':>16} {'fast':>14} {'eng/fast':>9} {'school/fast':>11} "
      f"{'eng/school':>10} | {'fast, leaves at engine price':>28} {'eng/that':>8} | "
      f"{'school by Meter':>15} {'fast by Meter':>14} {'eng/fast':>8} {'school/fast':>11}")
for bits in (1_000, 10_000, 100_000):
    a, b = big(bits), big(bits)
    d, s, f = Meter(), Meter(), Meter()
    assert jump(repeated_addition(a, d), 0, b)[0] == a * b
    assert school(a, b, s) == a * b
    assert fast(a, b, f) == a * b

    # the fast method with its small products priced the way the engine's products are priced
    clever.school = lambda x, y, meter: jump(repeated_addition(x, meter), 0, y)[0]
    f_engine_leaves = Meter()
    assert fast(a, b, f_engine_leaves) == a * b

    # everything priced by Meter.add: the school method, and the fast method's small products
    clever.school = school_metered
    s_meter, f_meter = Meter(), Meter()
    assert school_metered(a, b, s_meter) == a * b
    assert fast(a, b, f_meter) == a * b
    clever.school = original_school

    print(f"{bits:>8,} {d.bits:>16,} {s.bits:>16,} {f.bits:>14,} {d.bits / f.bits:>9.1f} "
          f"{s.bits / f.bits:>11.1f} {d.bits / s.bits:>10.2f} | {f_engine_leaves.bits:>28,} "
          f"{d.bits / f_engine_leaves.bits:>8.1f} | {s_meter.bits:>15,} {f_meter.bits:>14,} "
          f"{d.bits / f_meter.bits:>8.1f} {s_meter.bits / f_meter.bits:>11.1f}")
    if bits <= 10_000:
        dbl, rest = engine_split(a, b)
        print(f"         engine split: doublings {dbl:,} ({dbl / bits**2:.2f} n^2), "
              f"other additions {rest:,} ({rest / bits**2:.2f} n^2)")

# how much of the fast method's bill is its small school products?
class Split(Meter):
    pass


leaves = [0]


def counting_school(x, y, meter):
    before = meter.bits
    out = original_school(x, y, meter)
    leaves[0] += meter.bits - before
    return out


clever.school = counting_school
for bits in (1_000, 10_000, 100_000):
    a, b = big(bits), big(bits)
    leaves[0] = 0
    m = Meter()
    fast(a, b, m)
    print(f"{bits:,} bits: fast method {m.bits:,}, of which small school products {leaves[0]:,} "
          f"({100 * leaves[0] / m.bits:.0f}%)")
clever.school = original_school
