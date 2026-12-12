"""RQ2 and RQ3: Evidentia diagnosis of every real judge configuration on every benchmark.

Usage: python evidentia_all.py <repo root> <TRAIL predictions dir>   (writes evidentia_matrix.json)
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from evidentia.report import diagnose

root, tdir = sys.argv[1], sys.argv[2]
R = lambda *p: os.path.join(root, *p); PR = lambda *p: R("results", "predictions", *p)
def V(*files):
    return [json.loads(l) for f in files for l in open(f) if l.strip()]
BENCH = {
    "AgentRx": (R("data", "agentrx_derived_labels", "magentic_derived_labels.json"), {
        "GPT-4.1-mini": (PR("preds44_A.jsonl"), PR("preds44_B.jsonl")), "GPT-4o-mini": (PR("preds44_A_4omini.jsonl"), PR("preds44_B_4omini.jsonl")),
        "GPT-4.1": (PR("preds44_A_gpt41.jsonl"), PR("preds44_B_gpt41.jsonl")), "Gemini 3.8 Flash": (PR("gemini", "preds44_A_gemini.jsonl"), PR("gemini", "preds44_B_gemini.jsonl"))}),
    "TraceElephant": (R("data", "te40_derived_labels.json"), {
        "GPT-4.1-mini": (PR("te40_A_gpt-4.1-mini.jsonl"), PR("te40_B_gpt-4.1-mini.jsonl")), "GPT-4o-mini": (PR("te40_A_gpt-4o-mini.jsonl"), PR("te40_B_gpt-4o-mini.jsonl"))}),
    "Who&When": (R("data", "ww184_derived_labels.json"), {
        "GPT-4.1-mini": (PR("whowhen184", "ww184_A_gpt-4.1-mini.jsonl"), PR("whowhen184", "ww184_B_gpt-4.1-mini.jsonl")),
        "GPT-4o-mini": (PR("whowhen184", "ww184_A_gpt-4o-mini.jsonl"), PR("whowhen184", "ww184_B_gpt-4o-mini.jsonl")),
        "Gemini 3.8 Flash": (PR("gemini", "ww184_A_gemini.jsonl"), PR("gemini", "ww184_B_gemini.jsonl"))}),
    "TRAIL": (R("data", "trail_derived_labels.json"), {
        n: (os.path.join(tdir, f"trail_A_{k}.jsonl"), os.path.join(tdir, f"trail_B_{k}.jsonl"))
        for n, k in (("GPT-4.1-mini", "gpt-4.1-mini"), ("GPT-4o-mini", "gpt-4o-mini"), ("GPT-4.1", "gpt-4.1"), ("Gemini 3.8 Flash", "gemini"))}),
}
out = {}
for b, (lab, judges) in BENCH.items():
    labels = json.load(open(lab)); configs = []
    for j, (fa, fb) in judges.items():
        configs += [(f"{j}|A", [p for p in V(fa) if p.get("protocol") == "A"]), (f"{j}|B", [p for p in V(fb) if p.get("protocol") == "B"])]
    res, _ = diagnose(labels, configs, boot=4000)
    out[b] = {"configs": {k: {"exact": v["exact_accuracy"], "profile": v["profile"], "judgments": v["judgments"], "trajectories": v["trajectories"],
                              "flags": [f["detector"] for f in v["findings"] if f["flagged"]], "findings": v["findings"]} for k, v in res["configs"].items()},
              "pairs": [{"first": p["first"], "second": p["second"], "flags": [f["detector"] for f in p["findings"] if f["flagged"]], "findings": p["findings"]} for p in res["pairs"]]}
    print(f"\n=== {b}")
    for k, v in out[b]["configs"].items(): print(f"  {k:22s} exact={v['exact']:.2f}  flags={v['flags']}")
json.dump(out, open("evidentia_matrix.json", "w"), indent=1)
# equal-accuracy pairs: exact accuracy within 3 points; how many differ in profile (P1) and with which flags
eq = []
for b, d in out.items():
    for p in d["pairs"]:
        ea, eb = d["configs"][p["first"]]["exact"], d["configs"][p["second"]]["exact"]
        if abs(ea - eb) <= 0.03: eq.append((b, p["first"], p["second"], ea, eb, p["flags"], sorted(set(d["configs"][p["first"]]["flags"]) ^ set(d["configs"][p["second"]]["flags"]))))
print(f"\n=== {len(eq)} configuration pairs within 3 points of exact accuracy on the same benchmark")
for e in eq: print("  ", e)
json.dump(eq, open("equal_accuracy_pairs.json", "w"), indent=1)
