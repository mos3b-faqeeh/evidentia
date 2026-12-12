"""Run a judge over built inputs via an OpenAI-compatible chat endpoint.

Usage: python run_judge.py <inputs_dir> <out_jsonl> --protocol A|B --model gpt-4.1-mini [--runs 1] [--seed 0] [--base-url URL]
Env: OPENAI_API_KEY (required). Writes one line per (trajectory, run): raw response, parsed fields, parse_status, usage, manifest.
Never repairs outputs: parse failures are recorded as parse_status != "ok".
"""
import argparse, json, os, re, sys, time, glob, hashlib, datetime
import urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("inputs_dir"); ap.add_argument("out")
ap.add_argument("--protocol", choices=["A", "B", "F_MISTAKE", "F_UNRECOVERED"], required=True)
ap.add_argument("--model", default="gpt-4.1-mini"); ap.add_argument("--runs", type=int, default=1)
ap.add_argument("--seed", type=int, default=0); ap.add_argument("--temperature", type=float, default=0.0)
ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
ap.add_argument("--ids", default=None, help="json list of trajectory ids to restrict to")
ap.add_argument("--max-tokens", type=int, default=1500)
ap.add_argument("--retries", type=int, default=5, help="attempts per call; rate-limited free tiers need more")
ap.add_argument("--no-seed", action="store_true", help="omit the seed field for endpoints that reject it")
ap.add_argument("--extra", default=None, help="JSON object merged into the request body, e.g. {\"reasoning_effort\": \"none\"}")
args = ap.parse_args()

key = os.environ.get("OPENAI_API_KEY")
if not key: sys.exit("OPENAI_API_KEY not set")

def call(messages, seed):
    body = {"model": args.model, "messages": messages, "temperature": args.temperature, "max_tokens": args.max_tokens}
    if not args.no_seed: body["seed"] = seed
    if args.extra: body.update(json.loads(args.extra))
    req = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    for attempt in range(args.retries):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors="replace")
            if e.code in (429, 500, 502, 503) and attempt < args.retries - 1: time.sleep(min(90, 5 * (attempt + 1)) if e.code != 429 else min(120, 15 * (attempt + 1))); continue
            return {"error": {"code": e.code, "body": txt[:2000]}}
        except Exception as e:
            if attempt < args.retries - 1: time.sleep(min(90, 5 * (attempt + 1))); continue
            return {"error": {"exception": repr(e)}}

def parse_A(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m: return None, "no_json"
    try: d = json.loads(m.group(0))
    except Exception: return None, "bad_json"
    try: step = int(d.get("index"))
    except Exception: return d, "no_index"
    return {"predicted_step": step, "predicted_category": d.get("failure_case"), "rationale_index": d.get("reason_for_index"),
            "rationale_failure": d.get("reason_for_failure"), "raw_parsed": d}, "ok"

def parse_F(text):
    m = re.search(r"\{.*\}", text, re.S)
    if not m: return None, "no_json"
    try: d = json.loads(m.group(0))
    except Exception: return None, "bad_json"
    try: step = int(d.get("step_number"))
    except Exception: return d, "no_index"
    nf = d.get("no_failure") is True; cl = d.get("cannot_localize") is True
    if step <= 0 and not nf and not cl: cl = True   # -1 with neither flag: treat as abstention, never as success
    return {"predicted_step": step, "no_failure_flag": nf, "cannot_localize_flag": cl, "predicted_category": "0" if nf else ("ABSTAIN" if cl else None), "rationale_index": d.get("reason"), "raw_parsed": d}, "ok"

def parse_B(text):
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S | re.I) or re.search(r"\{.*\}", text, re.S)
    if not m: return None, "no_json"
    try: d = json.loads(m.group(1) if m.lastindex else m.group(0))
    except Exception: return None, "bad_json"
    try: step = int(d.get("step_number"))
    except Exception: return d, "no_index"
    return {"predicted_step": step, "predicted_agent": d.get("agent_name"), "rationale_index": d.get("reason"), "raw_parsed": d}, "ok"

ids = set(json.load(open(args.ids))) if args.ids else None
files = sorted(f for f in glob.glob(os.path.join(args.inputs_dir, "*.json")) if not os.path.basename(f).startswith("_"))
done = set()
if os.path.exists(args.out):
    for l in open(args.out):
        try:
            j = json.loads(l)
            if j.get("parse_status") != "api_error": done.add((j["trajectory_id"], j["run"]))
        except Exception: pass
out = open(args.out, "a")
n = 0
for f in files:
    rec = json.load(open(f)); tid = rec["trajectory_id"]
    if ids and tid not in ids: continue
    spec = rec["A_agentrx"] if args.protocol == "A" else rec["B_whowhen"] if args.protocol == "B" else rec[args.protocol]
    messages = ([{"role": "system", "content": spec["system"]}] if spec["system"] else []) + [{"role": "user", "content": spec["user"]}]
    phash = hashlib.sha256(json.dumps(messages).encode()).hexdigest()[:12]
    for run in range(1, args.runs + 1):
        if (tid, run) in done: continue
        seed = args.seed + run
        t0 = time.time(); resp = call(messages, seed); dt = time.time() - t0
        row = {"trajectory_id": tid, "protocol": args.protocol, "model": args.model, "run": run, "seed": seed, "temperature": args.temperature,
               "prompt_sha": phash, "n_steps": rec["n_steps"], "ts": datetime.datetime.utcnow().isoformat(), "latency_s": round(dt, 1)}
        if "error" in resp:
            row.update({"parse_status": "api_error", "error": resp["error"], "raw_text": None})
        else:
            text = resp["choices"][0]["message"]["content"]; row["raw_text"] = text
            row["usage"] = resp.get("usage"); row["model_version"] = resp.get("model"); row["system_fingerprint"] = resp.get("system_fingerprint")
            parsed, status = (parse_A if args.protocol == "A" else parse_B if args.protocol == "B" else parse_F)(text or "")
            row["parse_status"] = status
            if parsed: row.update({k: v for k, v in parsed.items() if k != "raw_parsed"}); row["raw_parsed"] = parsed.get("raw_parsed")
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); n += 1
        print(f"{tid[:8]} run{run} {row['parse_status']} step={row.get('predicted_step')} tok={row.get('usage',{}).get('total_tokens') if row.get('usage') else '-'} {dt:.0f}s", flush=True)
print("wrote", n, "rows to", args.out)
