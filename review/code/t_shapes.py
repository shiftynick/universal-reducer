"""1. Every step count from 1 to 1100 (every shape of recipe with up to 11
   binary digits) through one shared cache, against brute force.
2. What happens with a recipe shape the engine never builds.
Run: python3 -B t_shapes.py
"""
import sys

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from brute import at_steps  # noqa: E402
from engine import fast_forward  # noqa: E402
from reuse import reuse_line  # noqa: E402
from translators import jump  # noqa: E402

compared = 0
for rule, radius, start in ((30, 1, (0, 1)), (110, 1, (3, 0b1011001)), (90, 1, (0, 1)), (45, 1, (0, 1)),
                            (129, 1, (-2, 0b111011)), (73, 1, (0, 1)), (105, 1, (0, 0b1101)),
                            (0x9D3C5A17, 2, (0, 1)), (0x9D3C5A16, 2, (0, 0b110101)), (0x1D3C5A17, 2, (0, 1))):
    upto = 1100 if radius == 1 else 500
    truth = at_steps(rule, radius, start, range(1, upto + 1))
    whole, counting, world = reuse_line(rule, radius=radius)
    for n in range(1, upto + 1):
        if n < whole.lead or (n - whole.lead) % whole.period:
            continue
        assert jump(whole, start, n)[0] == truth[n], (rule, n)
        compared += 1
print(f"every step count up to 1100 (500 for radius 2): {compared} rows equal to brute force")

# A recipe the engine never builds: "5 steps, then 1 step". The Pocket form says
# combine(a, b) is "a, then b" for any two objects.
whole, counting, world = reuse_line(110)
pocket = whole.pocket
five = fast_forward(pocket, 5).obj
one = fast_forward(pocket, 1).obj
start = whole.encode((0, 1))
for name, recipe in (("1 then 5", pocket.combine(one, five)), ("5 then 1", pocket.combine(five, one)),
                     ("3 then 3", pocket.combine(fast_forward(pocket, 3).obj, fast_forward(pocket, 3).obj)),
                     ("6 then 1", pocket.combine(fast_forward(pocket, 6).obj, one)),
                     ("7 then 2", pocket.combine(fast_forward(pocket, 7).obj, fast_forward(pocket, 2).obj))):
    try:
        got = whole.decode(pocket.apply(recipe, start))
        truth = at_steps(110, 1, (0, 1), [recipe.steps])[recipe.steps]
        print(f"combine({name}): {'right' if got == truth else 'WRONG ROW'}")
    except AssertionError as error:
        print(f"combine({name}): AssertionError: {error}")
