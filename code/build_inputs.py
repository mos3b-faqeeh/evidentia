"""Build judge inputs for Magentic-One trajectories in both protocols.

Usage: python build_inputs.py <magentic_dataset_dir> <trajectory_ids.json|all> <out_dir>

Protocol A (AgentRx all-at-once baseline): system = prompts_agentrx.json; user = "Conversation: <IR JSON>"
    IR = {"trajectory_id", "instruction", "steps":[{"index": i (1-based), "substeps":[{"sub_index":1,"role","content"}]}]}
    (mirrors agentrx.ir.trajectory_ir.magentic_ir verbatim)
Protocol B (Who&When all-at-once): single user message built as in TraceElephant/trace_locate/lib/utils.py
    _build_all_at_once_prompt, WITHOUT ground-truth answer and WITHOUT agent-system intro (protocol decision, logged).
    chat_content = "Step i - <role>: <content>" lines, 1-based.
"""
import json, os, sys, glob, hashlib

src_dir, ids_arg, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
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

if ids_arg == "all":
    ids = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(src_dir, "*.json")) if not os.path.basename(p).startswith(("steps_by_id", "magentic_count"))]
else:
    ids = json.load(open(ids_arg))

manifest = []
for tid in sorted(ids):
    events = json.load(open(os.path.join(src_dir, f"{tid}.json")))
    assert isinstance(events, list)
    instruction = next((str(e.get("content") or "").strip() for e in events if str(e.get("role") or "").lower() in ("human", "user")), "")
    steps = [{"index": i + 1, "substeps": [{"sub_index": 1, "role": str(e.get("role") or "unknown"), "content": "" if e.get("content") is None else str(e.get("content"))}]} for i, e in enumerate(events)]
    ir = {"trajectory_id": tid, "instruction": instruction, "steps": steps}
    a_user = f"Conversation: {json.dumps(ir, ensure_ascii=False)}"
    chat = "\n".join(f"Step {i+1} - {e.get('role','unknown')}: {'' if e.get('content') is None else str(e.get('content'))}" for i, e in enumerate(events))
    b_user = ww_prompt(instruction, chat)
    rec = {
        "trajectory_id": tid, "n_steps": len(events),
        "A_agentrx": {"system": AGENTRX_SYSTEM, "user": a_user},
        "B_whowhen": {"system": None, "user": b_user},
    }
    json.dump(rec, open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False)
    manifest.append({"trajectory_id": tid, "n_steps": len(events), "chars_A": len(AGENTRX_SYSTEM) + len(a_user), "chars_B": len(b_user),
                     "sha_A": hashlib.sha256((AGENTRX_SYSTEM + a_user).encode()).hexdigest()[:12], "sha_B": hashlib.sha256(b_user.encode()).hexdigest()[:12]})
json.dump(manifest, open(os.path.join(out_dir, "_manifest.json"), "w"), indent=1)
tot = sum(m["chars_A"] + m["chars_B"] for m in manifest)
print(f"built {len(manifest)} trajectories; total chars both protocols = {tot:,}  (~{tot//4:,} tokens)")
for m in manifest: print(f"  {m['trajectory_id'][:8]} steps={m['n_steps']:4d} charsA={m['chars_A']:8,d} charsB={m['chars_B']:8,d}")
