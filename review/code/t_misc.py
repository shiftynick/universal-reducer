"""Small independent checks on finder.py's helpers.
Run: python3 -B t_misc.py
"""
import sys
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import ring_run, ring_stepper  # noqa: E402
import finder  # noqa: E402

rng = Random(3)
n = 0
for radius in (1, 2):
    for width in (5, 6, 7, 61, 122, 244, 97):
        for _ in range(40):
            rule = rng.getrandbits(1 << (2 * radius + 1))
            cells = rng.getrandbits(width)
            assert finder.ring_step(rule, width, radius)(cells) == ring_stepper(rule, width, radius)(cells)
            if width < 10:
                assert finder.ring_step(rule, width, radius)(cells) == ring_run(rule, width, cells, 1, radius)
            n += 1
print(f"ring_step equals the independent steppers in {n} cases (radius 1 and 2, the census ring sizes)")


def flip(state, width):  # left-right mirror
    return sum(((state >> i) & 1) << (width - 1 - i) for i in range(width))


width = 23
full = (1 << width) - 1
for rule in range(256):
    for _ in range(6):
        cells = rng.getrandbits(width)
        after = ring_stepper(rule, width)(cells)
        assert ring_stepper(finder.mirror(rule), width)(flip(cells, width)) == flip(after, width), rule
        assert ring_stepper(finder.twin(rule), width)(cells ^ full) == after ^ full, rule
print("mirror() and twin() are the mirror image and the colour swap, all 256 rules")
print("10**18 has", (10**18).bit_length(), "binary digits and", bin(10**18).count("1"), "ones ->",
      (10**18).bit_length() - 1 + bin(10**18).count("1") - 1, "combines")
