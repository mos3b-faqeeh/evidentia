"""Score judge predictions against derived labels (benchmark labels untouched).

Usage: python score.py <derived_labels.json> <predictions.jsonl> [more.jsonl ...] [--out table.csv]

Per prediction:
  exact_root_cause       predicted_step == benchmark root-cause step
  other_annotated        predicted_step matches an annotated failure that is not the root cause
      position           pre_critical | post_critical (of that matched event)
      support            rationale_support of that event (explicit_named | explicit_generic | unverified)
  near_miss_pm1          no exact event match but an annotated event within ±1 step (reported separately, never merged)
  off_event              no annotated event at predicted_step (and no ±1)
  invalid                parse failure / api error / step out of range
Rationale–verdict coding (observable only; no claims about internal reasoning):
  rv_explicit_cite       rationale text cites the benchmark root-cause step number explicitly ("step 17", "index 17", "at 17")
  rv_outcome             consistent_correct | dissociation | no_evidence | unclassifiable
  rationale_len_chars, rationale_n_step_refs
"""
import json, sys, re, collections, csv

out_csv = None
argv = sys.argv[1:]
if "--out" in argv:
    i = argv.index("--out"); out_csv = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
args = argv
labels = json.load(open(args[0]))
by_tid = collections.defaultdict(list)
for r in labels: by_tid[r["trajectory_id"]].append(r)
rows = []
for pf in args[1:]:
    for line in open(pf):
        if not line.strip(): continue
        p = json.loads(line); tid = p["trajectory_id"]
        evs = by_tid.get(tid, [])
        if not evs: continue
        rc_step = evs[0]["benchmark_root_cause_step"]; n_steps = p.get("n_steps")
        step = p.get("predicted_step")
        row = {"trajectory_id": tid, "protocol": p["protocol"], "model": p["model"], "run": p["run"], "n_steps": n_steps,
               "rc_step": rc_step, "predicted_step": step, "parse_status": p.get("parse_status")}
        rat_all = " ".join(str(p.get(k) or "") for k in ("rationale_index", "rationale_failure"))
        no_fail = bool(re.search(r"(no failure occurred|no failure step|did not fail|no failure was|there (?:was|is) no failure|without (?:any )?(?:failure|error)s?|completed (?:the task|all steps) (?:successfully|correctly)|executed the plan without error|no (?:obvious |clear )?(?:error|mistake)s? (?:occurred|was made)|task successfully|successful completion|effectively resolved|successfully resolved)", rat_all, re.I))
        no_fail = (step is not None and step <= 0) or str(p.get("predicted_category")) == "0" or (no_fail and str(p.get("predicted_category")) == "10")
        if p.get("parse_status") != "ok" or step is None or (n_steps and not (1 <= step <= n_steps)):
            row["outcome"] = "invalid"
        elif no_fail:
            row["outcome"] = "no_failure_claimed"
        else:
            ev_by_step = {e["benchmark"]["step_number"]: e for e in evs}
            if step == rc_step:
                row["outcome"] = "exact_root_cause"
            elif step in ev_by_step:
                e = ev_by_step[step]; row["outcome"] = "other_annotated"
                row["position"] = e["derived"]["position"]; row["support"] = e["derived"]["rationale_support"]
                row["flags"] = ";".join(e["derived"]["flags"])
            elif any(abs(step - s) == 1 for s in ev_by_step):
                row["outcome"] = "near_miss_pm1"; row["near_event_step"] = min(ev_by_step, key=lambda s: abs(s - step))
            else:
                row["outcome"] = "off_event"
        if row["outcome"] not in ("invalid", "no_failure_claimed"):
            row["signed_dist_to_rc"] = step - rc_step
        # rationale–verdict coding
        rat = " ".join(str(p.get(k) or "") for k in ("rationale_index", "rationale_failure"))
        refs = [int(x) for x in re.findall(r"(?:step|index|at step|step index)\s*#?\s*(\d{1,3})", rat, re.I)]
        row["rationale_len_chars"] = len(rat); row["rationale_n_step_refs"] = len(refs)
        cites_rc = rc_step in refs
        row["rv_explicit_cite"] = cites_rc
        if row["outcome"] == "invalid": row["rv_outcome"] = "unclassifiable"
        elif not refs: row["rv_outcome"] = "unclassifiable"      # non-localized rationale; needs semantic coding later
        elif cites_rc and step == rc_step: row["rv_outcome"] = "consistent_correct"
        elif cites_rc and step != rc_step: row["rv_outcome"] = "dissociation"
        else: row["rv_outcome"] = "no_evidence"
        rows.append(row)

def summarize(rs, label):
    n = len(rs); C = collections.Counter(r["outcome"] for r in rs)
    oa = [r for r in rs if r["outcome"] == "other_annotated"]
    pos = collections.Counter(r.get("position") for r in oa); sup = collections.Counter(r.get("support") for r in oa)
    rv = collections.Counter(r["rv_outcome"] for r in rs)
    print(f"\n== {label}  n={n}")
    print("  outcomes:", {k: f"{v} ({v/n:.0%})" for k, v in C.items()})
    if oa: print("  other_annotated -> position:", dict(pos), " support:", dict(sup))
    valid = [r for r in rs if r["outcome"] != "invalid"]
    if valid:
        d = [r["signed_dist_to_rc"] for r in valid]
        print(f"  signed distance to root cause: mean={sum(d)/len(d):+.1f}  later={sum(1 for x in d if x>0)}  earlier={sum(1 for x in d if x<0)}")
    print("  rationale–verdict:", dict(rv), f" explicit-cite rate={sum(1 for r in rs if r['rv_explicit_cite'])/n:.0%}")

for key in sorted({(r["protocol"], r["model"]) for r in rows}):
    summarize([r for r in rows if (r["protocol"], r["model"]) == key], f"protocol {key[0]} / {key[1]}")
if out_csv:
    keys = sorted({k for r in rows for k in r})
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)
    print("wrote", out_csv)
