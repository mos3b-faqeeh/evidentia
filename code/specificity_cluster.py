"""Trajectory-level (cluster) bootstrap for the AgentRx specificity analyses: resample trajectories with replacement,
keep all runs of each sampled trajectory. Reports accuracy difference and AUROC with 95% intervals, both codings."""
import json, random, statistics as st, collections
random.seed(17); NB = 4000
def auroc(score, wrong):
    pos = [s for s, w in zip(score, wrong) if w]; neg = [s for s, w in zip(score, wrong) if not w]
    if not pos or not neg: return None
    return sum((1 if p > n else 0.5 if p == n else 0) for p in pos for n in neg) / (len(pos) * len(neg))
lf1 = {(r["trajectory_id"], r["protocol"], r["run"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("lf_spec_c1_gpt41.jsonl"))}
lf2 = {(r["trajectory_id"], r["protocol"], r["run"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("lf_spec_c2_gpt4o.jsonl"))}
J = [("gpt-4.1-mini", "judge1"), ("gpt-4o-mini", "judge2"), ("gpt-4.1", "judge3")]
out = []
for M, tag in J:
    rows = json.load(open(f"analysis_rows_{tag}.json"))
    cons = {(c["trajectory_id"], c["protocol"], c["run"]): c["coding"] for c in map(json.loads, open(f"consensus_{tag}.jsonl"))}
    for prot in "AB":
        R = [r for r in rows if r["prot"] == prot]
        for coding in ("annotation_aware", "label_free"):
            items = collections.defaultdict(list)
            for r in R:
                if coding == "annotation_aware": s = cons[(r["tid"], prot, r["run"])].get("semantic_event_identification") == "yes"
                else: s = lf1[(r["tid"], prot, r["run"], M)] == "yes" and lf2[(r["tid"], prot, r["run"], M)] == "yes"
                items[r["tid"]].append((s, r["outcome"] == "exact_root_cause"))
            tids = sorted(items)
            def stats(sample):
                flat = [x for t in sample for x in items[t]]
                cs = [c for s, c in flat if s]; cn = [c for s, c in flat if not s]
                d = (st.mean(cs) - st.mean(cn)) if cs and cn else None
                a = auroc([0 if s else 1 for s, c in flat], [not c for s, c in flat])
                return d, a, len(cs), len(cn), (st.mean(cs) if cs else None), (st.mean(cn) if cn else None)
            d0, a0, ns, nn, accs, accn = stats(tids)
            ds, as_ = [], []
            for _ in range(NB):
                d, a, *_ = stats(random.choices(tids, k=len(tids)))
                if d is not None: ds.append(d)
                if a is not None: as_.append(a)
            ds.sort(); as_.sort()
            q = lambda v: (round(v[int(.025 * len(v))], 2), round(v[int(.975 * len(v)) - 1], 2)) if v else (None, None)
            n_spec_traj = sum(1 for t in tids if any(s for s, c in items[t]))
            out.append({"judge": M, "protocol": prot, "coding": coding, "n_specific": ns, "acc_specific": round(accs, 2) if accs is not None else None, "n_other": nn, "acc_other": round(accn, 2),
                        "diff": round(d0, 2) if d0 is not None else None, "diff_ci_cluster": q(ds), "auroc": round(a0, 2) if a0 else None, "auroc_ci_cluster": q(as_), "trajectories_with_a_specific_judgment": n_spec_traj})
            o = out[-1]
            print(f"{M:12s} {prot} {coding:16s} spec {ns:3d} ({n_spec_traj:2d} traj) {o['acc_specific']}  other {nn:3d} {o['acc_other']}  diff {o['diff']:+.2f} {o['diff_ci_cluster']}  AUROC {o['auroc']} {o['auroc_ci_cluster']}" if o['diff'] is not None else f"{M} {prot} {coding} n/a")
json.dump(out, open("specificity_cluster_results.json", "w"), indent=1)
