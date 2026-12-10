"""Checks on the revised files (clever.py, translators.diffusion) and on the
revised write-up's settling figures for elementary rules.
Run: python3 -B t_revised.py
"""
import sys
from fractions import Fraction
from math import comb
from multiprocessing import Pool
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

import clever  # noqa: E402
import finder  # noqa: E402
import translators as T  # noqa: E402
from clever import Meter, digits_of, fast, recipes, repeated_addition, school  # noqa: E402
from translators import cycling, jump  # noqa: E402


def settle_job(args):
    rule, within = args
    rng = Random(7000 + rule)
    for width in finder.RING_WIDTHS:
        step = finder.ring_step(rule, width)
        for _ in range(finder.RING_STARTS):
            if cycling(step, rng.getrandbits(width), budget=within * width) is None:
                return rule, within, False
    return rule, within, True


if __name__ == "__main__":
    # --- 1. multiplication under the revised counting
    rng = Random(5)

    def big(bits):
        return rng.getrandbits(bits) | (1 << (bits - 1)) | 1

    def school_metered(a, b, meter):
        total = 0
        for i in range(b.bit_length()):
            if (b >> i) & 1:
                total = meter.add(total, a << i)
        return total

    original = clever.school
    print("bits      engine     school(flat)      fast   eng/fast | fast with its small products priced as the engine's additions   eng/that | recipes/fast combines")
    for bits in (1_000, 10_000, 100_000):
        a, b = big(bits), big(bits)
        d, s, f, r = Meter(), Meter(), Meter(), Meter()
        assert jump(repeated_addition(a, d), 0, b)[0] == a * b
        assert school(a, b, s) == a * b and fast(a, b, f) == a * b
        product, result = jump(recipes(r), (a, b), digits_of(a, b))
        assert product == a * b
        clever.school = school_metered
        f2 = Meter()
        assert fast(a, b, f2) == a * b
        clever.school = original
        print(f"{bits:>7,} {d.bits:>14,} {s.bits:>14,} {f.bits:>12,} {d.bits / f.bits:>6.1f} | {f2.bits:>14,} "
              f"{d.bits / f2.bits:>6.1f} | {r.bits / f.bits:.2f} {result.combines}")
    # the recipe route at awkward lengths and with very unequal numbers
    bad = 0
    for trial in range(400):
        x = rng.getrandbits(rng.randrange(1, 3000))
        y = rng.getrandbits(rng.randrange(1, 3000))
        if not x or not y:
            continue
        for n in (digits_of(x, y), 1, 2, 3, rng.randrange(1, 200)):
            bad += jump(recipes(Meter()), (x, y), n)[0] != x * y
    print(f"recipe route: wrong products in 400 random pairs x 5 recipe lengths: {bad} "
          "(the product is right whatever length of recipe is asked for)")

    # --- 2. the rescaled averaging pocket against exact arithmetic
    width, walkers = 51, 20_000
    t = T.averaged_walk(width, walkers)
    start = [width // 2] * walkers
    worst = 0.0
    for n in (1, 2, 7, 300, 1000, 3001, 10_000, 40_001):
        exact = [Fraction(0)] * width
        for j in range(n + 1):  # j steps to the right
            exact[(width // 2 + 2 * j - n) % width] += comb(n, j)
        total = 2 ** n
        got = jump(t, start, n)[0]
        gap = max(abs(g - float(e / total)) for g, e in zip(got, exact))
        worst = max(worst, gap)
    far = jump(t, start, 10**18)[0]
    print(f"averaging: largest gap from exact shares at 8 step counts up to 40,001: {worst:.2e}; "
          f"at 1e18 the shares sum to {sum(far):.12f} and differ from 1/51 by at most {max(abs(x - 1 / 51) for x in far):.2e}")

    # --- 3. how many elementary rules settle when the test waits longer
    with Pool(3) as pool:
        results = pool.map(settle_job, [(rule, within) for within in (20, 80, 320) for rule in range(256)], chunksize=8)
    for within in (20, 80, 320):
        ok = sorted(rule for rule, w, good in results if w == within and good)
        print(f"settles within {within} ring-widths: {len(ok)} of 256 ({100 * len(ok) / 256:.1f}%)")
        if within > 20:
            print("   gained over the shorter wait:", sorted(set(ok) - previous))
        previous = set(ok)
