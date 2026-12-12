"""Build judge inputs for the Who&When benchmark (Zhang et al. 2025), same two protocols as build_inputs.py (prompts byte-identical).
Usage: python build_inputs_ww.py <Who&When dir> <out_dir> <labels_out.json> <derived_labels_out.json>
Steps are numbered from 1 in both protocols; Who&When's mistake_step is a 0-based index into `history`, so the
1-based label is mistake_step + 1. Both are stored. Agent label per step: `name` (Algorithm-Generated) or `role` (Hand-Crafted),
as in the benchmark's own loader. The ground-truth answer is not supplied to the judge.
"""
import json, os, sys, glob, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src, out_dir, labels_out, derived_out = sys.argv[1:5]
os.makedirs(out_dir, exist_ok=True)
P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts_agentrx.json"))); AGENTRX_SYSTEM = P["agentrx_system_prompt"]
import importlib.util
spec = importlib.util.spec_from_file_location("bte", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_inputs_te.py"))
# reuse ww_prompt by reading its source (build_inputs_te.py runs on import, so copy the function text instead)
srcl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_inputs_te.py")).read()
start = srcl.index("def ww_prompt"); end = srcl.index("def step_text"); exec(srcl[start:end])
labels = []; derived = []; manifest = []
for sub, agent_key in (("Algorithm-Generated", "name"), ("Hand-Crafted", "role")):
    for f in sorted(glob.glob(os.path.join(src, sub, "*.json")), key=lambda x: int(os.path.basename(x)[:-5])):
        d = json.load(open(f)); h = d["history"]; tid = f"ww_{sub.split('-')[0].lower()}_{os.path.basename(f)[:-5]}"
        events = [{"role": str(e.get(agent_key) or e.get("role") or "Unknown Agent"), "content": "" if e.get("content") is None else str(e.get("content"))} for e in h]
        instruction = d.get("question", "")
        steps = [{"index": i + 1, "substeps": [{"sub_index": 1, "role": e["role"], "content": e["content"]}]} for i, e in enumerate(events)]
        a_user = f"Conversation: {json.dumps({'trajectory_id': tid, 'instruction': instruction, 'steps': steps}, ensure_ascii=False)}"
        chat = "\n".join(f"Step {i+1} - {e['role']}: {e['content']}" for i, e in enumerate(events))
        b_user = ww_prompt(instruction, chat)
        json.dump({"trajectory_id": tid, "n_steps": len(events), "A_agentrx": {"system": AGENTRX_SYSTEM, "user": a_user}, "B_whowhen": {"system": None, "user": b_user}}, open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False)
        ms0 = int(d["mistake_step"]); ms1 = ms0 + 1
        labels.append({"trajectory_id": tid, "system": sub, "level": d.get("level"), "n_steps": len(events), "mistake_step_0based_benchmark": ms0, "mistake_step": ms1, "mistake_agent": d.get("mistake_agent"), "mistake_reason": d.get("mistake_reason"), "step_agents": [e["role"] for e in events]})
        derived.append({"trajectory_id": tid, "benchmark": {"failure_id": "1", "step_number": ms1, "failed_agent": d.get("mistake_agent"), "failure_category": "(first mistake; Who&When)", "step_reason": d.get("mistake_reason"), "category_reason": "", "mistake_step_as_released_0based": ms0},
                        "benchmark_root_cause_failure_id": 1, "benchmark_root_cause_step": ms1, "benchmark_rationale": d.get("mistake_reason"), "derived": {"position": "root_cause", "rationale_support": "n/a", "evidence": [], "flags": [], "system": sub}})
        manifest.append({"trajectory_id": tid, "n_steps": len(events), "chars_A": len(AGENTRX_SYSTEM) + len(a_user), "chars_B": len(b_user), "sha_B": hashlib.sha256(b_user.encode()).hexdigest()[:12]})
json.dump(labels, open(labels_out, "w"), indent=1); json.dump(derived, open(derived_out, "w"), indent=1); json.dump(manifest, open(os.path.join(out_dir, "_manifest.json"), "w"), indent=1)
tot = sum(m["chars_A"] + m["chars_B"] for m in manifest)
print(f"built {len(manifest)} runs; ~{tot//4:,} tokens for both protocols x1 run; max single input ~{max(m['chars_A'] for m in manifest)//4:,} tokens")
