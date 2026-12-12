"""Fresh 40-item blind audit. Excludes every judgment in audit 1 and any judgment whose explanation is a near-duplicate
(difflib ratio >= 0.6) of an audit-1 explanation from the same trajectory. 24 AgentRx items (gpt-4.1-mini, gpt-4.1) and
16 Who&When items (gpt-4.1-mini; trajectories never shown before). Strata fixed before sampling (stored in the key only).
Only the questions PDF leaves; the key stays in this directory."""
import json, random, collections, os, re, difflib, html
random.seed(20261117 + 2)
import sys
B = sys.argv[1] if len(sys.argv) > 1 else "."; OUT = sys.argv[2] if len(sys.argv) > 2 else "."
used = {(x["judge"], x["tid"], x["protocol"], x["run"]) for x in json.load(open(os.path.join(B, "audit1_items.json")))["items"]}
def expl_of(p): return "\n\n".join(t for t in (p.get("rationale_index"), p.get("rationale_failure")) if t)
pool = []
# AgentRx
L = json.load(open(os.path.join(B, "magentic_derived_labels.json"))); byA = collections.defaultdict(list)
for r in L: byA[r["trajectory_id"]].append(r)
J = {"gpt-4.1-mini": ("consensus_judge1.jsonl", "coded44.jsonl", "coded44_coder2_gpt4o.jsonl", ("preds44_A.jsonl", "preds44_B.jsonl")),
     "gpt-4.1": ("consensus_judge3.jsonl", "coded44_judge3_c1.jsonl", "coded44_judge3_c2.jsonl", ("preds44_A_gpt41.jsonl", "preds44_B_gpt41.jsonl"))}
seen_expl = collections.defaultdict(list)
for M, (cf, c1f, c2f, pfs) in J.items():
    preds = {}
    for pf in pfs:
        for p in map(json.loads, open(os.path.join(B, pf))): preds[(p["trajectory_id"], p["protocol"], p["run"])] = p
    for (t, pr, ru), p in preds.items():
        if (M, t, pr, ru) in used: seen_expl[t].append(expl_of(p))
for M, (cf, c1f, c2f, pfs) in J.items():
    c1 = {(r["trajectory_id"], r["protocol"], r["run"]): r["coding"] for r in map(json.loads, open(os.path.join(B, c1f)))}
    c2 = {(r["trajectory_id"], r["protocol"], r["run"]): r["coding"] for r in map(json.loads, open(os.path.join(B, c2f)))}
    preds = {}
    for pf in pfs:
        for p in map(json.loads, open(os.path.join(B, pf))): preds[(p["trajectory_id"], p["protocol"], p["run"])] = p
    for r in map(json.loads, open(os.path.join(B, cf))):
        k = (r["trajectory_id"], r["protocol"], r["run"])
        if (M,) + k in used: continue
        e = expl_of(preds[k])
        if any(difflib.SequenceMatcher(None, e, s).ratio() >= 0.6 for s in seen_expl[k[0]]): continue
        cod = r["coding"]; s = "disagree" if cod.get("coders_agree") is False else cod.get("semantic_event_identification")
        evs = sorted(byA[k[0]], key=lambda x: x["benchmark"]["step_number"])
        pool.append({"bench": "AgentRx", "judge": M, "tid": k[0], "protocol": k[1], "run": k[2], "stratum": s, "consensus": cod.get("semantic_event_identification"), "consensus_step": cod.get("identified_step"),
                     "coder1": (c1.get(k) or {}).get("semantic_event_identification"), "coder1_step": (c1.get(k) or {}).get("identified_step"), "coder2": (c2.get(k) or {}).get("semantic_event_identification"), "coder2_step": (c2.get(k) or {}).get("identified_step"),
                     "n_steps": preds[k].get("n_steps"), "events": [f"step {e['benchmark']['step_number']} ({e['benchmark']['failed_agent']}; {e['benchmark']['failure_category']}): {e['benchmark']['step_reason']}" for e in evs], "expl": e})
# Who&When (gpt-4.1-mini)
W = {r["trajectory_id"]: r for r in json.load(open(os.path.join(B, "ww184_derived_labels.json")))}
M = "gpt-4.1-mini"
c1 = {(r["trajectory_id"], r["protocol"]): r["coding"] for r in map(json.loads, open(os.path.join(B, f"ww184_coded_{M}_c1.jsonl")))}
c2 = {(r["trajectory_id"], r["protocol"]): r["coding"] for r in map(json.loads, open(os.path.join(B, f"ww184_coded_{M}_c2.jsonl")))}
pw = {}
for P in "AB":
    for p in map(json.loads, open(os.path.join(B, f"ww184_{P}_{M}.jsonl"))): pw[(p["trajectory_id"], P)] = p
for r in map(json.loads, open(os.path.join(B, f"ww184_consensus_{M}.jsonl"))):
    k = (r["trajectory_id"], r["protocol"]); cod = r["coding"]; s = "disagree" if cod.get("coders_agree") is False else cod.get("semantic_event_identification")
    if s is None: continue
    b = W[k[0]]["benchmark"]
    pool.append({"bench": "Who&When", "judge": M, "tid": k[0], "protocol": k[1], "run": 1, "stratum": s, "consensus": cod.get("semantic_event_identification"), "consensus_step": cod.get("identified_step"),
                 "coder1": (c1.get(k) or {}).get("semantic_event_identification"), "coder1_step": (c1.get(k) or {}).get("identified_step"), "coder2": (c2.get(k) or {}).get("semantic_event_identification"), "coder2_step": (c2.get(k) or {}).get("identified_step"),
                 "n_steps": pw[k].get("n_steps"), "events": [f"step {b['step_number']} ({b['failed_agent']}; first mistake): {b['step_reason']}"], "expl": expl_of(pw[k])})
