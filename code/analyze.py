"""Paired, trajectory-level analysis of judge predictions + blinded rationale coding.

Usage: python analyze.py <derived_labels.json> <coded.jsonl> <preds.jsonl>... [--boot 2000]

Experimental unit = trajectory. Runs are nested within trajectory; protocols are paired on trajectory.
Outputs: outcome distributions per protocol (over runs and per-trajectory majority), run-to-run consistency,
paired protocol differences with bootstrap CIs over trajectories, with/without near-miss, and the
rationale–verdict table with the conditional denominator (rationales that identify an event).
"""
import json, sys, collections, random, statistics as st

argv = sys.argv[1:]; boot = 2000
if "--boot" in argv: i = argv.index("--boot"); boot = int(argv[i+1]); argv = argv[:i] + argv[i+2:]
labels = json.load(open(argv[0])); coded_f = argv[1]; pred_files = argv[2:]
by = collections.defaultdict(list)
for r in labels: by[r["trajectory_id"]].append(r)

import re
def outcome(p, evs):
    rc = evs[0]["benchmark_root_cause_step"]; step = p.get("predicted_step"); n = p.get("n_steps")
    rat = " ".join(str(p.get(k) or "") for k in ("rationale_index", "rationale_failure"))
    nofail = bool(re.search(r"(no failure occurred|no failure step|did not fail|no failure was|there (?:was|is) no failure|without (?:any )?(?:failure|error)s?|completed (?:the task|all steps) (?:successfully|correctly)|executed the plan without error|no (?:obvious |clear )?(?:error|mistake)s? (?:occurred|was made)|task successfully|successful completion|effectively resolved|successfully resolved)", rat, re.I))
    nofail = (step is not None and step <= 0) or str(p.get("predicted_category")) == "0" or (nofail and str(p.get("predicted_category")) == "10")
    if p.get("parse_status") != "ok" or step is None: return "invalid", None
    if nofail or step <= 0: return "no_failure_claimed", None      # index -1/0 with "followed the plan" = false-success verdict
    if n and step > n: return "invalid", None
    steps = {e["benchmark"]["step_number"]: e for e in evs}
    if step == rc: return "exact_root_cause", 0
    if step in steps: return ("other_annotated_pre" if steps[step]["derived"]["position"] == "pre_critical" else "other_annotated_post"), step - rc
    if any(abs(step - s) == 1 for s in steps): return "near_miss_pm1", step - rc
    return "off_event", step - rc

rows = []
for f in pred_files:
    for l in open(f):
        if not l.strip(): continue
        p = json.loads(l); evs = by.get(p["trajectory_id"])
        if not evs: continue
        o, d = outcome(p, evs)
        rows.append({"tid": p["trajectory_id"], "prot": p["protocol"], "run": p["run"], "pred": p.get("predicted_step"), "rc": evs[0]["benchmark_root_cause_step"],
                     "outcome": o, "dist": d, "n_steps": p.get("n_steps"), "n_events": len(evs)})
coded = {}
for l in open(coded_f):
    c = json.loads(l)
    if c.get("coder_status") == "ok": coded[(c["trajectory_id"], c["protocol"], c["run"])] = c["coding"]
for r in rows:
    c = coded.get((r["tid"], r["prot"], r["run"]))
    if not c: r["rv"] = "uncoded"; continue
    sem = c.get("semantic_event_identification"); ident = c.get("identified_step")
    if r["outcome"] in ("invalid", "no_failure_claimed"): r["rv"] = "n/a"
    elif sem == "yes" and ident == r["rc"]: r["rv"] = "consistent_correct" if r["pred"] == r["rc"] else "dissociation_rc"
    elif sem == "yes": r["rv"] = "consistent_other" if ident == r["pred"] else "mismatch_other"
    elif sem == "ambiguous": r["rv"] = "ambiguous"
    else: r["rv"] = "no_event"
    r["rv_conf"] = c.get("confidence")

OUT = ["exact_root_cause", "other_annotated_pre", "other_annotated_post", "near_miss_pm1", "off_event", "no_failure_claimed", "invalid"]
prots = sorted({r["prot"] for r in rows}); tids = sorted({r["tid"] for r in rows})
def pct(x, n): return f"{x/n:.0%}" if n else "-"

