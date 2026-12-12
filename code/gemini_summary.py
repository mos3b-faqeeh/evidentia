"""Second-provider judge (Gemini 3.8 Flash): every number reported for it in Section 4.7 and Tables 9 and B19.

Usage: python gemini_summary.py   (run in a folder holding the files below; writes gemini_results.json)
Inputs: analysis_rows_gemini.json and ww184_rows_gemini.json (from analyze.py), magentic_derived_labels.json,
        ww184_derived_labels.json, ww184_B_gemini.jsonl.
Paired differences: per-trajectory rates, 4,000-resample trajectory bootstrap, seed 0, as in Section 3.10.
"""
import json, collections, random, re, statistics as st

OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "invalid"]

def per_traj(rows, prot, cls):
    g = collections.defaultdict(list)
    for r in rows:
        if r["prot"] == prot: g[r["tid"]].append(r["outcome"] in cls)
    return {t: sum(v) / len(v) for t, v in g.items()}

def paired(rows, cls, boot=4000, seed=0):
    a, b = per_traj(rows, "A", cls), per_traj(rows, "B", cls); T = sorted(a)
    d = [b[t] - a[t] for t in T]; rng = random.Random(seed); bs = []
    for _ in range(boot):
        s = [d[rng.randrange(len(d))] for _ in d]; bs.append(sum(s) / len(s))
    bs.sort(); return [round(sum(d) / len(d), 2), [round(bs[int(0.025 * boot)], 2), round(bs[int(0.975 * boot) - 1], 2)]]

def profile(rows, prot):
    r = [x for x in rows if x["prot"] == prot]; c = collections.Counter(x["outcome"] for x in r)
    miss = [x["dist"] for x in r if x["dist"] not in (None, 0)]
    nm = [x for x in r if x["outcome"] == "near_miss_pm1"]
    return {"n": len(r), "counts": {o: c[o] for o in OUT if c[o]},
            "miss_median": st.median(miss) if miss else None, "miss_later": sum(m > 0 for m in miss), "miss_earlier": sum(m < 0 for m in miss),
            "near_miss_after": sum(x["dist"] > 0 for x in nm), "near_miss_before": sum(x["dist"] < 0 for x in nm)}

res = {"judge": "google/gemini-3.8-flash via OpenRouter, temperature 0, minimum reasoning effort, max 1,500 output tokens"}

# AgentRx
ax = json.load(open("analysis_rows_gemini.json"))
res["agentrx"] = {p: profile(ax, p) for p in "AB"}
res["agentrx"]["B_minus_A"] = {"exact": paired(ax, {"exact_root_cause"}), "post_critical": paired(ax, {"other_annotated_post"}),
                               "pre_critical": paired(ax, {"other_annotated_pre"}), "off_event": paired(ax, {"off_event"})}
L = json.load(open("magentic_derived_labels.json")); rc = {}
for r in L:
    if r["benchmark"]["step_number"] == r["benchmark_root_cause_step"] and r["trajectory_id"] not in rc: rc[r["trajectory_id"]] = r["benchmark"]
for key, name in [("failure_category", "by_category"), ("failed_agent", "by_agent")]:
    out = {}
    for p in "AB":
        g = collections.defaultdict(list)
        for x in ax:
            if x["prot"] == p: g[rc[x["tid"]][key]].append(x["outcome"] == "exact_root_cause")
        out[p] = {k: {"trajectories": len(v) // 3, "exact_rate": round(sum(v) / len(v), 2)} for k, v in g.items()}
    res["agentrx"][name] = out

# Who&When
ww = json.load(open("ww184_rows_gemini.json"))
res["whowhen"] = {p: profile(ww, p) for p in "AB"}
for p in "AB":
    for sub in ("ww_algorithm", "ww_hand"):
        s = [x for x in ww if x["prot"] == p and x["tid"].startswith(sub)]
        res["whowhen"][p][f"exact_rate_{sub}"] = round(sum(x["outcome"] == "exact_root_cause" for x in s) / len(s), 2)
res["whowhen"]["B_minus_A"] = {"exact": paired(ww, {"exact_root_cause"}), "off_event": paired(ww, {"off_event"})}
lab = {r["trajectory_id"]: r for r in json.load(open("ww184_derived_labels.json"))}
N = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower()); m = 0
for l in open("ww184_B_gemini.jsonl"):
    p = json.loads(l); a = N(p.get("predicted_agent")); b = N(lab[p["trajectory_id"]]["benchmark"]["failed_agent"])
    m += bool(a) and (a in b or b in a)
res["whowhen"]["B"]["agent_match"] = m

json.dump(res, open("gemini_results.json", "w"), indent=1); print(json.dumps(res, indent=1))
