"""Read out/part*.jsonl (written by jobs.py) and print the sensitivity tables for target 3."""

import glob
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
data = {}
for path in sorted(glob.glob(os.path.join(HERE, "out", "part*.jsonl"))):
    with open(path) as handle:
        for line in handle:
            rec = json.loads(line)
            data[tuple(rec["job"])] = rec["result"]

DEFAULT = 100_000


def get(kind, family):
    return {job[2]: result for job, result in data.items() if job[0] == kind and job[1] == family}


def settles(result, widths, within):
    """Every start on every listed ring in a loop within `within` ring-widths of steps (the finder's test)."""
    for width in widths:
        for cell in result[str(width)]:
            if cell is None or cell[0] + cell[1] > within * width:
                return False
    return True


def cell_ok(result, budget, key="cell"):
    value = result[key][0] if key == "cell" else result[key]
    return value is not None and value <= budget


def patch_passes(result, budget):
    """(patches within budget, patches tried). After 4 failures at the default budget the job stopped."""
    rows = result["patches"]
    return sum(1 for e, cap, c in rows if e is not None and e <= budget), len(rows)


def all_patches(result, budget):
    rows = result["patches"]
    if budget > DEFAULT and any(cap < budget for e, cap, c in rows):
        return False  # a patch already failed at the high cap
    return len(rows) == 12 and all(e is not None and e <= budget for e, cap, c in rows)


def classify(settle_result, reuse_result, widths=(61, 122, 244), within=20, budget=DEFAULT, need=12):
    if settles(settle_result, widths, within):
        return 0
    passed, tried = patch_passes(reuse_result, budget)
    patches_ok = all_patches(reuse_result, budget) if need == 12 else (passed >= need)
    if patches_ok:
        return 1
    if cell_ok(reuse_result, budget):
        return 2
    return 3


def show_split(title, counts, total):
    names = ("settles", "restless, every patch", "restless, one cell only", "nothing")
    print(f"   {title:<58}" + "  ".join(f"{names[i]} {counts[i]:>3} ({100 * counts[i] / total:4.1f}%)" for i in range(4)))


# ---------------------------------------------------------------------------------------------
print("=" * 100)
print("ELEMENTARY RULES (all 256)")
er, es = get("reuse", "elem"), get("settle", "elem")
assert len(er) == 256 and len(es) == 256

print("\n0. The original finder with three other seeds for its random starts (seed 2026 gives 221 / 15 / 9 / 0 / 11):")
for job, result in sorted(data.items()):
    if job[0] == "census":
        counts = [len(v) for v in result["groups"].values()]
        routes = {k: len(v) for k, v in result["routes"].items()}
        print(f"   seed {job[2]}: groups {counts}; settles {routes.get('settles')}, one cell {routes.get('reuse, one cell')}, "
              f"patches {routes.get('reuse, patches')}; patch-only group {result['groups']['the whole row, but only from small patches on a blank line']}")
        print(f"            special-start group {result['groups']['the whole row, but only from special starts']}")

print("\n1. What the headline 245 is made of (default thresholds, my fixed set of 12 patches):")
one_cell = {r for r in range(256) if cell_ok(er[r], DEFAULT)}
every_patch = {r for r in range(256) if all_patches(er[r], DEFAULT)}
settling = {r for r in range(256) if settles(es[r], (61, 122, 244), 20)}
print(f"   pass from one black cell: {len(one_cell)};  from all 12 patches: {len(every_patch)};  settle: {len(settling)}")
print(f"   settle but NOT one-cell: {sorted(settling - one_cell)};  every-patch but NOT one-cell: {sorted(every_patch - one_cell)}")
print(f"   so 'any route found something' = one-cell route alone: {len(one_cell | every_patch | settling)} vs {len(one_cell)}")
print(f"   rules failing from one cell: {sorted(set(range(256)) - one_cell)}")

print("\n2. Reuse from one black cell: how many rules reach the far step within a budget of table entries")
print("   budget       " + "  ".join(f"{b:>9,}" for b in (300, 1_000, 3_000, 10_000, 30_000, 100_000, 400_000)))
for key, name in (("cell_far9", "to 1e9 "), ("cell", "to 1e18"), ("cell_far36", "to 1e36")):
    print(f"   {name}      " + "  ".join(f"{sum(cell_ok(er[r], b, key) for r in range(256)):>9}"
                                         for b in (300, 1_000, 3_000, 10_000, 30_000, 100_000, 400_000)))
