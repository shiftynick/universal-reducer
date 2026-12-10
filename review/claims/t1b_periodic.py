"""Target 1, the honest half: what the engine's own doubling can do below n squared.

Objects here are finished pairs (shift, addend) standing for x -> (x << shift) + addend.
combine is one shift and one addition, nothing else. No recipes, no cache, apply is one addition.
The catch: it only multiplies by a number whose bits repeat (pattern p, repeated N times).

Run with: python3 -B t1b_periodic.py
"""
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, "/home/shifty/Work/universal-reducer")
from clever import Meter, fast, school  # noqa: E402
from engine import Pocket, fast_forward  # noqa: E402

random.seed(6)
print("a = random n-bit number; b = a 32-bit pattern repeated n/32 times (so b also has n bits)")
print(f"{'bits':>8}  {'engine, shift-and-add objects':>30}  {'combines':>8}  {'fast (clever.py)':>17}  {'school':>15}  largest object")
for bits in (1_024, 10_240, 102_400):
    a = random.getrandbits(bits) | (1 << (bits - 1)) | 1
    p = random.getrandbits(32) | (1 << 31) | 1
    repeats = bits // 32
    b = sum(p << (32 * i) for i in range(repeats))
    meter, m_fast, m_school = Meter(), Meter(), Meter()
    addend = school(a, p, meter)                       # a times the 32-bit pattern, by the school method

    def combine(first, second):                        # do `first`, then `second`
        return (meter.add(first[0], second[0]), meter.add(first[1] << second[0], second[1]))

    pocket = Pocket((32, addend), combine, lambda obj, x: meter.add(x << obj[0], obj[1]),
                    lambda obj: obj[1].bit_length() + obj[0].bit_length())
    result = fast_forward(pocket, repeats)
    assert pocket.apply(result.obj, 0) == a * b
    assert fast(a, b, m_fast) == a * b
    school(a, b, m_school)
    print(f"{bits:>8,}  {meter.bits:>30,}  {result.combines:>8}  {m_fast.bits:>17,}  {m_school.bits:>15,}  {result.largest:,} bits")
