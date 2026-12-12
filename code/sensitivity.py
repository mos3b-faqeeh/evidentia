"""Sensitivity of protocol conclusions to the scoring rule (no weighted composites).

Usage: python sensitivity.py <rows.json> [<rows.json> ...]   (each file = one judge's analysis rows, AgentRx)

Scoring views (each a binary success rule applied to every judgment):
  V1 exact            : predicted step == designated root-cause step
  V2 exact_or_pm1     : V1 or near-miss ±1 (the common 'tolerance' practice)
  V3 any_annotated    : V1 or any other annotated failure (pre or post)
  V4 annotated_or_pm1 : V3 or near-miss
  V5 not_off_event    : anything except off-event / no-failure / invalid  (= V4)
  Error-composition view: among non-exact judgments, share that is near-miss / other-annotated / off-event / no-failure.
For each view: per-protocol trajectory-level rate, paired A-B diff with trajectory bootstrap CI, and the sign of the
protocol ranking. Also: how much of each protocol's 'error rate' under V1 is reclassified by each richer view.
"""
import json, sys, random, statistics as st, collections

VIEWS = {
    "V1 exact root cause":        lambda o: o == "exact_root_cause",
    "V2 exact or near-miss ±1":   lambda o: o in ("exact_root_cause", "near_miss_pm1"),
    "V3 any annotated failure":   lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post"),
    "V4 annotated or near-miss":  lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post", "near_miss_pm1"),
}
random.seed(7)
def boot(diffs, n=4000):
    bs = sorted(st.mean(random.choices(diffs, k=len(diffs))) for _ in range(n)); return bs[int(0.025*n)], bs[int(0.975*n)]

for f in sys.argv[1:]:
    rows = json.load(open(f)); judge = f
    tids = sorted({r["tid"] for r in rows}); prots = sorted({r["prot"] for r in rows})
    per = {p: collections.defaultdict(list) for p in prots}
    for r in rows: per[r["prot"]][r["tid"]].append(r["outcome"])
    print(f"\n==================== {judge}  ({len(tids)} trajectories, {len(rows)//len(tids)//len(prots)} runs)")
    print(f"{'view':30s} {'A':>6} {'B':>6} {'A-B':>7} {'95% CI':>16}  ranking")
    signs = {}
    for name, rule in VIEWS.items():
        rate = {p: {t: sum(rule(o) for o in per[p][t]) / len(per[p][t]) for t in tids} for p in prots}
        diffs = [rate["A"][t] - rate["B"][t] for t in tids]; lo, hi = boot(diffs)
        rank = "A>B" if lo > 0 else "B>A" if hi < 0 else "tie (CI incl. 0)"
        signs[name] = rank
        print(f"{name:30s} {st.mean(rate['A'].values()):6.2f} {st.mean(rate['B'].values()):6.2f} {st.mean(diffs):+7.2f} [{lo:+.2f}, {hi:+.2f}]  {rank}")
    # error composition under V1
    print("\n  Composition of V1 errors (share of non-exact judgments):")
    comp_keys = ["near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "invalid"]
    for p in prots:
        errs = [o for t in tids for o in per[p][t] if o != "exact_root_cause"]; n = len(errs); c = collections.Counter(errs)
        print(f"    {p}: n_err={n:3d}  " + "  ".join(f"{k}={c[k]/n:.0%}" for k in comp_keys if c[k]))
    # 'recoverable' share: errors that land on or next to an annotated event vs. errors that don't
    print("  Share of V1 errors that are on/adjacent to an annotated failure (near-miss + other annotated):")
    for p in prots:
        errs = [o for t in tids for o in per[p][t] if o != "exact_root_cause"]; n = len(errs)
        near = sum(1 for o in errs if o in ("near_miss_pm1", "other_annotated_pre", "other_annotated_post"))
        print(f"    {p}: {near}/{n} = {near/n:.0%}")
    # per-trajectory: how many trajectories does each view flip from 'A better' to 'B better' or vice versa?
    print("  Trajectory-level ranking stability across views (A vs B per trajectory):")
    base = {t: (st.mean(VIEWS["V1 exact root cause"](o) for o in per["A"][t]) - st.mean(VIEWS["V1 exact root cause"](o) for o in per["B"][t])) for t in tids}
    for name, rule in list(VIEWS.items())[1:]:
        v = {t: (st.mean(rule(o) for o in per["A"][t]) - st.mean(rule(o) for o in per["B"][t])) for t in tids}
        flips = sum(1 for t in tids if (base[t] > 0 and v[t] < 0) or (base[t] < 0 and v[t] > 0))
        newly = sum(1 for t in tids if base[t] == 0 and v[t] != 0)
        print(f"    {name:30s} sign flips vs V1: {flips:2d}/{len(tids)}   ties under V1 that become differences: {newly:2d}")
    print("  Summary of protocol ranking by view:", signs)
