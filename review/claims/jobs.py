"""Background measurement jobs for the review (targets 3 and 5).

Run as: python3 -B jobs.py PART OF   (one process handles the jobs whose index % OF == PART)
Appends one JSON line per finished job to out/part{PART}.jsonl.

Nothing here writes into the project directory.
"""

import json
import os
import sys
import time
from random import Random

sys.dont_write_bytecode = True
sys.path.insert(0, "/home/shifty/Work/universal-reducer")

from finder import GROUPS, find, group, ring_step  # noqa: E402
from reuse import OverBudget, reuse_line  # noqa: E402
from translators import jump  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FAR = 10**18
HIGH = 400_000      # four times the write-up's reuse budget
DEFAULT = 100_000   # the write-up's reuse budget
ONE_CELL = (0, 1)

ELEM_WIDTH_CAPS = {61: 400, 122: 400, 244: 400, 488: 160, 976: 80}   # ring width -> cap in ring-widths
WIDE_WIDTH_CAPS = {61: 80, 122: 80, 244: 80, 488: 40}

PATCH_RULES = [18, 105, 107, 110, 122, 124, 126, 129, 146, 153, 161, 165, 182, 183, 195, 60, 90, 102, 150]
PATCH_SIZES = [10, 20, 40, 80, 160, 320]

WIDE_SAMPLE = [Random(777).getrandbits(32) for _ in range(1)]  # placeholder, replaced below
_rng = Random(777)
WIDE_SAMPLE = [_rng.getrandbits(32) for _ in range(200)]


def patches(n, size=40, seed=4242):
    rng = Random(seed * 1000 + size)
    return [(rng.randrange(-50, 50), rng.getrandbits(size) | 1 | (1 << (size - 1))) for _ in range(n)]


def reuse_entries(rule, start, cap, radius, far=FAR):
    """(table entries filled, cells differing from background at step far), or (None, None) past the cap."""
    _, counting, world = reuse_line(rule, cap, radius)
    try:
        count, _ = jump(counting, start, far)
    except OverBudget:
        return None, None
    return world.filled, count


def job_reuse(rule, radius):
    out = {}
    e, c = reuse_entries(rule, ONE_CELL, HIGH, radius)
    out["cell"] = [e, c if c is None or c < 10**30 else float(c)]
    out["cell_far9"] = reuse_entries(rule, ONE_CELL, HIGH, radius, 10**9)[0]
    out["cell_far36"] = reuse_entries(rule, ONE_CELL, HIGH, radius, 10**36)[0] if e is not None else None
    cap, fails_default, rows = HIGH, 0, []
    for start in patches(12):
        e, c = reuse_entries(rule, start, cap, radius)
        rows.append([e, cap, None if c is None else (c if c < 10**30 else float(c))])
        if e is None:
            cap = DEFAULT          # this rule already fails at the high cap; only count passes at the default
        if e is None or e > DEFAULT:
            fails_default += 1
            if fails_default >= 4:  # cannot reach 9 of 12 any more
                break
    out["patches"] = rows
    return out


def settle(rule, width, radius, seed, cap_steps):
    step = ring_step(rule, width, radius)
    state = Random(seed).getrandbits(width)
    seen = {}
    t = 0
    while state not in seen:
        if t >= cap_steps:
            return None
        seen[state] = t
        state = step(state)
        t += 1
    lead = seen[state]
    return [lead, t - lead]


def job_settle(rule, radius, caps):
    out = {}
    for width, cap in caps.items():
        out[str(width)] = [settle(rule, width, radius, 7919 * rule + 31 * width + s, cap * width)
                           for s in range(6)]
    return out


def job_psize(rule):
    out = {}
    for size in PATCH_SIZES:
        row = []
        for start in patches(5, size, seed=99):
            row.append(reuse_entries(rule, start, HIGH, 1)[0])
        out[str(size)] = row
    return out


def job_census(seed):
    rng = Random(seed)
    census = {rule: find(rule, rng) for rule in range(256)}
    routes = {}
    for rule, found in census.items():
        for f in found:
            routes.setdefault(f.route, []).append(rule)
    groups = {g: [r for r in range(256) if group(census[r]) == g] for g in GROUPS}
    return {"routes": routes, "groups": groups}


def all_jobs():
    jobs = [("census", "elem", seed) for seed in (11, 12, 13)]
    jobs += [("reuse", "elem", rule) for rule in range(256)]
    jobs += [("settle", "elem", rule) for rule in range(256)]
    jobs += [("psize", "elem", rule) for rule in PATCH_RULES]
    jobs += [("settle", "wide", rule) for rule in WIDE_SAMPLE]
    jobs += [("reuse", "wide", rule) for rule in WIDE_SAMPLE]
    return jobs


def run(job):
    kind, family, rule = job
    radius = 1 if family == "elem" else 2
    if kind == "census":
        return job_census(rule)
    if kind == "reuse":
        return job_reuse(rule, radius)
    if kind == "settle":
        return job_settle(rule, radius, ELEM_WIDTH_CAPS if family == "elem" else WIDE_WIDTH_CAPS)
    if kind == "psize":
        return job_psize(rule)
    raise ValueError(kind)


def main():
    part, of = int(sys.argv[1]), int(sys.argv[2])
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    path = os.path.join(HERE, "out", f"part{part}.jsonl")
    done = set()
    if os.path.exists(path):
        with open(path) as handle:
            for line in handle:
                rec = json.loads(line)
                done.add(tuple(rec["job"]))
    with open(path, "a") as handle:
        for index, job in enumerate(all_jobs()):
            if index % of != part or job in done:
                continue
            t0 = time.perf_counter()
            result = run(job)
            handle.write(json.dumps({"job": list(job), "seconds": round(time.perf_counter() - t0, 2),
                                     "result": result}) + "\n")
            handle.flush()


if __name__ == "__main__":
    main()
