"""Derive descriptive causal-position labels from AgentRx ground truth.

Benchmark fields are copied verbatim under `benchmark`; everything derived lives under `derived`.
No causal relation is inferred from step order, agent identity, or sub-task alone.
"""
import json, re, sys, collections

src, out = sys.argv[1], sys.argv[2]
gt = json.load(open(src))

# --- lexicon for trajectory-level causal claims in the root-cause rationale ---------------------
DIRECT = [  # direct causal wording linking the root cause to later failures
    r"led to (?:multiple|subsequent|a series of|the propagation|repeated|incomplete|the collection|the response being)",
    r"leading to (?:multiple|subsequent|repeated|a series of|the propagation|the response being|an unsatisfactory)",
    r"caused (?:multiple|downstream|subsequent)",
    r"resulting in (?:multiple|subsequent|a series of)",
    r"subsequent failures were repetitions",
    r"set the precedent for subsequent failures",
    r"cascading effect",
    r"propagation of (?:incorrect|inaccurate) information",
    r"further compounded",
    r"compounded the failures",
    r"multiple (?:downstream )?failures throughout the trajectory",
    r"series of (?:failures|misguided)",
    r"subsequent failures",
    r"downstream failures",
]
# wording that introduces a second, possibly independent cause -> ambiguity flag
SECOND_CAUSE = [r"\badditionally\b", r"\bfurther (?:compounded|complicating|hindering)\b", r"\balso\b"]

# per-event cue phrases: (regex in rationale) -> (regex over event description/category)
EVENT_CUES = [
    (r"responsibleai|rai policy|responsible ai|policy violation|content management policy", r"responsibleai|rai|policy|guardrail|content management"),
    (r"timeout", r"timeout|time out|allotted time"),
    (r"maximum number of rounds", r"maximum|max rounds|rounds"),
    (r"fabricat", r"fabricat|invent|hallucinat"),
    (r"hallucinat", r"hallucinat|invent|fabricat|non-existent"),
    (r"send(?:ing)? emails?", r"email"),
    (r"listening to audio|audio files", r"audio"),
    (r"reading the content of pdf|pdf files", r"pdf"),
    (r"captcha", r"captcha"),
    (r"cloudflare", r"cloudflare"),
    (r"scroll", r"scroll"),
    (r"download", r"download"),
    (r"omitt(?:ed|ing) the specified year|omitted the specified year", r"year|2015"),
    (r"date information", r"date"),
]

def norm(s): return re.sub(r"\s+", " ", (s or "")).strip().lower()

records = []
for x in gt:
    tid = x["trajectory_id"]
    fl = x["failures"]
    rc_id = int(x["root_cause"]["failure_id"])
    rationale = x["root_cause"]["reason_for_root_cause"]
    rat = norm(rationale)
    ids = [int(f["failure_id"]) for f in fl]
    rc_idx = ids.index(rc_id)
    rc_step = fl[rc_idx]["step_number"]

    traj_direct = [p for p in DIRECT if re.search(p, rat)]
    traj_second = [p for p in SECOND_CAUSE if re.search(p, rat)]

    for i, f in enumerate(fl):
        fid = int(f["failure_id"]); step = f["step_number"]
        desc = norm(f["step_reason"] + " " + f["category_reason"] + " " + f["failure_category"])
        if fid == rc_id:
            pos = "root_cause"
        elif step < rc_step or (step == rc_step and i < rc_idx):
            pos = "pre_critical"
        else:
            pos = "post_critical"

        evidence = []; support = "n/a"; flags = []
        if pos == "post_critical":
            # per-event cue match: rationale names something that matches this event
            for rpat, epat in EVENT_CUES:
                if re.search(rpat, rat) and re.search(epat, desc):
                    m = re.search(r"[^.]*" + rpat + r"[^.]*\.", rat)
                    evidence.append({"type": "named_event", "cue": rpat, "rationale_sentence": m.group(0).strip() if m else None})
            if evidence:
                support = "explicit_named"
            elif traj_direct:
                support = "explicit_generic"   # rationale asserts later failures follow, without naming this one
                evidence.append({"type": "trajectory_claim", "patterns": traj_direct})
            else:
                support = "unverified"
            # ambiguity: a second cause is named, and this event matches it
            if traj_second:
                flags.append("rationale_names_second_cause")
            if f["failure_category"].lower().startswith(("guardrails", "system failure")):
                flags.append("category_often_independent")
            if "rationale_names_second_cause" in flags and support == "explicit_named":
                flags.append("conflict_named_but_second_cause")
        elif pos == "pre_critical":
            # do NOT call it recovered; only note whether rationale mentions earlier errors
            if re.search(r"earlier (?:errors|mistakes)|though earlier|could tried to recover|recover", rat):
                flags.append("rationale_mentions_earlier_errors")

        records.append({
            "trajectory_id": tid,
            "benchmark": {k: f[k] for k in f},   # verbatim copy
            "benchmark_root_cause_failure_id": rc_id,
            "benchmark_root_cause_step": rc_step,
            "benchmark_rationale": rationale,
            "derived": {
                "position": pos,
                "rationale_support": support,      # explicit_named | explicit_generic | unverified | n/a
                "evidence": evidence,
                "flags": flags,
                "trajectory_has_direct_causal_claim": bool(traj_direct),
                "trajectory_names_second_cause": bool(traj_second),
            },
        })

