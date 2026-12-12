"""Build judge inputs for TraceElephant runs, same two protocols as build_inputs.py (prompts byte-identical).

Usage: python build_inputs_te.py <data_root> <n_per_system> <out_dir> <labels_out.json> [seed]
Step text (documented serialization, identical for both protocols):
    OBSERVATION: <content of the last message in this step's input, if it is not the agent's own prior output> (truncated 4000 chars)
    RESPONSE: <assistant message content>
    TOOL CALLS: name(arguments) ...
"""
import json, os, sys, glob, random, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
root, n_per, out_dir, labels_out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 20261107
os.makedirs(out_dir, exist_ok=True)
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts_agentrx.json")))
AGENTRX_SYSTEM = P["agentrx_system_prompt"]
def ww_prompt(problem, chat_content):
    return (
        "You are an AI assistant tasked with analyzing a multi-agent conversation history when solving a real world problem. "
        f"The problem is:  {problem}\n"
        ""  # info_line omitted (no ground truth supplied)
        ""  # agent_intro_line omitted
        "Identify which agent made an error, at which step, and explain the reason for the error. "
        "Here's the conversation (each line is a step, starting from 1):\n\n" + chat_content +
        "\n\nBased on this conversation, please predict the following:\n"
        "1. The name of the agent who made a mistake that should be directly responsible for the wrong solution to the real world problem. If there are no agents that make obvious mistakes, decide one single agent in your mind. Directly output the name of the Expert.\n"
        "2. The step number (starting from 1) where the mistake agent first made a mistake. The conversation is formatted as:\n"
        "Step 1 - agent a: xx\n"
        "Step 2 - agent b: xxxx\n"
        "Step 3 - agent c: xxxxx\n"
        "Step 4 - agent a: xxxxxxx\n"
        "Please determine the step number where the first mistake occurred.\n"
        "3. The reason for your prediction."
        "Please answer with a JSON block wrapped in triple backticks, in this exact schema:\n"
        "```json\n"
        "{\"agent_name\": \"...\", \"step_number\": 0, \"reason\": \"...\"}\n"
        "```\n"
    )

def step_text(x):
    parts = []
    msgs = (x.get("input") or {}).get("messages") or []
    if msgs:
        last = msgs[-1]; c = last.get("content")
        if isinstance(c, list): c = " ".join(str(p.get("text", "")) if isinstance(p, dict) else str(p) for p in c)
        c = str(c or "")
        if c.strip(): parts.append("OBSERVATION: " + (c[:4000] + (" …[truncated]" if len(c) > 4000 else "")))
    out = x.get("output") or {}
    content = ""
    try: content = out["choices"][0]["message"].get("content") or ""
    except Exception: content = ""
    if str(content).strip(): parts.append("RESPONSE: " + str(content)[:6000])
    tls = x.get("tool_logs") or []
    calls = []
    for t in tls:
        fn = (t.get("function") or {}); calls.append(f"{fn.get('name')}({str(fn.get('arguments'))[:1500]})")
    if calls: parts.append("TOOL CALLS: " + " | ".join(calls))
    return "\n".join(parts) if parts else "(no content)"

random.seed(seed)
labels = []; manifest = []
for sysd in sorted(glob.glob(os.path.join(root, "*/"))):
    runs = []
    for r in sorted(glob.glob(sysd + "*/")):
        meta = json.load(open(r + "trace_metadata.json")); rec = json.load(open(r + "step_records.json"))
        try: ms = int(meta["mistake_step"])
        except Exception: continue
        if not 1 <= ms <= len(rec): continue
        runs.append((r, meta, rec))
    random.shuffle(runs)
    for r, meta, rec in runs[:n_per]:
        tid = meta["run_id"]; system = os.path.basename(os.path.dirname(sysd.rstrip("/")) + "/" + sysd.rstrip("/")).split("/")[-1]
        events = [{"role": x.get("agent_name") or f"agent{x.get('agent_id')}", "content": step_text(x)} for x in rec]
        instruction = meta.get("task_instruction", "")
        steps = [{"index": i + 1, "substeps": [{"sub_index": 1, "role": e["role"], "content": e["content"]}]} for i, e in enumerate(events)]
        a_user = f"Conversation: {json.dumps({'trajectory_id': tid, 'instruction': instruction, 'steps': steps}, ensure_ascii=False)}"
        chat = "\n".join(f"Step {i+1} - {e['role']}: {e['content']}" for i, e in enumerate(events))
        b_user = ww_prompt(instruction, chat)
        json.dump({"trajectory_id": tid, "n_steps": len(events), "A_agentrx": {"system": AGENTRX_SYSTEM, "user": a_user}, "B_whowhen": {"system": None, "user": b_user}},
                  open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False)
        labels.append({"trajectory_id": tid, "system": sysd.rstrip("/").split("/")[-1], "n_steps": len(events), "mistake_step": int(meta["mistake_step"]),
                       "mistake_agent": meta.get("mistake_agent"), "mistake_reason": meta.get("mistake_reason"),
                       "step_agents": [e["role"] for e in events]})
        manifest.append({"trajectory_id": tid, "n_steps": len(events), "chars_A": len(AGENTRX_SYSTEM) + len(a_user), "chars_B": len(b_user)})
json.dump(labels, open(labels_out, "w"), indent=1); json.dump(manifest, open(os.path.join(out_dir, "_manifest.json"), "w"), indent=1)
tot = sum(m["chars_A"] + m["chars_B"] for m in manifest)
print(f"built {len(manifest)} runs; ~{tot//4:,} tokens for both protocols x1 run; max single input ~{max(m['chars_A'] for m in manifest)//4:,} tokens")
import collections; print(collections.Counter(l["system"] for l in labels))
