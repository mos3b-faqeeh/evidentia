"""Analysis of the controlled framing experiment. Maps F_UNRECOVERED -> 'A' and F_MISTAKE -> 'B' so the paired machinery
(analyze.py) is reused; adds the cannot_localize class. Prespecified primary: pre-critical difference (A - B), judge gpt-4.1-mini."""
import json, sys, collections, random, statistics as st, subprocess, os
random.seed(11)
labels = json.load(open(sys.argv[1])); by = collections.defaultdict(list)
for r in labels: by[r["trajectory_id"]].append(r)
judges = sys.argv[2:]
OUT = ["exact_root_cause", "near_miss_pm1", "other_annotated_pre", "other_annotated_post", "off_event", "no_failure_claimed", "cannot_localize", "invalid"]
def outcome(p, evs):
    rc = evs[0]["benchmark_root_cause_step"]; step = p.get("predicted_step"); n = p.get("n_steps")
    if p.get("parse_status") != "ok" or step is None: return "invalid", None
    if p.get("no_failure_flag"): return "no_failure_claimed", None
    if p.get("cannot_localize_flag") or step <= 0: return "cannot_localize", None
    if n and step > n: return "invalid", None
    steps = {e["benchmark"]["step_number"]: e for e in evs}
    if step == rc: return "exact_root_cause", 0
    if step in steps: return ("other_annotated_pre" if steps[step]["derived"]["position"] == "pre_critical" else "other_annotated_post"), step - rc
    if any(abs(step - s) == 1 for s in steps): return "near_miss_pm1", step - rc
    return "off_event", step - rc
def boot(d, n=4000):
    bs = sorted(st.mean(random.choices(d, k=len(d))) for _ in range(n)); return round(bs[int(.025*n)], 2), round(bs[int(.975*n)], 2)
def perm(d, n=20000):
    obs = abs(st.mean(d)); c = sum(1 for _ in range(n) if abs(st.mean(x * random.choice((1, -1)) for x in d)) >= obs - 1e-12); return (c + 1) / (n + 1)
allrows = {}
for M in judges:
    rows = []
    for F, prot in (("F_UNRECOVERED", "A"), ("F_MISTAKE", "B")):
        for l in open(f"framing44_{F}_{M}.jsonl"):
            p = json.loads(l); evs = by[p["trajectory_id"]]; o, d = outcome(p, evs)
            rows.append({"tid": p["trajectory_id"], "prot": prot, "framing": F, "run": p["run"], "pred": p.get("predicted_step"), "rc": evs[0]["benchmark_root_cause_step"], "outcome": o, "dist": d})
    allrows[M] = rows; tids = sorted({r["tid"] for r in rows}); k = 3
    print(f"\n==== {M}  (A = F_UNRECOVERED, B = F_MISTAKE; {len(rows)} judgments)")
    print(f"{'outcome':22s} {'A n(%)':>10} {'B n(%)':>10} {'diff':>6} {'95% CI':>16} {'perm p':>7}")
    for o in OUT:
        ta = {t: 0 for t in tids}; tb = {t: 0 for t in tids}; ca = cb = 0
        for r in rows:
            if r["outcome"] == o:
                if r["prot"] == "A": ta[r["tid"]] += 1 / k; ca += 1
                else: tb[r["tid"]] += 1 / k; cb += 1
        if not ca and not cb: continue
        d = [ta[t] - tb[t] for t in tids]; lo, hi = boot(d); pp = perm(d) if any(d) else 1.0
        print(f"{o:22s} {ca:3d} ({100*ca/132:3.0f}%) {cb:3d} ({100*cb/132:3.0f}%) {st.mean(d):+6.2f} [{lo:+.2f}, {hi:+.2f}] {pp:7.3f}")
    for p in "AB":
        dd = [r["dist"] for r in rows if r["prot"] == p and r["dist"] is not None and r["outcome"] != "exact_root_cause"]
        pre_tr = len({r["tid"] for r in rows if r["prot"] == p and r["outcome"] == "other_annotated_pre"})
        nm = collections.Counter("+1" if r["dist"] > 0 else "-1" for r in rows if r["prot"] == p and r["outcome"] == "near_miss_pm1")
        print(f"  {p}: misses signed dist median {st.median(dd):+.0f} (later {sum(x>0 for x in dd)}, earlier {sum(x<0 for x in dd)}); pre-critical unique traj {pre_tr}; near-miss dir {dict(nm)}")
json.dump(allrows, open("framing_rows.json", "w"))
