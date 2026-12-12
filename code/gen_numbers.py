"""Regenerate all paper numbers from analysis rows. Prints JSON to numbers.json and a readable dump."""
import json, collections, random, statistics as st
random.seed(1)
OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "invalid"]
VIEWS = {"V1": lambda o: o == "exact_root_cause", "V2": lambda o: o in ("exact_root_cause", "near_miss_pm1"),
         "V3": lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post"),
         "V4": lambda o: o in ("exact_root_cause", "other_annotated_pre", "other_annotated_post", "near_miss_pm1")}
def boot(d, n=4000):
    bs = sorted(st.mean(random.choices(d, k=len(d))) for _ in range(n)); return round(bs[int(.025 * n)], 2), round(bs[int(.975 * n)], 2)
def analyse(rows):
    tids = sorted({r["tid"] for r in rows}); k = len(rows) // len(tids) // 2; res = {"n_traj": len(tids), "runs": k, "outcomes": {}, "views": {}}
    for o in OUT:
        ta = {t: 0 for t in tids}; tb = {t: 0 for t in tids}; ca = cb = 0
        for r in rows:
            if r["outcome"] == o:
                if r["prot"] == "A": ta[r["tid"]] += 1 / k; ca += 1
                else: tb[r["tid"]] += 1 / k; cb += 1
        d = [ta[t] - tb[t] for t in tids]
        res["outcomes"][o] = {"A_n": ca, "B_n": cb, "A_pct": round(100 * ca / (k * len(tids))), "B_pct": round(100 * cb / (k * len(tids))),
                              "A_rate": round(st.mean(ta.values()), 2), "B_rate": round(st.mean(tb.values()), 2), "diff": round(st.mean(d), 2), "ci": boot(d) if (ca or cb) else None}
    per = {p: collections.defaultdict(list) for p in "AB"}
    for r in rows: per[r["prot"]][r["tid"]].append(r["outcome"])
    for v, rule in VIEWS.items():
        ra = {t: st.mean(rule(o) for o in per["A"][t]) for t in tids}; rb = {t: st.mean(rule(o) for o in per["B"][t]) for t in tids}
        d = [ra[t] - rb[t] for t in tids]; lo, hi = boot(d)
        res["views"][v] = {"A": round(st.mean(ra.values()), 2), "B": round(st.mean(rb.values()), 2), "diff": round(st.mean(d), 2), "ci": [lo, hi], "ranking": "A>B" if lo > 0 else "B>A" if hi < 0 else "none"}
    nm = collections.Counter((r["prot"], "+1" if r["dist"] > 0 else "-1") for r in rows if r["outcome"] == "near_miss_pm1")
    res["near_miss"] = {f"{p}{s}": nm[(p, s)] for p in "AB" for s in ("+1", "-1")}
    for p in "AB":
        d = [r["dist"] for r in rows if r["prot"] == p and r["dist"] is not None and r["outcome"] != "exact_root_cause"]
        res[f"dist_{p}"] = {"median": st.median(d), "later": sum(x > 0 for x in d), "earlier": sum(x < 0 for x in d)} if d else None
        errs = [r["outcome"] for r in rows if r["prot"] == p and r["outcome"] != "exact_root_cause"]; c = collections.Counter(errs)
        res[f"errcomp_{p}"] = {o: round(100 * c[o] / len(errs)) for o in OUT[1:] if c[o]}
        preds = collections.defaultdict(list)
        for r in rows:
            if r["prot"] == p: preds[r["tid"]].append(r["pred"])
        res[f"consistent_step_{p}"] = sum(len(set(v)) == 1 for v in preds.values()); res[f"consistent_class_{p}"] = sum(len(set(v)) == 1 for v in per[p].values())
        rv = collections.Counter(r["rv"] for r in rows if r["prot"] == p)
        ident = rv["consistent_correct"] + rv["dissociation_rc"] + rv["consistent_other"] + rv["mismatch_other"]
        res[f"rv_{p}"] = {"ident": ident, "rc": rv["consistent_correct"] + rv["dissociation_rc"], "diss": rv["dissociation_rc"],
                          "diss_traj": len({r["tid"] for r in rows if r["prot"] == p and r["rv"] == "dissociation_rc"}), "no_event": rv["no_event"], "ambiguous": rv["ambiguous"], "na": rv["n/a"]}
    return res
N = {}
for name, f in [("gpt-4.1-mini", "analysis_rows_judge1.json"), ("gpt-4o-mini", "analysis_rows_judge2.json"), ("gpt-4.1", "analysis_rows_judge3.json")]:
    N["agentrx_" + name] = analyse(json.load(open(f)))
for name in ["gpt-4.1-mini", "gpt-4o-mini"]:
    N["te_" + name] = analyse(json.load(open(f"te40_rows_{name}.json")))
json.dump(N, open("numbers.json", "w"), indent=1)
for k, v in N.items():
    print("\n####", k)
    for o, d in v["outcomes"].items():
        if d["A_n"] or d["B_n"]: print(f"  {o:22s} A {d['A_n']:3d} ({d['A_pct']:2d}%) B {d['B_n']:3d} ({d['B_pct']:2d}%)  diff {d['diff']:+.2f} {d['ci']}")
    for vv, d in v["views"].items(): print(f"  {vv}: A {d['A']:.2f} B {d['B']:.2f} diff {d['diff']:+.2f} {d['ci']} {d['ranking']}")
    print("  near-miss:", v["near_miss"], " dist A:", v["dist_A"], " dist B:", v["dist_B"])
    print("  errcomp A:", v["errcomp_A"], " B:", v["errcomp_B"])
    print("  consistency step A/B:", v["consistent_step_A"], v["consistent_step_B"], " class:", v["consistent_class_A"], v["consistent_class_B"])
    print("  rv A:", v["rv_A"], " rv B:", v["rv_B"])