json.dump(records, open(out, "w"), indent=1)

# ------------------------------- report ------------------------------------------------------
C = collections.Counter
n_traj = len(gt); n_ev = len(records)
pos = C(r["derived"]["position"] for r in records)
post = [r for r in records if r["derived"]["position"] == "post_critical"]
sup = C(r["derived"]["rationale_support"] for r in post)
print(f"Trajectories: {n_traj}   annotated failures: {n_ev}")
print("Position counts:", dict(pos))
print("Post-critical support:", dict(sup), f"  explicit (named+generic) rate = {(sup['explicit_named']+sup['explicit_generic'])/max(1,len(post)):.2f}",
      f"  named-only rate = {sup['explicit_named']/max(1,len(post)):.2f}")
tr_direct = sum(1 for x in gt if any(re.search(p, norm(x['root_cause']['reason_for_root_cause'])) for p in DIRECT))
tr_second = sum(1 for x in gt if any(re.search(p, norm(x['root_cause']['reason_for_root_cause'])) for p in SECOND_CAUSE))
print(f"Trajectories whose rationale makes a direct causal claim about later failures: {tr_direct}/{n_traj}")
print(f"Trajectories whose rationale names a second/compounding cause: {tr_second}/{n_traj}")
amb = [r for r in post if r["derived"]["flags"]]
print(f"Post-critical events with ambiguity flags: {len(amb)}  flags:", dict(C(f for r in amb for f in r['derived']['flags'])))
print("\nPer-trajectory (id, total, pre, root, post, post_named, post_generic, post_unverified, flagged):")
for x in gt:
    rr = [r for r in records if r["trajectory_id"] == x["trajectory_id"]]
    p = C(r["derived"]["position"] for r in rr); s = C(r["derived"]["rationale_support"] for r in rr)
    fl = sum(1 for r in rr if r["derived"]["flags"] and r["derived"]["position"] == "post_critical")
    print(f"  {x['trajectory_id'][:8]} {len(rr):3d} {p['pre_critical']:3d} {p['root_cause']:2d} {p['post_critical']:3d} {s['explicit_named']:3d} {s['explicit_generic']:3d} {s['unverified']:3d} {fl:3d}")
print("\nBy benchmark failure category (normalized) x position:")
def normcat(c):
    c = c.lower()
    if "adherence" in c: return "Instr/Plan Adherence"
    if "invent" in c: return "Invention of Info"
    if "misinterpret" in c: return "Misinterp. Tool Output"
    if "intent plan" in c or "intent-plan" in c: return "Intent-Plan Misalign."
    if "not supported" in c: return "Intent Not Supported"
    if "guardrail" in c: return "Guardrails"
    if "system" in c: return "System Failure"
    if "invalid" in c: return "Invalid Invocation"
    if "underspecified" in c: return "Underspecified Intent"
    return c
tab = collections.defaultdict(C)
for r in records: tab[normcat(r["benchmark"]["failure_category"])][r["derived"]["position"]] += 1
for k, v in sorted(tab.items(), key=lambda kv: -sum(kv[1].values())):
    print(f"  {k:24s} total={sum(v.values()):3d} pre={v['pre_critical']:3d} root={v['root_cause']:2d} post={v['post_critical']:3d}")
print("\nEXAMPLES — explicit_named:")
for r in [r for r in post if r["derived"]["rationale_support"] == "explicit_named"][:4]:
    print(f"  [{r['trajectory_id'][:8]} step {r['benchmark']['step_number']} {r['benchmark']['failure_category']}] {r['benchmark']['step_reason'][:110]}")
    print(f"     <- {r['derived']['evidence'][0]['rationale_sentence']}")
print("\nEXAMPLES — flagged/ambiguous:")
for r in amb[:4]:
    print(f"  [{r['trajectory_id'][:8]} step {r['benchmark']['step_number']} {r['benchmark']['failure_category']}] flags={r['derived']['flags']} support={r['derived']['rationale_support']}")
    print(f"     event: {r['benchmark']['step_reason'][:110]}")
    print(f"     rationale: {r['benchmark_rationale'][:160]}")
