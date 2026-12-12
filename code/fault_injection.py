"""RQ1: does Evidentia find judge faults that exact-step accuracy cannot see?

Synthetic judges are built on the real labels of the four benchmarks. Within one replicate, every judge localizes the
designated root cause on exactly the same trajectories (25% of them), so every judge has exactly the same exact-step
accuracy. The judges differ only in where their misses go:
  control         every miss is a uniformly random wrong step
  false_success   a share s of misses become 'no failure' verdicts                     (expected detector D1)
  late            a share s of misses become a random step after the root cause         (D2)
  early           a share s of misses become a random step before the root cause        (D3)
  drift           a share s of misses become a random unannotated, non-adjacent step    (D4)
  format          a share s of misses become unparseable output                         (D5)
with s in {0.10, 0.25, 0.50} and 20 replicates per benchmark. Detector thresholds are the fixed defaults.
Outputs fault_injection_results.json (per-detector recall by fault strength and benchmark, false-positive rates, and
the accuracy-based baselines) and fault_injection_judges.json (one row per synthetic judge).

Usage: python fault_injection.py <repo root>
"""
import json, os, sys, random, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidentia.core import index_labels, profile_rows, TrajBoot
from evidentia import detectors

root = sys.argv[1] if len(sys.argv) > 1 else "."
def J(*p): return json.load(open(os.path.join(root, *p)))
def nsteps_from(*files):
    n = {}
    for f in files:
        for l in open(os.path.join(root, f)):
            if l.strip():
                p = json.loads(l)
                if p.get("n_steps"): n[p["trajectory_id"]] = p["n_steps"]
    return n

ids44 = set(J("data", "ids44.json"))
BENCH = {
    "AgentRx": ([r for r in J("data", "agentrx_derived_labels", "magentic_derived_labels.json") if r["trajectory_id"] in ids44],
                nsteps_from("results/predictions/preds44_A.jsonl")),
    "TraceElephant": (J("data", "te40_derived_labels.json"), nsteps_from("results/predictions/te40_A_gpt-4.1-mini.jsonl")),
    "Who&When": (J("data", "ww184_derived_labels.json"), nsteps_from("results/predictions/whowhen184/ww184_A_gpt-4.1-mini.jsonl")),
    "TRAIL": (J("data", "trail_derived_labels.json"), {m["trajectory_id"]: m["n_steps"] for m in J("data", "trail_manifest.json")}),
}
FAULTS = ["false_success", "late", "early", "drift", "format"]
EXPECT = {"false_success": "D1 false_success", "late": "D2 late_bias", "early": "D3 early_bias", "drift": "D4 drift", "format": "D5 format_failure"}
STRENGTHS = [0.10, 0.25, 0.50]; REPS = 20; P_EXACT = 0.25
SINGLE = list(EXPECT.values())

def synth(L, nst, hits, fault, s, rng):
    out = []
    for t, evs in L.items():
        n = nst[t]; rc = evs[0]["benchmark_root_cause_step"]; ann = {e["benchmark"]["step_number"] for e in evs}
        v = {"trajectory_id": t, "protocol": "A", "run": 1, "n_steps": n, "parse_status": "ok"}
        if t in hits: v["predicted_step"] = rc; out.append(v); continue
        wrong = [x for x in range(1, n + 1) if x != rc]
        step = rng.choice(wrong)
        if fault != "control" and rng.random() < s:
            if fault == "false_success": v["verdict"] = "no_failure"; step = 0
            elif fault == "format": v["parse_status"] = "bad_json"; step = None
            else:
                pool = {"late": [x for x in wrong if x > rc], "early": [x for x in wrong if x < rc],
                        "drift": [x for x in wrong if x not in ann and all(abs(x - a) != 1 for a in ann)]}[fault]
                if pool: step = rng.choice(pool)
        v["predicted_step"] = step; out.append(v)
    return out

