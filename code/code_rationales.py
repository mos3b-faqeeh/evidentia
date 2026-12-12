"""Blinded semantic coding of judge rationales with an independent LLM.

Usage: python code_rationales.py <derived_labels.json> <out_jsonl> <preds.jsonl> [more.jsonl ...] [--model gpt-4.1] [--ids ids.json]

The coder sees: the judge's rationale text, the list of benchmark-annotated failure events (step + description),
the designated root-cause event, and the total number of steps.
The coder does NOT see: the judge's predicted step, its category, its outcome, or any scoring.
It returns a structured identification of which annotated event (if any) the rationale describes.
Comparison with the final prediction happens later, in score.py-style analysis, never inside the coder.
"""
import argparse, json, os, re, sys, time, collections, hashlib, datetime
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("labels"); ap.add_argument("out"); ap.add_argument("preds", nargs="+")
ap.add_argument("--model", default="gpt-4.1"); ap.add_argument("--ids", default=None)
ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
args = ap.parse_args()
key = os.environ.get("OPENAI_API_KEY") or sys.exit("OPENAI_API_KEY not set")

labels = json.load(open(args.labels)); by = collections.defaultdict(list)
for r in labels: by[r["trajectory_id"]].append(r)
ids = set(json.load(open(args.ids))) if args.ids else None

SYSTEM = """You are coding the text of a diagnostic explanation written about a failed AI-agent run.
You will be given (1) the explanation text and (2) the list of failure events that human annotators marked in that run, each with its step number and a short description. You are NOT told which event matters; treat all annotated events equally.
Your job is ONLY to determine which annotated event, if any, the explanation is describing as the failure it has diagnosed. Do not judge whether the explanation is correct. Do not guess beyond what the text supports.

Return a JSON object with exactly these fields:
{
  "explicit_step_reference": <list of integers: every step number the explanation cites explicitly, e.g. "step 17" -> 17; [] if none>,
  "semantic_event_identification": <"yes" | "no" | "ambiguous">,
  "identified_step": <integer step number of the single annotated event the explanation describes, or null>,
  "distinguishing_detail": <the specific detail in the explanation that singles out THAT event rather than other annotated events (a quoted path, value, page, error code, agent action), or null>,
  "confidence": <"high" | "medium" | "low">,
  "supporting_quote": <short verbatim quote from the explanation, or null>,
  "ambiguous": <true | false>,
  "notes": <one short sentence, or null>
}
Rules:
- "yes" requires a distinguishing detail. Many annotated events in a run have near-identical descriptions (the same instruction retried). A generic description such as "the agent repeatedly failed to retrieve the data" that fits several annotated events is NOT an identification: set semantic_event_identification="ambiguous", ambiguous=true, identified_step=null.
- If the explanation describes a failure that matches none of the annotated events, set identified_step=null and semantic_event_identification="no".
- If the explanation describes several distinct failures, code the one it presents as the decisive or first failure; if it does not single one out, mark ambiguous.
- Base explicit_step_reference strictly on numbers the text cites as steps/indices.
- Prefer "no" or "ambiguous" over a weak "yes"."""

def call(messages):
    body = {"model": args.model, "messages": messages, "temperature": 0.0, "seed": 1, "max_tokens": 600, "response_format": {"type": "json_object"}}
    req = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=180) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 4: time.sleep(5 * (attempt + 1)); continue
            return {"error": {"code": e.code, "body": e.read().decode(errors="replace")[:1000]}}
        except Exception as e:
            if attempt < 4: time.sleep(5 * (attempt + 1)); continue
            return {"error": {"exception": repr(e)}}

done = set()
if os.path.exists(args.out):
    for l in open(args.out):
        try: j = json.loads(l); done.add((j["trajectory_id"], j["protocol"], j["judge_model"], j["run"]))
        except Exception: pass
out = open(args.out, "a"); n = 0
for pf in args.preds:
    for line in open(pf):
        if not line.strip(): continue
        p = json.loads(line); tid = p["trajectory_id"]
        if ids and tid not in ids: continue
        k = (tid, p["protocol"], p["model"], p["run"])
        if k in done: continue
        evs = sorted(by[tid], key=lambda e: e["benchmark"]["step_number"])
        if not evs: continue
        rc_step = evs[0]["benchmark_root_cause_step"]
        rationale = "\n".join(f"[{name}] {p.get(key_) or ''}" for name, key_ in (("reason_for_index", "rationale_index"), ("reason_for_failure", "rationale_failure")) if p.get(key_))
        ev_lines = "\n".join(f"- step {e['benchmark']['step_number']} ({e['benchmark']['failed_agent']}; {e['benchmark']['failure_category']}): {e['benchmark']['step_reason']}" for e in evs)
        user = (f"Run has {p.get('n_steps')} steps (1-based).\n\nANNOTATED FAILURE EVENTS:\n{ev_lines}\n\n"
                f"EXPLANATION TEXT TO CODE:\n{rationale if rationale.strip() else '(empty)'}")
        resp = call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}])
        row = {"trajectory_id": tid, "protocol": p["protocol"], "judge_model": p["model"], "run": p["run"], "coder_model": args.model,
               "rc_step": rc_step, "rationale_len_chars": len(rationale), "ts": datetime.datetime.now(datetime.UTC).isoformat(),
               "prompt_sha": hashlib.sha256((SYSTEM + user).encode()).hexdigest()[:12]}
        if "error" in resp: row.update({"coder_status": "api_error", "error": resp["error"]})
        else:
            txt = resp["choices"][0]["message"]["content"]; row["coder_raw"] = txt; row["coder_version"] = resp.get("model")
            try: row["coding"] = json.loads(txt); row["coder_status"] = "ok"
            except Exception: row["coder_status"] = "bad_json"
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); n += 1
        c = row.get("coding", {})
        print(f"{tid[:8]} {p['protocol']} run{p['run']} {row['coder_status']} sem={c.get('semantic_event_identification')} step={c.get('identified_step')} rc={c.get('root_cause_identified')} conf={c.get('confidence')}", flush=True)
print("wrote", n, "rows")
