"""Rationale specificity vs verdict correctness. Unit = judgment. Specific = consensus semantic_event_identification == 'yes'.
Correct = exact_root_cause. Paired bootstrap over judgments for the accuracy difference; AUROC of 'not specific' for 'wrong'.
Label-free comparators: self-consistency across runs, rationale length, cites any step number."""
import json, re, random, statistics as st, collections, sys
random.seed(3)
J = [("gpt-4.1-mini", "judge1", "preds44_A.jsonl", "preds44_B.jsonl"), ("gpt-4o-mini", "judge2", "preds44_A_4omini.jsonl", "preds44_B_4omini.jsonl"), ("gpt-4.1", "judge3", "preds44_A_gpt41.jsonl", "preds44_B_gpt41.jsonl")]
def auroc(score, wrong):
    pos = [s for s, w in zip(score, wrong) if w]; neg = [s for s, w in zip(score, wrong) if not w]
    if not pos or not neg: return float("nan")
    return sum((1 if p > n else 0.5 if p == n else 0) for p in pos for n in neg) / (len(pos) * len(neg))
def boot_diff(cs, cn, n=4000):
    out = []
    for _ in range(n):
        a = random.choices(cs, k=len(cs)); b = random.choices(cn, k=len(cn)); out.append(st.mean(a) - st.mean(b))
    out.sort(); return out[int(.025 * n)], out[int(.975 * n)]
rows_out = []
print(f"{'judge':12s} {'prot':4s} {'n_spec':>6} {'acc_spec':>8} {'n_other':>7} {'acc_other':>9} {'diff':>6} {'95% CI':>16} {'AUROC_spec':>10} {'AUROC_selfcons':>14} {'AUROC_len':>9} {'AUROC_cites':>11}")
for M, tag, fa, fb in J:
    rows = json.load(open(f"analysis_rows_{tag}.json"))
    cons = {(c["trajectory_id"], c["protocol"], c["run"]): c["coding"] for c in map(json.loads, open(f"consensus_{tag}.jsonl"))}
    preds = {}
    for f in (fa, fb):
        for p in map(json.loads, open(f)): preds[(p["trajectory_id"], p["protocol"], p["run"])] = p
    for prot in "AB":
        R = [r for r in rows if r["prot"] == prot]
        spec = [cons[(r["tid"], prot, r["run"])].get("semantic_event_identification") == "yes" for r in R]
        corr = [r["outcome"] == "exact_root_cause" for r in R]
        cs = [c for c, s in zip(corr, spec) if s]; cn = [c for c, s in zip(corr, spec) if not s]
        d = st.mean(cs) - st.mean(cn) if cs and cn else float("nan"); lo, hi = boot_diff(cs, cn) if cs and cn else (float("nan"),) * 2
        wrong = [not c for c in corr]
        a_spec = auroc([0 if s else 1 for s in spec], wrong)
        # self-consistency: number of runs (of 3) that agree with this run's prediction, as a confidence; low agreement -> wrong
        byt = collections.defaultdict(list)
        for r in R: byt[r["tid"]].append(r["pred"])
        sc = [-(sum(1 for q in byt[r["tid"]] if q == r["pred"])) for r in R]
        a_sc = auroc(sc, wrong)
        rat = [str(preds[(r["tid"], prot, r["run"])].get("rationale_index") or "") + " " + str(preds[(r["tid"], prot, r["run"])].get("rationale_failure") or "") for r in R]
        a_len = auroc([-len(t) for t in rat], wrong)
        a_cite = auroc([0 if re.search(r"\bstep\s*#?\s*\d+|\bindex\s*\d+", t, re.I) else 1 for t in rat], wrong)
        print(f"{M:12s} {prot:4s} {len(cs):6d} {st.mean(cs) if cs else float('nan'):8.2f} {len(cn):7d} {st.mean(cn):9.2f} {d:+6.2f} [{lo:+.2f}, {hi:+.2f}] {a_spec:10.2f} {a_sc:14.2f} {a_len:9.2f} {a_cite:11.2f}")
        rows_out.append({"judge": M, "protocol": prot, "n_specific": len(cs), "acc_specific": round(st.mean(cs), 3) if cs else None, "n_other": len(cn), "acc_other": round(st.mean(cn), 3), "diff": round(d, 3), "ci": [round(lo, 3), round(hi, 3)], "auroc_specificity": round(a_spec, 3), "auroc_self_consistency": round(a_sc, 3), "auroc_length": round(a_len, 3), "auroc_cites_step": round(a_cite, 3), "share_specific": round(len(cs) / len(R), 3)})
json.dump(rows_out, open("specificity_results.json", "w"), indent=1)
