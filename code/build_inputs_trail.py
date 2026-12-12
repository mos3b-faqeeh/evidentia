"""Build judge inputs for TRAIL (Deshpande et al. 2025; PatronusAI/TRAIL on Hugging Face), same two protocols as the
other benchmarks (prompts unchanged).

Usage: python build_inputs_trail.py <dir with TRAIL parquet files> <out_dir> <derived_labels_out.json> <controls_out.json>

Rules fixed before any judge was run (also in data/trail_prespec.txt):
 * Steps. A TRAIL trace is a tree of OpenTelemetry spans. Steps are the spans in depth-first (execution) order, numbered
   from 1, after dropping pure wrapper spans that carry no input or output text (main, get_examples_to_answer,
   answer_single_question, create_agent_hierarchy, create_agent, process_item). No annotated error lies on a dropped span.
 * Step text. What the step produced: the model's output message for a model call, the tool input and output for a tool
   call, the output value otherwise. Each step's text is cut to its first 3,000 characters. The full conversation history
   that every model call re-sends is not repeated, which is what brings a trace from about a million characters to a size
   every judge can read.
 * Agent label. The nearest enclosing agent (CodeAgent = manager, ToolCallingAgent = search agent) and the span name.
 * Annotated events. Every annotated error is an event on the step of its span. A step with several errors is one event.
 * Root cause. TRAIL marks no single root cause. We designate the earliest error of HIGH impact; if a trace has no HIGH
   impact error, its earliest error. Earlier, lower-impact errors are pre-critical events; later errors are post-critical.
   Sensitivity rule: the earliest error of any impact.
 * Traces with no annotated error (4) are not scored for localization; they are kept as controls, on which
   "no failure" is the correct verdict.
"""
import json, os, re, sys, glob, hashlib
import pandas as pd
here = os.path.dirname(os.path.abspath(__file__))
src, out_dir, derived_out, controls_out = sys.argv[1:5]
os.makedirs(out_dir, exist_ok=True)
AGENTRX_SYSTEM = json.load(open(os.path.join(here, "..", "prompts", "prompts_agentrx.json")))["agentrx_system_prompt"]
srcl = open(os.path.join(here, "build_inputs_te.py")).read()
exec(srcl[srcl.index("def ww_prompt"):srcl.index("def step_text")])
WRAPPERS = {"main", "get_examples_to_answer", "answer_single_question", "create_agent_hierarchy", "create_agent", "process_item"}
CUT = 3000

def lenient_json(s):
    try: return json.loads(s)
    except Exception: return json.loads(re.sub(r",\s*([\]}])", r"\1", s))   # some released label files have trailing commas

def flatten(span, agent, out):
    name = span["span_name"]
    if name.endswith("Agent.run"): agent = name.split(".")[0]
    out.append((span, agent))
    for c in span.get("child_spans", []): flatten(c, agent, out)
    return out

def step_text(span):
    a = span.get("span_attributes", {}); name = span["span_name"]
    if "llm.output_messages.0.message.content" in a: t = str(a["llm.output_messages.0.message.content"])
    elif name.endswith("Tool"): t = f"input: {a.get('input.value', '')}\noutput: {a.get('output.value', '')}"
    else: t = str(a.get("output.value") or a.get("input.value") or "")
    return t[:CUT]

def task_text(spans):
    for s, _ in spans:
        if s["span_name"].endswith("Agent.run"):
            v = s.get("span_attributes", {}).get("input.value", "")
            try: return str(json.loads(v).get("task", v))[:4000]
            except Exception: return str(v)[:4000]
    return ""

derived, controls, manifest = [], [], []
for f in sorted(glob.glob(os.path.join(src, "*.parquet"))):
    split = "gaia" if os.path.basename(f).startswith("gaia") else "swe"
    d = pd.read_parquet(f)
    for tr, lb in zip(d["trace"], d["labels"]):
        t = json.loads(tr); L = lenient_json(lb); tid = f"trail_{split}_{t['trace_id'][:12]}"
        allspans = [x for s in t["spans"] for x in flatten(s, "system", [])]
        err_spans = {e["location"] for e in L.get("errors", [])}
        spans = [(s, a) for s, a in allspans if s["span_name"] not in WRAPPERS or s["span_id"] in err_spans]
        idx = {s["span_id"]: i + 1 for i, (s, _) in enumerate(spans)}
        events_txt = [{"role": f"{a} / {s['span_name']}", "content": step_text(s)} for s, a in spans]
        instruction = task_text(allspans)
        steps = [{"index": i + 1, "substeps": [{"sub_index": 1, "role": e["role"], "content": e["content"]}]} for i, e in enumerate(events_txt)]
        a_user = f"Conversation: {json.dumps({'trajectory_id': tid, 'instruction': instruction, 'steps': steps}, ensure_ascii=False)}"
        chat = "\n".join(f"Step {i+1} - {e['role']}: {e['content']}" for i, e in enumerate(events_txt))
        b_user = ww_prompt(instruction, chat)
        errs = [e for e in L.get("errors", []) if e["location"] in idx]
        rec = {"trajectory_id": tid, "n_steps": len(events_txt), "A_agentrx": {"system": AGENTRX_SYSTEM, "user": a_user}, "B_whowhen": {"system": None, "user": b_user}}
        if not errs:
            controls.append({"trajectory_id": tid, "split": split, "n_steps": len(events_txt)})
            json.dump(rec, open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False); continue
        json.dump(rec, open(os.path.join(out_dir, f"{tid}.json"), "w"), ensure_ascii=False)
        by_step = {}
        for e in errs: by_step.setdefault(idx[e["location"]], []).append(e)
        high = [s for s, es in by_step.items() if any(e.get("impact") == "HIGH" for e in es)]
        rc = min(high) if high else min(by_step); rc_any = min(by_step)
        for k, (step, es) in enumerate(sorted(by_step.items())):
            pos = "root_cause" if step == rc else ("pre_critical" if step < rc else "post_critical")
            derived.append({"trajectory_id": tid,
                            "benchmark": {"failure_id": str(k + 1), "step_number": step, "failed_agent": spans[step - 1][1],
                                          "failure_category": "; ".join(sorted({e["category"] for e in es})),
                                          "impact": sorted({e.get("impact") for e in es}), "step_reason": " | ".join(e.get("description", "") for e in es)[:2000]},
                            "benchmark_root_cause_step": rc, "root_cause_step_any_impact": rc_any,
                            "derived": {"position": pos, "split": split, "n_errors_on_step": len(es)}})
        manifest.append({"trajectory_id": tid, "split": split, "n_steps": len(events_txt), "n_events": len(by_step), "chars_A": len(AGENTRX_SYSTEM) + len(a_user), "chars_B": len(b_user)})
json.dump(derived, open(derived_out, "w"), indent=1); json.dump(controls, open(controls_out, "w"), indent=1)
json.dump(manifest, open(os.path.join(out_dir, "_manifest.json"), "w"), indent=1)
tot = sum(m["chars_A"] + m["chars_B"] for m in manifest)
print(f"built {len(manifest)} scored traces + {len(controls)} controls; ~{tot//4:,} tokens for both protocols x1 run; "
      f"max single input ~{max(max(m['chars_A'], m['chars_B']) for m in manifest)//4:,} tokens; events per trace median "
      f"{sorted(m['n_events'] for m in manifest)[len(manifest)//2]}")
