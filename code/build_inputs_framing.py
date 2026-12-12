"""Controlled framing experiment: one serialization, one output schema (with an explicit no-failure option), two task framings.

Usage: python build_inputs_framing.py <magentic_dataset_dir> <ids.json> <out_dir>
Writes per-trajectory JSON with keys F_MISTAKE and F_UNRECOVERED, each {system, user}.
Everything except the framing sentence is byte-identical between the two conditions.
"""
import json, os, sys, hashlib
src_dir, ids_f, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out_dir, exist_ok=True)
ids = json.load(open(ids_f))

SYSTEM = ("You are an expert reviewer of AI-agent execution logs. You will be given the transcript of a multi-agent run that did not achieve its task, "
          "formatted as one line per step, 'Step N - agent: content', with steps numbered from 1. "
          "Read the whole transcript before answering.\n\n"
          "{FRAMING}\n\n"
          "Three kinds of answer are possible, and you must choose exactly one:\n"
          "(a) You can localize the failure: set step_number to that step and set both no_failure and cannot_localize to false.\n"
          "(b) You conclude, after reading the whole transcript, that the agents did not fail at any step: set no_failure to true, cannot_localize to false, and step_number to -1.\n"
          "(c) You conclude that a failure occurred but you cannot confidently identify the step: set cannot_localize to true, no_failure to false, and step_number to -1.\n\n"
          "Answer with a JSON object and nothing else, in this exact schema:\n"
          "{\"step_number\": <integer step number, or -1>, \"no_failure\": <true or false>, \"cannot_localize\": <true or false>, "
          "\"reason\": \"<two to four sentences explaining your choice, citing step numbers>\"}")
FRAMINGS = {
    "F_MISTAKE":     ("Identify the step at which the agent responsible for the wrong outcome first made a mistake. "
                      "A mistake is an action, statement or decision by an agent that was incorrect at the moment it was made, whether or not it was later corrected. "
                      "Report the earliest such step by the responsible agent."),
    "F_UNRECOVERED": ("Identify the first failure from which the agents did not recover. "
                      "A failure is an action, statement or decision by an agent that was incorrect at the moment it was made. "
                      "A failure is recovered from if a later step corrects it so that it no longer affects the outcome. "
                      "Report the earliest failure that was not recovered from and that therefore led to the unsuccessful outcome."),
}
manifest = []
for tid in sorted(ids):
    events = json.load(open(os.path.join(src_dir, f"{tid}.json")))
    instruction = next((str(e.get("content") or "").strip() for e in events if str(e.get("role") or "").lower() in ("human", "user")), "")
    chat = "\n".join(f"Step {i+1} - {e.get('role','unknown')}: {'' if e.get('content') is None else str(e.get('content'))}" for i, e in enumerate(events))
    user = f"TASK GIVEN TO THE AGENTS:\n{instruction}\n\nTRANSCRIPT ({len(events)} steps):\n{chat}"
    rec = {"trajectory_id": tid, "n_steps": len(events)}
    for k, f in FRAMINGS.items():
        rec[k] = {"system": SYSTEM.replace("{FRAMING}", f), "user": user}
    json.dump(rec, open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False)
    manifest.append({"trajectory_id": tid, "n_steps": len(events), "chars": len(user), "sha_user": hashlib.sha256(user.encode()).hexdigest()[:12]})
json.dump({"framings": FRAMINGS, "system_template": SYSTEM, "items": manifest}, open(os.path.join(out_dir, "_manifest.json"), "w"), indent=1)
print("built", len(manifest), "trajectories; framings differ only in one sentence")