near = sorted((er[r]["cell"][0], r) for r in range(256) if er[r]["cell"][0] and er[r]["cell"][0] > 10_000)
print(f"   rules needing more than 10,000 entries from one cell (entries, rule): {near}")
print(f"   rules passing to 1e9 but not 1e18 at 400,000: "
      f"{[r for r in range(256) if cell_ok(er[r], 400_000, 'cell_far9') and not cell_ok(er[r], 400_000)]}")

print("\n3. Reuse from 12 random 40-cell patches")
print("   budget                       " + "  ".join(f"{b:>9,}" for b in (3_000, 10_000, 30_000, 100_000, 400_000)))
print("   rules passing all 12         " + "  ".join(f"{sum(all_patches(er[r], b) for r in range(256)):>9}"
                                                      for b in (3_000, 10_000, 30_000, 100_000, 400_000)))
for need in (11, 10, 9):
    print(f"   rules passing at least {need:>2}    " + "  ".join(
        f"{sum(patch_passes(er[r], b)[0] >= need for r in range(256)):>9}" for b in (3_000, 10_000, 30_000, 100_000)))
partial = {r: patch_passes(er[r], DEFAULT) for r in range(256) if 0 < patch_passes(er[r], DEFAULT)[0] < 12
           or (patch_passes(er[r], DEFAULT)[0] == 0 and r in one_cell)}
print(f"   rules that pass some but not all (rule: passed of tried; the job stops after 4 failures): {partial}")

print("\n4. Settling on a ring: rules passing 'every one of 6 starts in a loop within T ring-widths of steps'")
ts = (2, 5, 10, 20, 40, 80, 160, 400)
print("   ring widths            T = " + "  ".join(f"{t:>4}" for t in ts))
for widths in ((61, 122, 244), (61,), (122,), (244,), (488,), (976,), (61, 122, 244, 488, 976)):
    cap = min({61: 400, 122: 400, 244: 400, 488: 160, 976: 80}[w] for w in widths)
    cells = [f"{sum(settles(es[r], widths, t) for r in range(256)):>4}" if t <= cap else "   -" for t in ts]
    print(f"   {str(widths):<26} " + "  ".join(cells))
base = {r for r in range(256) if settles(es[r], (61, 122, 244), 20)}
big = {r for r in range(256) if settles(es[r], (488, 976), 20)}
print(f"   settle at 61/122/244 within 20 but not at 488/976 within 20: {sorted(base - big)}")
print(f"   the reverse: {sorted(big - base)}")
slow = {r for r in range(256) if settles(es[r], (61, 122, 244), 400)} - base
print(f"   do not settle within 20 at 61/122/244 but do within 400: {sorted(slow)}")
print("   worst settling time in ring-widths, by ring width, for rules whose time grows faster than the ring:")
for r in range(256):
    worst = []
    for w in (61, 122, 244, 488, 976):
        cells = es[r][str(w)]
        worst.append(None if any(c is None for c in cells) else max(c[0] + c[1] for c in cells) / w)
    known = [x for x in worst if x is not None]
    if len(known) >= 3 and known[-1] > 2.5 * known[0] and known[-1] > 3:
        print(f"     rule {r:>3}: " + "  ".join("  over cap" if x is None else f"{x:9.1f}" for x in worst))

print("\n5. The four-way split of the write-up's table under other thresholds (elementary)")
total = 256
show_split("default: rings 61/122/244, T=20, 100,000, 12 of 12", Counter(classify(es[r], er[r]) for r in range(256)), total)
for within in (5, 80, 400):
    show_split(f"T={within}", Counter(classify(es[r], er[r], within=within) for r in range(256)), total)
show_split("rings 488/976, T=20", Counter(classify(es[r], er[r], widths=(488, 976)) for r in range(256)), total)
for budget in (3_000, 10_000, 400_000):
    show_split(f"budget {budget:,}", Counter(classify(es[r], er[r], budget=budget) for r in range(256)), total)
show_split("at least 10 of 12 patches", Counter(classify(es[r], er[r], need=10) for r in range(256)), total)

print("\n6. What the patches turn into at step 1e18 (cells differing from the background), for rules that do not settle")
restless = [r for r in range(256) if classify(es[r], er[r]) == 1]
kinds = Counter()
detail = {}
for r in restless:
    counts = [c for e, cap, c in er[r]["patches"]]
    kind = "dies out (0 cells)" if max(counts) == 0 else "stays small (under 200 cells)" if max(counts) < 200 else "keeps growing"
    kinds[kind] += 1
    detail.setdefault(kind, []).append(r)
