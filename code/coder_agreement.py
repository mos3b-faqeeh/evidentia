"""Inter-coder agreement between two blinded rationale coders, and consensus coding.

Usage: python coder_agreement.py <coded_coder1.jsonl> <coded_coder2.jsonl> <consensus_out.jsonl>
Reports: agreement + Cohen's kappa on semantic_event_identification (yes/no/ambiguous) and on identified_step
(exact), per-category agreement, and writes a consensus file where items the coders disagree on are marked ambiguous.
"""
import json, sys, collections

def load(f):
    d = {}
    for l in open(f):
        c = json.loads(l)
        if c.get("coder_status") == "ok": d[(c["trajectory_id"], c["protocol"], c["run"])] = c
    return d
c1, c2, out = load(sys.argv[1]), load(sys.argv[2]), sys.argv[3]
keys = sorted(set(c1) & set(c2))

def kappa(pairs):
    n = len(pairs); cats = sorted({a for a, _ in pairs} | {b for _, b in pairs})
    po = sum(1 for a, b in pairs if a == b) / n
    pa = collections.Counter(a for a, _ in pairs); pb = collections.Counter(b for _, b in pairs)
    pe = sum(pa[c] * pb[c] for c in cats) / n / n
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")

sem = [(c1[k]["coding"].get("semantic_event_identification"), c2[k]["coding"].get("semantic_event_identification")) for k in keys]
po, kp = kappa(sem)
print(f"n={len(keys)}  semantic_event_identification: raw agreement={po:.2f}  kappa={kp:.2f}")
conf = collections.Counter(sem); cats = ["yes", "ambiguous", "no"]
print("  confusion (coder1 rows x coder2 cols):", "".join(f"{c:>10}" for c in cats))
for a in cats: print(f"  {a:>10}", "".join(f"{conf[(a,b)]:>10}" for b in cats))
both_yes = [k for k in keys if c1[k]["coding"].get("semantic_event_identification") == "yes" and c2[k]["coding"].get("semantic_event_identification") == "yes"]
step_agree = sum(1 for k in both_yes if c1[k]["coding"].get("identified_step") == c2[k]["coding"].get("identified_step"))
print(f"  both say 'yes': {len(both_yes)}; same identified_step: {step_agree} ({step_agree/max(1,len(both_yes)):.0%})")
# per-category agreement for coder1's label
for cat in cats:
    ks = [k for k in keys if c1[k]["coding"].get("semantic_event_identification") == cat]
    ag = sum(1 for k in ks if c2[k]["coding"].get("semantic_event_identification") == cat)
    print(f"  coder1={cat:>9}: n={len(ks):3d}  coder2 agrees {ag/max(1,len(ks)):.0%}")

with open(out, "w") as f:
    for k in keys:
        a, b = c1[k]["coding"], c2[k]["coding"]
        agree = a.get("semantic_event_identification") == b.get("semantic_event_identification") and (
            a.get("semantic_event_identification") != "yes" or a.get("identified_step") == b.get("identified_step"))
        cons = dict(a) if agree else {"semantic_event_identification": "ambiguous", "identified_step": None, "ambiguous": True,
                                      "confidence": "low", "notes": "coders disagree", "explicit_step_reference": a.get("explicit_step_reference")}
        cons["coders_agree"] = agree
        row = {"trajectory_id": k[0], "protocol": k[1], "run": k[2], "judge_model": c1[k]["judge_model"], "coder_model": "consensus(" + c1[k]["coder_model"] + "," + c2[k]["coder_model"] + ")",
               "rc_step": c1[k]["rc_step"], "coder_status": "ok", "coding": cons}
        f.write(json.dumps(row) + "\n")
n_agree = sum(1 for l in open(out) if json.loads(l)["coding"]["coders_agree"])
print(f"consensus written: {out}  agreed items: {n_agree}/{len(keys)}")
