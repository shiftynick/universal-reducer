"""How much of wider.py's table depends on its seeds?

  totalistic   the same 64 rules, measured with other seeds for the starts
  random       the same 300 rules wider.py samples, measured with other
               seeds for the starts; and two other samples of 300
Run: python3 -B t_wider_seeds.py [workers]
"""
import sys
from multiprocessing import Pool
from random import Random

sys.path.insert(0, "/home/shifty/Work/universal-reducer")
sys.dont_write_bytecode = True

from finder import measured  # noqa: E402


def totalistic(code):
    return sum(((code >> bin(index).count("1")) & 1) << index for index in range(32))


def split_of(results):
    split = [0, 0, 0, 0]
    for routes in results:
        if "settles" in routes:
            split[0] += 1
        elif "reuse, patches" in routes:
            split[1] += 1
        elif "reuse, one cell" in routes:
            split[2] += 1
        else:
            split[3] += 1
    return split


def chunk(args):
    rules, seed = args
    rng = Random(seed)
    return [{f.route for f in measured(rule, rng, 2)} for rule in rules]


def original_sample():
    """The 300 rules wider.py draws: its generator after the totalistic census."""
    rng = Random(2027)
    first = [{f.route for f in measured(totalistic(code), rng, 2)} for code in range(64)]
    return first, [rng.getrandbits(32) for _ in range(300)]


def sample_job(_):
    return original_sample()


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    codes = [totalistic(code) for code in range(64)]
    with Pool(workers) as pool:
        pending = pool.apply_async(sample_job, (0,))
        tot = pool.map(chunk, [(codes, seed) for seed in (1, 2, 3, 4, 5, 6)], chunksize=1)
        first, sample = pending.get()
        print("totalistic, wider.py's own seed:", split_of(first), flush=True)
        for seed, results in zip((1, 2, 3, 4, 5, 6), tot):
            print(f"totalistic, starts from seed {seed}:", split_of(results), flush=True)
        # the same 300 rules, other starts: split into chunks of 50 so the work spreads
        for seed in (11, 12):
            parts = pool.map(chunk, [(sample[i:i + 50], seed * 100 + i) for i in range(0, 300, 50)], chunksize=1)
            print(f"wider.py's 300 rules, other starts (seed {seed}):",
                  split_of([r for part in parts for r in part]), flush=True)
        for seed in (21, 22):
            rng = Random(seed)
            other = [rng.getrandbits(32) for _ in range(300)]
            parts = pool.map(chunk, [(other[i:i + 50], seed * 100 + i) for i in range(0, 300, 50)], chunksize=1)
            print(f"another 300 random rules (seed {seed}):",
                  split_of([r for part in parts for r in part]), flush=True)