print(f"   restless but every patch passes: {len(restless)} rules: {dict(kinds)}")
for kind, rules in detail.items():
    print(f"     {kind}: {rules}")

# ---------------------------------------------------------------------------------------------
print("\n" + "=" * 100)
print("PATCH SIZE (5 random patches per size; entries to reach 1e18; 'over' = more than 400,000)")
ps = get("psize", "elem")
sizes = ("10", "20", "40", "80", "160", "320")
print("   rule   " + "  ".join(f"{'L=' + s:>24}" for s in sizes))
for r in sorted(ps):
    cells = []
    for s in sizes:
        row = ps[r][s]
        ok = [e for e in row if e is not None]
        passed = sum(1 for e in row if e is not None and e <= DEFAULT)
        cells.append(f"{passed}/5 pass, max {max(ok):>7,}" if len(ok) == 5 else f"{passed}/5 pass, {5 - len(ok)} over    ")
    print(f"   {r:>4}   " + "  ".join(f"{c:>24}" for c in cells))

# ---------------------------------------------------------------------------------------------
print("\n" + "=" * 100)
wr, ws = get("reuse", "wide"), get("settle", "wide")
rules = sorted(set(wr) & set(ws))
total = len(rules)
print(f"WIDER RULES: a fresh random sample of {total} (seed 777), not the write-up's sample")
if total:
    print("   write-up, its own sample of 300:                           settles 38%  every patch 12%  one cell only 16%  nothing 34%")
    show_split("default thresholds", Counter(classify(ws[r], wr[r]) for r in rules), total)
    for within in (5, 10, 40, 80):
        show_split(f"T={within}", Counter(classify(ws[r], wr[r], within=within) for r in rules), total)
    show_split("ring 488 only, T=20", Counter(classify(ws[r], wr[r], widths=(488,)) for r in rules), total)
    show_split("ring 61 only, T=20", Counter(classify(ws[r], wr[r], widths=(61,)) for r in rules), total)
    for budget in (3_000, 10_000, 30_000, 400_000):
        show_split(f"budget {budget:,}", Counter(classify(ws[r], wr[r], budget=budget) for r in rules), total)
    show_split("at least 10 of 12 patches", Counter(classify(ws[r], wr[r], need=10) for r in rules), total)
    show_split("at least 9 of 12 patches", Counter(classify(ws[r], wr[r], need=9) for r in rules), total)

    restless = [r for r in rules if classify(ws[r], wr[r]) == 1]
    kinds = Counter()
    for r in restless:
        counts = [c for e, cap, c in wr[r]["patches"]]
        kinds["dies out (0 cells)" if max(counts) == 0 else
              "stays small (under 200 cells)" if max(counts) < 200 else "keeps growing"] += 1
    print(f"   restless but every patch passes: {len(restless)} rules; at step 1e18 the patch: {dict(kinds)}")
    cellonly = [r for r in rules if classify(ws[r], wr[r]) == 2]
    kinds = Counter()
    for r in cellonly:
        c = wr[r]["cell"][1]
        kinds["dies out (0 cells)" if c == 0 else "stays small (under 200 cells)" if c < 200 else "keeps growing"] += 1
    print(f"   one cell only: {len(cellonly)} rules; at step 1e18 the single cell: {dict(kinds)}")
    allcell = [r for r in rules if cell_ok(wr[r], DEFAULT)]
    kinds = Counter()
    for r in allcell:
        c = wr[r]["cell"][1]
        kinds["dies out (0 cells)" if c == 0 else "stays small (under 200 cells)" if c < 200 else "keeps growing"] += 1
    print(f"   all rules passing from one cell: {len(allcell)}; at step 1e18: {dict(kinds)}")
    print(f"   one-cell route alone vs any route: {len(allcell)} vs {sum(classify(ws[r], wr[r]) != 3 for r in rules)}")
    settle_not_cell = [r for r in rules if classify(ws[r], wr[r]) == 0 and not cell_ok(wr[r], DEFAULT)]
    print(f"   settle on rings but fail from one cell: {len(settle_not_cell)}")

# elementary: same breakdown for the one-cell route
kinds = Counter()
for r in range(256):
    if cell_ok(er[r], DEFAULT):
        c = er[r]["cell"][1]
        kinds["dies out (0 cells)" if c == 0 else "stays small (under 200 cells)" if c < 200 else "keeps growing"] += 1
print(f"\nELEMENTARY, one-cell route: what the single cell has become at step 1e18: {dict(kinds)}")