QUOTA = {("AgentRx", "yes"): 7, ("AgentRx", "no"): 7, ("AgentRx", "ambiguous"): 5, ("AgentRx", "disagree"): 5,
         ("Who&When", "yes"): 5, ("Who&When", "no"): 5, ("Who&When", "ambiguous"): 3, ("Who&When", "disagree"): 3}
chosen = []; used_t = set()
for (bench, s), q in QUOTA.items():
    cand = [x for x in pool if x["bench"] == bench and x["stratum"] == s and x["expl"].strip()]; random.shuffle(cand)
    cand.sort(key=lambda x: x["tid"] in used_t)
    for x in cand[:q]: chosen.append(x); used_t.add(x["tid"])
assert len(chosen) == 40, len(chosen)
random.shuffle(chosen)
for i, x in enumerate(chosen, 1): x["item"] = f"K{i:02d}"
json.dump({"note": "Audit 2 key. Never leaves this directory. Scored once against the single returned submission.", "quota": {f"{a}|{b}": v for (a, b), v in QUOTA.items()}, "seed": 20261119,
           "items": [{k: x[k] for k in ("item", "bench", "judge", "tid", "protocol", "run", "stratum", "consensus", "consensus_step", "coder1", "coder1_step", "coder2", "coder2_step")} for x in chosen]},
          open(os.path.join(OUT, "audit2_key_DO_NOT_SHARE.json"), "w"), indent=1)
E = lambda s: html.escape(str(s or ""))
CSS = open(os.path.join(B, "human_audit/audit_questions.html")).read().split("</head>")[0].split("<meta charset='utf-8'>")[1]
q = [f"<html><head><meta charset='utf-8'>{CSS}</head><body>",
"<h1>Explanation coding audit, set 2</h1><p class='lead'>40 new items. About 45 minutes. Please work alone and in order, write down your start and finish time, and send your answers once.</p>",
"<div class='box'><h2>What you are doing</h2><p>Each item is an explanation an AI judge wrote about a failed AI-agent run, plus the failure event or events that the benchmark's human annotators marked in that run (step number, agent, description). Some runs have several annotated events, some have one.</p>",
"<p>Decide only <b>which annotated event, if any, the explanation is describing</b> as the failure it diagnosed. Do not judge whether the explanation is correct, and do not look anything up.</p>",
"<p><b>Use exactly one of three codes:</b></p><ul><li><b>yes</b>: the explanation singles out ONE annotated event, with a detail (a quoted value, page, file, error or specific action) that fits that event and not the others. Also give that event's step number.</li>",
"<li><b>ambiguous</b>: the explanation could fit more than one annotated event, or is too general to tell which one it means.</li><li><b>no</b>: the explanation describes a failure that matches none of the annotated events.</li></ul>",
"<p><b>Rules.</b> (1) A bare step number is not enough for yes; the description must also match that event. (2) A generic description that fits several events is ambiguous. (3) If the explanation lists several failures, code the one it presents as decisive or first; if it does not pick one, choose ambiguous. (4) When unsure between yes and something weaker, choose the weaker code. (5) When there is only one annotated event, the question is simply whether the explanation describes that event (yes) or something else (no); use ambiguous only if you cannot tell.</p></div>",
"<div class='box'><h2>How to send your answers</h2><p>Start time: ________ &nbsp;&nbsp; Finish time: ________</p><p>One line per item: <code>K01: yes 25</code> &nbsp; <code>K02: ambiguous</code> &nbsp; <code>K03: no</code>. For yes, add the step number. Send all 40 lines once, with the start and finish time.</p></div>"]
for x in chosen:
    import re as _re
    cites = sorted({int(n) for n in _re.findall(r"\b(?:step|index)\s*#?\s*(\d+)", x["expl"], _re.I)})
    q.append(f"<div class='item'><h2>{x['item']} &nbsp;<span style='font-weight:normal;color:#666;font-size:10pt'>run has {E(x['n_steps'])} steps</span></h2><div class='lbl'>Annotated failure events</div>"
             + "".join(f"<div class='ev'>{E(l)}</div>" for l in x["events"]) + f"<div class='lbl'>Explanation written by the judge</div><div class='ex'>{E(x['expl'])}</div>"
             f"<div class='ans'><span>Step numbers cited in the text: <b>{', '.join(map(str, cites)) or 'none'}</b></span></div><div class='ans'><span>Code: &nbsp; ☐ yes &nbsp; ☐ ambiguous &nbsp; ☐ no</span><span>Step (if yes): <span class='bl'></span></span></div></div>")
q.append("<div class='pb'><h1>Answer lines</h1><div class='ex'>Start: \nFinish: \n" + "\n".join(f"{x['item']}: " for x in chosen) + "</div></body></html>")
open(os.path.join(OUT, "audit2_questions.html"), "w").write("".join(q))
print("built 40 items;", len({x['tid'] for x in chosen}), "distinct trajectories;", sum(x['bench'] == 'Who&When' for x in chosen), "from Who&When")
