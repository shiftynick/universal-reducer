"""How much of the census of the 256 elementary rules depends on the one
random seed (2026) it was run with?
Run: python3 -B t_census.py [workers]
"""
import sys
from multiprocessing import Pool
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from finder import GROUPS, find, group  # noqa: E402

SEEDS = [2026, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]


def census(seed):
    rng = Random(seed)
    found = {rule: find(rule, rng) for rule in range(256)}
    groups = {g: [rule for rule in range(256) if group(found[rule]) == g] for g in GROUPS}
    routes = {rule: sorted(f.route for f in found[rule]) for rule in range(256)}
    return seed, groups, routes


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    with Pool(workers) as pool:
        results = pool.map(census, SEEDS, chunksize=1)
    base = None
    for seed, groups, routes in results:
        sizes = [len(groups[g]) for g in GROUPS]
        settles = {rule for rule in range(256) if "settles" in routes[rule]}
        one = {rule for rule in range(256) if "reuse, one cell" in routes[rule]}
        patches = {rule for rule in range(256) if "reuse, patches" in routes[rule]}
        wider_split = [len(settles), len(patches - settles), len(one - patches - settles),
                       256 - len(settles | patches | one)]
        print(f"seed {seed}: groups {sizes}  settles {len(settles)}  one cell {len(one)}  "
              f"patches {len(patches)}  wider.py split {wider_split}")
        print(f"   small patches: {groups[GROUPS[1]]}")
        print(f"   special starts: {groups[GROUPS[2]]}")
        print(f"   nothing: {groups[GROUPS[4]]}")
        if base is None:
            base = (settles, one, patches, groups)
        else:
            print(f"   versus seed {SEEDS[0]}: settles +{sorted(settles - base[0])} -{sorted(base[0] - settles)}; "
                  f"patches +{sorted(patches - base[2])} -{sorted(base[2] - patches)}; "
                  f"one cell +{sorted(one - base[1])} -{sorted(base[1] - one)}")