print(f"trajectories={len(tids)} protocols={prots} rows={len(rows)}")
for P in prots:
    R = [r for r in rows if r["prot"] == P]; n = len(R); C = collections.Counter(r["outcome"] for r in R)
    print(f"\n=== Protocol {P}: {n} judgments ({n//len(tids)} runs x {len(tids)} traj)")
    print("  outcome over runs:   " + "  ".join(f"{o}={C[o]}({pct(C[o],n)})" for o in OUT if C[o]))
    # per-trajectory: root-cause hit rate across runs, majority outcome, consistency
    per = collections.defaultdict(list)
    for r in R: per[r["tid"]].append(r)
    rc_rate = [sum(1 for r in rr if r["outcome"] == "exact_root_cause") / len(rr) for rr in per.values()]
    consistent = sum(1 for rr in per.values() if len({r["pred"] for r in rr}) == 1)
    same_outcome = sum(1 for rr in per.values() if len({r["outcome"] for r in rr}) == 1)
    print(f"  per-trajectory root-cause rate: mean={st.mean(rc_rate):.2f}; traj with >=1 hit={sum(1 for x in rc_rate if x>0)}/{len(tids)}; all-runs hit={sum(1 for x in rc_rate if x==1)}")
    print(f"  run-to-run: identical step in all runs={consistent}/{len(tids)}; identical outcome class={same_outcome}/{len(tids)}")
    d = [r["dist"] for r in R if r["dist"] is not None and r["outcome"] != "exact_root_cause"]
    if d: print(f"  misses' signed distance to root cause: median={st.median(d):+.0f} later={sum(1 for x in d if x>0)} earlier={sum(1 for x in d if x<0)}")
    rv = collections.Counter(r["rv"] for r in R)
    ident_n = rv["consistent_correct"] + rv["dissociation_rc"] + rv["consistent_other"] + rv["mismatch_other"]
    print(f"  rationale coding: {dict(rv)}")
    if ident_n:
        rc_id = rv["consistent_correct"] + rv["dissociation_rc"]
        print(f"  rationales identifying an event: {ident_n}/{n} ({pct(ident_n,n)}); of those identifying the ROOT CAUSE: {rc_id} ({pct(rc_id,ident_n)}); "
              f"of those, final step differs (dissociation): {rv['dissociation_rc']} ({pct(rv['dissociation_rc'],rc_id)})")

# paired protocol comparison with trajectory bootstrap
if len(prots) == 2:
    A, B = prots
    def traj_metric(P, key):
        per = collections.defaultdict(list)
        for r in rows:
            if r["prot"] == P: per[r["tid"]].append(r)
        return {t: sum(1 for r in rr if key(r)) / len(rr) for t, rr in per.items()}
    metrics = {"exact root cause": lambda r: r["outcome"] == "exact_root_cause",
               "root cause or near-miss": lambda r: r["outcome"] in ("exact_root_cause", "near_miss_pm1"),
               "any annotated failure (incl. rc)": lambda r: r["outcome"] in ("exact_root_cause", "other_annotated_pre", "other_annotated_post"),
               "off-event": lambda r: r["outcome"] == "off_event",
               "post-critical selection": lambda r: r["outcome"] == "other_annotated_post",
               "pre-critical selection": lambda r: r["outcome"] == "other_annotated_pre"}
    print(f"\n=== Paired comparison A - B over {len(tids)} trajectories (bootstrap {boot}, 95% CI)")
    random.seed(1)
    for name, key in metrics.items():
        ma, mb = traj_metric(A, key), traj_metric(B, key)
        diffs = [ma[t] - mb[t] for t in tids]
        bs = []
        for _ in range(boot):
            s = [diffs[random.randrange(len(diffs))] for _ in diffs]; bs.append(sum(s) / len(s))
        bs.sort(); lo, hi = bs[int(0.025 * boot)], bs[int(0.975 * boot)]
        print(f"  {name:34s} A={st.mean(ma.values()):.2f}  B={st.mean(mb.values()):.2f}  diff={st.mean(diffs):+.2f}  CI[{lo:+.2f},{hi:+.2f}]")
json.dump(rows, open("analysis_rows.json", "w"), indent=0)
print("\nrows saved to analysis_rows.json")
