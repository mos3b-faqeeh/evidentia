"""TRAIL results: Evidentia diagnosis of four judges under two protocols, plus the pre-specified sensitivity rule
(root cause = earliest error of any impact), the four no-error control traces, and breakdowns by split and category.

Usage: python trail_analysis.py <repo root> <predictions dir>   (writes trail_results.json and trail_rows_<judge>.json)
"""
import json, os, sys, collections, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidentia.core import index_labels, profile_rows, TrajBoot, per_traj_rate, OUTCOMES
from evidentia import detectors
from evidentia.report import diagnose

root, pdir = sys.argv[1], sys.argv[2]
labels = json.load(open(os.path.join(root, "data", "trail_derived_labels.json")))
controls = {c["trajectory_id"] for c in json.load(open(os.path.join(root, "data", "trail_controls.json")))}
JUDGES = [("GPT-4.1-mini", "gpt-4.1-mini"), ("GPT-4o-mini", "gpt-4o-mini"), ("GPT-4.1", "gpt-4.1"), ("Gemini 3.8 Flash", "gemini")]

def verdicts(key, P):
    return [json.loads(l) for l in open(os.path.join(pdir, f"trail_{P}_{key}.jsonl")) if l.strip()]

# sensitivity labels: root cause = earliest annotated error of any impact
sens = copy.deepcopy(labels); first = {}
for r in sens: first[r["trajectory_id"]] = r["root_cause_step_any_impact"]
for r in sens:
    rc = first[r["trajectory_id"]]; s = r["benchmark"]["step_number"]; r["benchmark_root_cause_step"] = rc
    r["derived"]["position"] = "root_cause" if s == rc else ("pre_critical" if s < rc else "post_critical")

out = {"judges": {}, "pairs": {}, "sensitivity_exact": {}, "controls": {}, "by_split": {}, "by_category": {}}
L = index_labels(labels); LS = index_labels(sens)
cat_of = {}
for r in labels:
    if r["derived"]["position"] == "root_cause": cat_of[r["trajectory_id"]] = r["benchmark"]["failure_category"].split("; ")[0]
for name, key in JUDGES:
    configs = [(f"{name}:{P}", verdicts(key, P)) for P in "AB"]
    res, rows_of = diagnose(labels, configs)
    out["judges"][name] = res["configs"]; out["pairs"][name] = res["pairs"][0]["findings"]
    json.dump({k: v for k, v in rows_of.items()}, open(f"trail_rows_{key}.json", "w"))
    tids = sorted({r["tid"] for rr in rows_of.values() for r in rr}); tb = TrajBoot(tids, 4000, seed=3)
    _, shifts = detectors.paired(rows_of[f"{name}:A"], rows_of[f"{name}:B"], tb=tb)
    out["judges"][name]["paired_B_minus_A"] = {o: [round(x, 3) for x in v] for o, v in shifts.items()}
    for P in "AB":
        rs = profile_rows(dict(configs)[f"{name}:{P}"], LS)
        out["sensitivity_exact"].setdefault(name, {})[P] = round(sum(r["outcome"] == "exact_root_cause" for r in rs) / len(rs), 3)
        cv = [v for v in dict(configs)[f"{name}:{P}"] if v["trajectory_id"] in controls]
        nofail = sum((v.get("predicted_step") is not None and v["predicted_step"] <= 0) or str(v.get("predicted_category")) == "0" for v in cv if v.get("parse_status") == "ok")
        out["controls"].setdefault(name, {})[P] = f"{nofail}/{len(cv)} said no failure"
        R = rows_of[f"{name}:{P}"]
        for sp in ("gaia", "swe"):
            s = [r for r in R if r["tid"].startswith(f"trail_{sp}")]
            out["by_split"].setdefault(name, {}).setdefault(P, {})[sp] = {"n": len(s), "exact": round(sum(r["outcome"] == "exact_root_cause" for r in s) / len(s), 3)}
        g = collections.defaultdict(list)
        for r in R: g[cat_of[r["tid"]]].append(r["outcome"] == "exact_root_cause")
        out["by_category"].setdefault(name, {})[P] = {c: [len(v), round(sum(v) / len(v), 3)] for c, v in g.items()}
json.dump(out, open("trail_results.json", "w"), indent=1)
for name, _ in JUDGES:
    for P in "AB":
        c = out["judges"][name][f"{name}:{P}"]
        print(f"{name:18s} {P} exact={c['exact_accuracy']:.2f} sens={out['sensitivity_exact'][name][P]:.2f} " + " ".join(f"{k}={v:.2f}" for k, v in c["profile"].items()))
        print("     flags:", [f["detector"] for f in c["findings"] if f["flagged"]], "| controls:", out["controls"][name][P])
    print("   pair:", [(f["detector"], f["explanation"]) for f in out["pairs"][name] if f["flagged"]])
    print("   B-A:", {k: v for k, v in out["judges"][name]["paired_B_minus_A"].items() if k in ("exact_root_cause", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed")})
