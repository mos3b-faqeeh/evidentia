"""Label-free specificity coding of judge rationales. The coder sees ONLY the rationale text and the number of steps in the run.
It never sees the trajectory, the annotated events, the judge's predicted step, or the root cause.
Usage: python code_specificity_labelfree.py <out.jsonl> <preds.jsonl ...> --model gpt-4.1
"""
import argparse, json, os, re, sys, time, hashlib, datetime, urllib.request
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("preds", nargs="+"); ap.add_argument("--model", default="gpt-4.1")
args = ap.parse_args(); key = os.environ.get("OPENAI_API_KEY") or sys.exit("no key")
SYSTEM = """You are coding the text of a diagnostic explanation written about a failed AI-agent run. You do not have the run itself, only the explanation and the number of steps it had.

Decide whether the explanation identifies ONE concrete, specific event in the run: a particular action, statement, output or decision by a named agent at a particular point, described with enough distinguishing detail that someone holding the transcript could find that exact moment. A step number alone is not enough; a category name alone ("instruction adherence failure") is not enough; a summary of the whole run is not enough.

Answer with a JSON object and nothing else:
{"specific": "yes" | "ambiguous" | "no",
 "distinguishing_detail": "<the words in the explanation that pin down the event, quoted verbatim, or null>",
 "confidence": "high" | "medium" | "low"}
Prefer "no" or "ambiguous" over a weak "yes"."""
def call(messages):
    body = {"model": args.model, "messages": messages, "temperature": 0, "seed": 1, "max_tokens": 400}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for a in range(5):
        try:
            with urllib.request.urlopen(req, timeout=120) as r: return json.load(r)
        except Exception as e:
            if a == 4: return {"error": repr(e)}
            time.sleep(5 * (a + 1))
done = set()
if os.path.exists(args.out):
    for l in open(args.out):
        j = json.loads(l); done.add((j["trajectory_id"], j["protocol"], j["run"], j["judge_model"]))
out = open(args.out, "a"); n = 0
for f in args.preds:
    for l in open(f):
        p = json.loads(l); k = (p["trajectory_id"], p["protocol"], p["run"], p["model"])
        if k in done or p.get("parse_status") != "ok": continue
        rat = str(p.get("rationale_index") or "")
        if p["protocol"] == "A" and p.get("rationale_failure"): rat = rat + "\n\n" + str(p["rationale_failure"])
        user = f"Run has {p.get('n_steps')} steps (1-based).\n\nEXPLANATION:\n{rat}"
        resp = call([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}])
        row = {"trajectory_id": p["trajectory_id"], "protocol": p["protocol"], "run": p["run"], "judge_model": p["model"], "coder_model": args.model,
               "prompt_sha": hashlib.sha256((SYSTEM + user).encode()).hexdigest()[:12], "ts": datetime.datetime.utcnow().isoformat()}
        if "error" in resp: row.update({"coder_status": "api_error", "error": resp["error"]})
        else:
            txt = resp["choices"][0]["message"]["content"]; row["coder_raw"] = txt; row["coder_version"] = resp.get("model"); row["usage"] = resp.get("usage")
            m = re.search(r"\{.*\}", txt, re.S)
            try: row["coding"] = json.loads(m.group(0)); row["coder_status"] = "ok"
            except Exception: row["coder_status"] = "bad_json"
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); n += 1
        print(p["trajectory_id"][:8], p["protocol"], p["run"], p["model"], row["coder_status"], (row.get("coding") or {}).get("specific"), flush=True)
print("wrote", n)
