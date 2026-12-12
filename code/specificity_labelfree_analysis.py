"""Label-free specificity (coder saw rationale text only) vs verdict correctness, with agreement between the two coders.
Consensus rule as in the paper: 'yes' only when both coders say yes; 'no' only when both say no; otherwise ambiguous."""
import json, random, statistics as st, collections, re
random.seed(3)
c1 = {(r["trajectory_id"], r["protocol"], r["run"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("lf_spec_c1_gpt41.jsonl"))}
c2 = {(r["trajectory_id"], r["protocol"], r["run"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("lf_spec_c2_gpt4o.jsonl"))}
keys = sorted(c1)
# kappa (3-class) and binary (yes vs not)
def kappa(a, b, cats):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((sum(x == c for x in a) / n) * (sum(y == c for y in b) / n) for c in cats); return (po - pe) / (1 - pe)
A = [c1[k] for k in keys]; B = [c2[k] for k in keys]
print("label-free coders: 3-class agreement %.2f kappa %.2f; binary(yes vs not) agreement %.2f kappa %.2f" % (sum(x == y for x, y in zip(A, B)) / len(A), kappa(A, B, ["yes", "ambiguous", "no"]), sum((x == "yes") == (y == "yes") for x, y in zip(A, B)) / len(A), kappa([x == "yes" for x in A], [y == "yes" for y in B], [True, False])))
print("coder1 dist", collections.Counter(A), "coder2 dist", collections.Counter(B))
cons = {k: ("yes" if c1[k] == "yes" and c2[k] == "yes" else "no" if c1[k] == "no" and c2[k] == "no" else "ambiguous") for k in keys}
json.dump([{"trajectory_id": k[0], "protocol": k[1], "run": k[2], "judge_model": k[3], "coder1": c1[k], "coder2": c2[k], "consensus": cons[k]} for k in keys], open("lf_spec_consensus.json", "w"), indent=0)
def auroc(score, wrong):
    pos = [s for s, w in zip(score, wrong) if w]; neg = [s for s, w in zip(score, wrong) if not w]
    return sum((1 if p > n else 0.5 if p == n else 0) for p in pos for n in neg) / (len(pos) * len(neg)) if pos and neg else float("nan")
def boot_diff(cs, cn, n=4000):
    out = sorted(st.mean(random.choices(cs, k=len(cs))) - st.mean(random.choices(cn, k=len(cn))) for _ in range(n)); return out[int(.025 * n)], out[int(.975 * n)]
J = [("gpt-4.1-mini", "judge1"), ("gpt-4o-mini", "judge2"), ("gpt-4.1", "judge3")]
res = []
print(f"\n{'judge':12s} {'prot':4s} {'n_yes':>5} {'acc_yes':>7} {'n_not':>5} {'acc_not':>7} {'diff':>6} {'95% CI':>16} {'AUROC(cons)':>11} {'AUROC(c1)':>9} {'AUROC(c2)':>9} {'AUROC(annot-aware)':>18}")
aa = {(r["judge"], r["protocol"]): r for r in json.load(open("specificity_results.json"))}
for M, tag in J:
    rows = json.load(open(f"analysis_rows_{tag}.json"))
    for prot in "AB":
        R = [r for r in rows if r["prot"] == prot]; corr = [r["outcome"] == "exact_root_cause" for r in R]; wrong = [not c for c in corr]
        s_cons = [cons[(r["tid"], prot, r["run"], M)] == "yes" for r in R]
        s1 = [c1[(r["tid"], prot, r["run"], M)] == "yes" for r in R]; s2 = [c2[(r["tid"], prot, r["run"], M)] == "yes" for r in R]
        cs = [c for c, s in zip(corr, s_cons) if s]; cn = [c for c, s in zip(corr, s_cons) if not s]
        d = st.mean(cs) - st.mean(cn) if cs and cn else float("nan"); lo, hi = boot_diff(cs, cn) if cs and cn else (float("nan"),) * 2
        # graded score: 0 both yes, 1 one yes, 2 ambiguous, 3 no -> higher = less specific
        sc = {"yes": 0, "ambiguous": 1, "no": 2}
        graded = [sc.get(c1[(r["tid"], prot, r["run"], M)], 1) + sc.get(c2[(r["tid"], prot, r["run"], M)], 1) for r in R]
        a = auroc(graded, wrong)
        print(f"{M:12s} {prot:4s} {len(cs):5d} {st.mean(cs) if cs else float('nan'):7.2f} {len(cn):5d} {st.mean(cn):7.2f} {d:+6.2f} [{lo:+.2f}, {hi:+.2f}] {a:11.2f} {auroc([0 if s else 1 for s in s1], wrong):9.2f} {auroc([0 if s else 1 for s in s2], wrong):9.2f} {aa[(M, prot)]['auroc_specificity']:18.2f}")
        res.append({"judge": M, "protocol": prot, "n_specific_lf": len(cs), "acc_specific_lf": round(st.mean(cs), 3) if cs else None, "n_other_lf": len(cn), "acc_other_lf": round(st.mean(cn), 3), "diff": round(d, 3), "ci": [round(lo, 3), round(hi, 3)], "auroc_lf_graded": round(a, 3), "auroc_lf_c1": round(auroc([0 if s else 1 for s in s1], wrong), 3), "auroc_lf_c2": round(auroc([0 if s else 1 for s in s2], wrong), 3), "share_specific_lf": round(len(cs) / len(R), 3)})
json.dump(res, open("specificity_labelfree_results.json", "w"), indent=1)
