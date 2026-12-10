"""Clever algorithms: multiplying two large numbers.

The system: start at 0 and add the number a, over and over. After b steps the
total is a times b. Four ways to get there, all counted in the same unit,
one single-bit addition. Shifting a number costs nothing in any of them.

  repeated addition through the engine
      The step object is the number a and combining is addition, so nothing
      is added to the form. Doubling turns b additions into about one
      addition per two binary digits of b. That is the school method in its
      binary shift-and-add form, the textbook twin of doubling.

  the school method, written out directly
      One shifted copy of a for every 1 among the binary digits of b, added
      up. Its count comes out the same as the engine's, to within 1%.

  the fast method (Karatsuba)
      Split each number into a high half and a low half. The school method
      needs four half-sized products; a rearrangement gets by with three.
      Do the same again inside each of the three.

  the fast method through the engine, as recipes
      The step object is a recipe for multiplying one-digit numbers, and
      combining two recipes only records "this one for the low digits, that
      one for the high digits", the way reuse.py records "this, then that".
      The engine builds the recipe for the full length in a few combines.
      Carrying the recipe out is the fast method, at about its cost.

What this shows. The fast method fits the form in the same weak sense as
reuse: the engine supplies a schedule of a few combines and the translator
does all the work. The engine's own doubling, with finished numbers as step
objects and combining as the only work, reaches the school method and stops
there: each combine handles a number at least as long as a, and at least one
combine is needed per binary digit of b.

An earlier version of this file said the fast method "does not fit the
form". An independent review showed that to be wrong as worded by building
the recipe translation below.
"""

from engine import Pocket
from translators import Translation, _same

CUTOFF = 32  # below this many bits the fast method hands over to the school method


class Meter:
    """Counts single-bit additions."""

    def __init__(self):
        self.bits = 0

    def add(self, a, b):
        self.bits += max(a.bit_length(), b.bit_length(), 1)
        return a + b

    def sub(self, a, b):
        self.bits += max(a.bit_length(), b.bit_length(), 1)
        return a - b


def school(a: int, b: int, meter: Meter) -> int:
    total = 0
    for i in range(b.bit_length()):
        if (b >> i) & 1:  # a blank row costs nothing, as in the engine's route
            total = meter.add(total, a << i)
    return total


def fast(a: int, b: int, meter: Meter) -> int:
    if not a or not b:
        return 0
    n = max(a.bit_length(), b.bit_length())
    if n <= CUTOFF:
        return school(a, b, meter)
    half = n // 2
    mask = (1 << half) - 1
    a_low, a_high, b_low, b_high = a & mask, a >> half, b & mask, b >> half
    low = fast(a_low, b_low, meter)
    high = fast(a_high, b_high, meter)
    # (a_low + a_high)(b_low + b_high) holds both cross products at once
    cross = fast(meter.add(a_low, a_high), meter.add(b_low, b_high), meter)
    cross = meter.sub(meter.sub(cross, low), high)
    return meter.add(meter.add(low, cross << half), high << (2 * half))


def repeated_addition(a: int, meter: Meter) -> Translation:
    """Start at 0 and add a at every step. The step object is the number a."""
    def combine(x, y):
        # The engine doubling an object adds a number to itself, which is a
        # shift, and shifts are free in every method here.
        return x << 1 if x == y else meter.add(x, y)

    pocket = Pocket(a, combine, meter.add, lambda x: max(1, x.bit_length()))
    return Translation(pocket, _same, _same, 0)


DIGIT = CUTOFF  # bits in one digit of the recipe route


class Recipe:
    """A way to multiply numbers `digits` digits long: either one digit by the
    school method, or one recipe for the low digits and one for the high."""

    __slots__ = ("digits", "low", "high")

    def __init__(self, digits, low=None, high=None):
        self.digits, self.low, self.high = digits, low, high


def _recipe_size(recipe: Recipe) -> int:
    seen, waiting = set(), [recipe]
    while waiting:
        part = waiting.pop()
        if part is not None and id(part) not in seen:
            seen.add(id(part))
            waiting += [part.low, part.high]
    return 192 * len(seen)  # three 64-bit fields per distinct recipe


def recipes(meter: Meter) -> Translation:
    """The fast method through the engine. The state is the pair (a, b), the
    number of steps is their length in digits, and the answer is a times b.

    The engine's combines build a recipe and do no arithmetic. All the work
    happens when the recipe is carried out, as in reuse.py.
    """
    def carry_out(recipe, x, y):
        if recipe.low is None:
            return school(x, y, meter)
        cut = recipe.low.digits * DIGIT
        mask = (1 << cut) - 1
        x_low, x_high, y_low, y_high = x & mask, x >> cut, y & mask, y >> cut
        low = carry_out(recipe.low, x_low, y_low)
        high = carry_out(recipe.high, x_high, y_high)
        cross = carry_out(recipe.high, meter.add(x_low, x_high), meter.add(y_low, y_high))
        cross = meter.sub(meter.sub(cross, low), high)
        return meter.add(meter.add(low, cross << cut), high << (2 * cut))

    pocket = Pocket(Recipe(1), lambda low, high: Recipe(low.digits + high.digits, low, high),
                    lambda recipe, pair: carry_out(recipe, *pair), _recipe_size)
    return Translation(pocket, _same, _same, 0)


def digits_of(a: int, b: int) -> int:
    return max(1, -(-max(a.bit_length(), b.bit_length()) // DIGIT))
