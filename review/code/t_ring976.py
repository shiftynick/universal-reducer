"""FINDINGS.md: "one start on a 976-cell ring had not settled after 200
ring-widths of steps". How common is that? Rule 110 and its three relatives.
Run: python3 -B t_ring976.py
"""
from random import Random
from brute import ring_stepper

WIDTH, LIMIT = 976, 200 * 976
for rule, trials in ((110, 100), (124, 30), (137, 30), (193, 30)):
    step = ring_stepper(rule, WIDTH)
    rng = Random(1000 + rule)
    took = []
    unsettled = 0
    for _ in range(trials):
        state, seen, n = rng.getrandbits(WIDTH), set(), 0
        while state not in seen and n < LIMIT:
            seen.add(state)
            state = step(state)
            n += 1
        if state in seen:
            took.append(n / WIDTH)
        else:
            unsettled += 1
    took.sort()
    print(f"rule {rule}: {unsettled} of {trials} random starts not in a loop after 200 ring-widths; "
          f"the rest closed their loop within {took[-1]:.0f} ring-widths (median {took[len(took) // 2]:.0f}); "
          f"{sum(t > 20 for t in took) + unsettled} of {trials} took more than the finder's 20", flush=True)
