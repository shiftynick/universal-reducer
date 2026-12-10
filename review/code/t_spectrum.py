"""The stored spectrum measurements (read only), re-summarised independently
of spectrum.py's own summary code, and probed for series that the summary
calls "grows only with the number of digits of n" but that do not.
Run: python3 -B t_spectrum.py
"""
import json
import math

ROOT = "/home/shifty/Work/universal-reducer/"


def slope(points):
    mk = sum(k for k, _ in points) / len(points)
    me = sum(e for _, e in points) / len(points)
    return sum((k - mk) * (e - me) for k, e in points) / sum((k - mk) ** 2 for k, _ in points)


def fitted(filled, tail=6):
    pts = [(k, math.log2(max(e, 1))) for k, e in enumerate(filled) if e is not None][-tail:]
    return slope(pts) if len(pts) >= 3 else None


def regime(filled):
    if filled[-1] is not None:
        return "digits"
    p = fitted(filled)
    if p is None:
        return "baseline"
    return "digits" if p < 0.2 else "between" if p < 1 else "baseline"


def totalistic(code):
    return sum(((code >> bin(i).count("1")) & 1) << i for i in range(32))


order = ("digits", "between", "baseline")
for name in ("spectrum_elementary.json", "spectrum_wider.json"):
    rec = json.load(open(ROOT + name))
    filled = rec["filled"]
    tot = {str(totalistic(c)) for c in range(64)}
    groups = ({"elementary": list(filled)} if rec["radius"] == 1 else
              {"totalistic": [r for r in filled if r in tot], "random": [r for r in filled if r not in tot]})
    for group, rules in groups.items():
        worst = [max((regime(s) for s in filled[r][1:]), key=order.index) for r in rules]
        print(f"{group}: {len(rules)} rules; worst of the patches:", {o: worst.count(o) for o in order})
        # 1. completed jumps to 2^60: is the growth really a fixed amount per doubling?
        finished = [(r, i, s) for r in rules for i, s in enumerate(filled[r]) if s[-1] is not None]
        odd = []
        for r, i, s in finished:
            late = s[59] - s[49]      # entries added over the last ten doublings
            early = s[39] - s[29]     # ... and over ten doublings earlier
            if late > 1.5 * early + 50:
                odd.append((int(r), i, s[29], s[39], s[49], s[59], round(fitted(s), 3)))
        print(f"   series that finished 2^60: {len(finished)}; of those, adding clearly more per doubling late than early: {len(odd)}")
        for o in odd[:12]:
            print("      rule, start, entries at 2^30, 2^40, 2^50, 2^60, fitted power:", o)
        # 2. "digits" by the fit although the cap stopped them
        capped_flat = [(int(r), i, len(s) - 1, round(fitted(s), 3)) for r in rules for i, s in enumerate(filled[r])
                       if s[-1] is None and regime(s) == "digits"]
        print(f"   series stopped by the cap yet called 'digits': {len(capped_flat)}", capped_flat[:8])
        # 3. baseline: powers and where they stopped
        base = [(fitted(s), len(s) - 1, int(r), i) for r in rules for i, s in enumerate(filled[r]) if regime(s) == "baseline"]
        powers = sorted(p for p, *_ in base)
        if powers:
            q = lambda f: powers[int(f * (len(powers) - 1))]
            stops = sorted(k for _, k, *_ in base)
            print(f"   baseline series: {len(base)}; fitted powers min {powers[0]:.2f}, 5% {q(.05):.2f}, median {q(.5):.2f}, "
                  f"95% {q(.95):.2f}, max {powers[-1]:.2f}; last finished jump from 2^{stops[0]} to 2^{stops[-1]} steps")
            print("   baseline series with the lowest powers:", [(r, i, f"{p:.2f}", f"2^{k}") for p, k, r, i in sorted(base)[:5]])
        # how sensitive is the three-way split to the 0.2 and 1.0 lines?
        near = [(int(r), i, round(fitted(s), 2)) for r in rules for i, s in enumerate(filled[r])
                if s[-1] is None and fitted(s) is not None and (0.1 < fitted(s) < 0.3 or 0.9 < fitted(s) < 1.15)]
        print(f"   capped series with a fitted power near a dividing line (0.1-0.3 or 0.9-1.15): {len(near)}", near[:10])
    if rec["radius"] == 1:
        for i, label in enumerate(["one cell", "patch 1", "patch 2", "patch 3"]):
            a, b = filled["30"][i], filled["45"][i]
            common = [k for k in range(min(len(a), len(b))) if a[k] is not None and b[k] is not None]
            k = common[-1]
            print(f"rule 30 vs rule 45, {label}: at 2^{k + 1} steps {a[k]:,} vs {b[k]:,} entries "
                  f"({100 * abs(a[k] - b[k]) / max(a[k], b[k]):.0f}% apart); largest gap over 2^8..2^{k + 1}: "
                  f"{max(100 * abs(a[j] - b[j]) / max(a[j], b[j]) for j in common if j >= 7):.0f}%")