judges = []; pair_rows = []
for bname, (labels, nst) in BENCH.items():
    L = {t: e for t, e in index_labels(labels).items() if t in nst and nst[t] >= 2}
    tids = sorted(L); tb = TrajBoot(tids, 2000, seed=11)
    for rep in range(REPS):
        rng = random.Random(1000 * rep + len(bname))
        hits = set(rng.sample(tids, round(P_EXACT * len(tids))))
        ctrl_rows = profile_rows(synth(L, nst, hits, "control", 0, random.Random(rep)), L)
        configs = [("control", 0.0)] + [(f, s) for f in FAULTS for s in STRENGTHS]
        for fault, s in configs:
            rows = ctrl_rows if fault == "control" else profile_rows(synth(L, nst, hits, fault, s, random.Random(rep * 97 + int(s * 100) + FAULTS.index(fault))), L)
            f = {x["detector"]: x["flagged"] for x in detectors.single(rows, L, tb=tb)}
            n = len(rows); c = collections.Counter(r["outcome"] for r in rows)
            judges.append({"benchmark": bname, "rep": rep, "fault": fault, "strength": s, "flags": f,
                           "exact": c["exact_root_cause"] / n,
                           "exact_or_pm1": (c["exact_root_cause"] + c["near_miss_pm1"]) / n,
                           "any_annotated": (c["exact_root_cause"] + c["other_annotated_pre"] + c["other_annotated_post"]) / n})
            if fault != "control":
                pf, _ = detectors.paired(ctrl_rows, rows, tb=tb)
                pair_rows.append({"benchmark": bname, "rep": rep, "fault": fault, "strength": s, **{x["detector"]: x["flagged"] for x in pf}})
    print(bname, "done", flush=True)

def rate(xs): return round(sum(xs) / len(xs), 3) if xs else None
res = {"design": {"p_exact": P_EXACT, "strengths": STRENGTHS, "replicates": REPS, "benchmarks": {b: len([t for t in index_labels(l) if t in n]) for b, (l, n) in BENCH.items()}},
       "exact_accuracy_spread_within_replicate": max(max(j["exact"] for j in judges if j["benchmark"] == b and j["rep"] == r) - min(j["exact"] for j in judges if j["benchmark"] == b and j["rep"] == r)
                                                     for b in BENCH for r in range(REPS)),
       "recall": {}, "false_positive_rate": {}, "precision": {}, "paired": {}, "accuracy_baselines": {}}
for fault in FAULTS:
    det = EXPECT[fault]
    res["recall"][fault] = {str(s): {b: rate([j["flags"][det] for j in judges if j["fault"] == fault and j["strength"] == s and j["benchmark"] == b]) for b in BENCH} for s in STRENGTHS}
    res["recall"][fault]["all"] = rate([j["flags"][det] for j in judges if j["fault"] == fault])
for det in SINGLE:
    neg = [j for j in judges if EXPECT.get(j["fault"]) != det]
    res["false_positive_rate"][det] = {"controls": rate([j["flags"][det] for j in judges if j["fault"] == "control"]),
                                       "all_other_judges": rate([j["flags"][det] for j in neg])}
    tp = sum(j["flags"][det] for j in judges if EXPECT.get(j["fault"]) == det); fp = sum(j["flags"][det] for j in neg)
    res["precision"][det] = round(tp / (tp + fp), 3) if tp + fp else None
for d in ("P1 profile_shift", "P2 hidden_by_accuracy"):
    res["paired"][d] = {str(s): rate([p[d] for p in pair_rows if p["strength"] == s]) for s in STRENGTHS}
for m in ("exact", "exact_or_pm1", "any_annotated"):
    res["accuracy_baselines"][m] = {f: round(sum(j[m] for j in judges if j["fault"] == f) / len([j for j in judges if j["fault"] == f]), 3) for f in ["control"] + FAULTS}
json.dump(res, open("fault_injection_results.json", "w"), indent=1); json.dump(judges, open("fault_injection_judges.json", "w"))
print(json.dumps(res, indent=1))
