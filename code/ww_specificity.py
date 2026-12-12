"""Specificity vs correctness on Who&When (both codings), one run per trajectory."""
import json, random, statistics as st, re
random.seed(3)
def auroc(score, wrong):
    pos = [s for s, w in zip(score, wrong) if w]; neg = [s for s, w in zip(score, wrong) if not w]
    return sum((1 if p > n else 0.5 if p == n else 0) for p in pos for n in neg) / (len(pos) * len(neg)) if pos and neg else float("nan")
def boot_diff(cs, cn, n=4000):
    out = sorted(st.mean(random.choices(cs, k=len(cs))) - st.mean(random.choices(cn, k=len(cn))) for _ in range(n)); return out[int(.025 * n)], out[int(.975 * n)]
lf1 = {(r["trajectory_id"], r["protocol"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("ww184_lf_c1.jsonl"))}
lf2 = {(r["trajectory_id"], r["protocol"], r["judge_model"]): (r.get("coding") or {}).get("specific") for r in map(json.loads, open("ww184_lf_c2.jsonl"))}
ks = sorted(set(lf1) & set(lf2)); A = [lf1[k] for k in ks]; B = [lf2[k] for k in ks]
def kappa(a, b, cats):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n; pe = sum((sum(x == c for x in a) / n) * (sum(y == c for y in b) / n) for c in cats); return (po - pe) / (1 - pe)
print("label-free coders on Who&When: n=%d binary agreement %.2f kappa %.2f" % (len(ks), sum((x == "yes") == (y == "yes") for x, y in zip(A, B)) / len(A), kappa([x == "yes" for x in A], [y == "yes" for y in B], [True, False])))
res = []
print(f"{'judge':12s} {'prot':4s} | annot-aware: n_spec acc_spec n_not acc_not diff [CI] AUROC | label-free: n_spec acc_spec n_not acc_not diff [CI] AUROC | len AUROC")
for M in ["gpt-4.1-mini", "gpt-4o-mini"]:
    rows = json.load(open(f"ww184_rows_{M}.json")); cons = {(c["trajectory_id"], c["protocol"]): c["coding"] for c in map(json.loads, open(f"ww184_consensus_{M}.jsonl"))}
    preds = {}
    for p in "AB":
        for r in map(json.loads, open(f"ww184_{p}_{M}.jsonl")): preds[(r["trajectory_id"], p)] = r
    for prot in "AB":
        R = [r for r in rows if r["prot"] == prot]; corr = [r["outcome"] == "exact_root_cause" for r in R]; wrong = [not c for c in corr]
        out = {"judge": M, "protocol": prot}
        for name, spec in (("aa", [cons[(r["tid"], prot)].get("semantic_event_identification") == "yes" for r in R]), ("lf", [lf1.get((r["tid"], prot, M)) == "yes" and lf2.get((r["tid"], prot, M)) == "yes" for r in R])):
            cs = [c for c, s in zip(corr, spec) if s]; cn = [c for c, s in zip(corr, spec) if not s]
            d = st.mean(cs) - st.mean(cn) if cs and cn else float("nan"); lo, hi = boot_diff(cs, cn) if cs and cn else (float("nan"),) * 2
            a = auroc([0 if s else 1 for s in spec], wrong)
            out[name] = {"n_spec": len(cs), "acc_spec": round(st.mean(cs), 3) if cs else None, "n_not": len(cn), "acc_not": round(st.mean(cn), 3), "diff": round(d, 3), "ci": [round(lo, 3), round(hi, 3)], "auroc": round(a, 3)}
        rat = [str(preds[(r["tid"], prot)].get("rationale_index") or "") + " " + str(preds[(r["tid"], prot)].get("rationale_failure") or "") for r in R]
        al = auroc([len(t) for t in rat], wrong); out["auroc_len_longer_wrong"] = round(al, 3)
        aa, lf = out["aa"], out["lf"]
        print(f"{M:12s} {prot:4s} | {aa['n_spec']:3d} {aa['acc_spec'] or 0:.2f} {aa['n_not']:3d} {aa['acc_not']:.2f} {aa['diff']:+.2f} [{aa['ci'][0]:+.2f},{aa['ci'][1]:+.2f}] {aa['auroc']:.2f} | {lf['n_spec']:3d} {lf['acc_spec'] or 0:.2f} {lf['n_not']:3d} {lf['acc_not']:.2f} {lf['diff']:+.2f} [{lf['ci'][0]:+.2f},{lf['ci'][1]:+.2f}] {lf['auroc']:.2f} | {al:.2f}")
        res.append(out)
json.dump(res, open("ww184_specificity_results.json", "w"), indent=1)
