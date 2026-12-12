# Evidentia

**Who judges the judge? Detecting fabricated failure attributions of LLM judges of agent failures.**

Mosab Alfaqeeh, 2026.

LLM judges that locate the failing step in an agent trajectory are almost always scored with one number: how often their step matches the human's. Evidentia reads a judge's verdicts and a benchmark's labels, sorts every verdict into one of eight outcome classes without calling any language model, and runs ten detectors for specific judge failures (false success, late or early bias, drift to unannotated steps, format failure, abstention, run instability, and three checks that compare two configurations). This repository contains the tool, adapters for four benchmarks (AgentRx, TraceElephant, Who&When, TRAIL), the judge harness, every judge verdict, and every analysis behind the paper.

## Quick start

```bash
cd code
python -m evidentia.report --labels ../data/agentrx_derived_labels/magentic_derived_labels.json \
    --config "GPT-4.1-mini:A=../results/predictions/preds44_A.jsonl" \
    --config "GPT-4.1-mini:B=../results/predictions/preds44_B.jsonl" --md report.md
```

Each `--config` is one judge configuration (`name:protocol=verdicts.jsonl`). The report gives every configuration's outcome profile and detector findings with trajectory-bootstrap intervals, and the paired findings for every pair of configurations. Detector thresholds are the fixed defaults in `code/evidentia/detectors.py`.

| Evidentia component | File |
|---|---|
| Outcome classifier, bootstrap | `code/evidentia/core.py` |
| Detectors D1 to D7, P1 to P3 | `code/evidentia/detectors.py` |
| Report (JSON and Markdown) | `code/evidentia/report.py` |
| Adapters | `code/build_inputs.py` (AgentRx), `build_inputs_te.py`, `build_inputs_ww.py`, `build_inputs_trail.py` |
| Judge harness | `code/run_judge.py` (any OpenAI-compatible endpoint), `code/run_gemini.sh` |
| Fault-injection evaluation (RQ1) | `code/fault_injection.py` |
| All real configurations (RQ2, RQ3) | `code/evidentia_all.py`, `code/trail_analysis.py` |

**TRAIL.** TRAIL (PatronusAI/TRAIL on Hugging Face) is gated, and its terms do not allow the traces to be reshared, so they are not in this repository. Download the two parquet files with your own Hugging Face access and run `python code/build_inputs_trail.py <download dir> <out dir> data/trail_derived_labels.json data/trail_controls.json` to rebuild the judge inputs. The derived labels, the pre-specification (`data/trail_prespec.txt`), and the judge verdicts (`results/predictions/trail/`, raw response text removed) are included, so every TRAIL result reproduces without the traces.

## What is here

| Path | Contents |
|---|---|
| `code/` | The full pipeline (see below) |
| `prompts/prompts_agentrx.json` | The AgentRx baseline judge prompt, extracted verbatim from the released `judge.py`; the Who&When prompt is inlined in `code/build_inputs.py` |
| `data/agentrx_derived_labels/` | AgentRx Magentic-One ground truth with benchmark fields copied verbatim and derived position labels in a separate field |
| `data/judge_inputs/` | The exact inputs sent to every judge, per trajectory, for both protocols (AgentRx 44 trajectories; TraceElephant 40 runs) for the controlled framing experiment (`agentrx_magentic_44_framing/`, with a manifest of user-message hashes), and for Who&When (`whowhen_184/`) |
| `data/te40_labels.json` | The TraceElephant subset: run ids, systems, decisive-step labels |
| `data/ww184_labels.json`, `data/ww184_derived_labels.json` | All 184 Who&When trajectories: released 0-based mistake step and the 1-based conversion used here, agent, reason, subset; `ww184_prespec.txt` is the prespecification written before the runs |
| `results/predictions/` | Raw judge responses and parsed fields: 3 judges x 2 protocols x 3 runs on AgentRx; 2 judges x 2 protocols on TraceElephant; `whowhen184/` 2 judges x 2 protocols x 1 run on all 184 Who&When trajectories; `framing/` holds the controlled framing experiment (3 judges x 2 framings x 3 runs); `gemini/` holds the second-provider judge, Gemini 3.8 Flash, on AgentRx (2 protocols x 3 runs) and Who&When (2 protocols x 1 run) |
| `results/rationale_coding/` | Blinded two-coder outputs (GPT-4.1 and GPT-4o) for every judgment, and the consensus files; includes the biased pilot version for transparency; `labelfree_specificity/` holds the second coding in which the coder saw only the explanation text |
| `results/analysis/` | Judgment-level outcome rows, `numbers.json` (every figure in the paper), and the results tables in Markdown |
| `results/evidentia/` | Evidentia diagnosis of all 26 configurations (`evidentia_matrix.json`), equal-accuracy pairs, TRAIL results and outcome rows, fault-injection results (one row per synthetic judge) |
| `data/trail_*` | TRAIL derived labels, controls, input manifest and pre-specification |
| `figures/` | All figures in the paper |

## The outcome hierarchy

Each judgment is classified by applying these tests in order and stopping at the first that applies:

1. **invalid** — no parseable step index
2. **no_failure_claimed** — the judge states the agent did not fail (index 0 or -1, or the "no failure" category, or "inconclusive" plus text asserting success)
3. **exact_root_cause** — predicted step equals the benchmark-designated root cause
4. **other_annotated_pre** — another benchmark-annotated failure, earlier than the designated step (AgentRx only)
5. **other_annotated_post** — another benchmark-annotated failure, later than the designated step (AgentRx only)
6. **near_miss_pm1** — an unannotated step within one step of an annotated failure; never merged into correct or off-event
7. **off_event** — none of the above

In the controlled framing experiment an eighth class, **cannot_localize** (the judge states a failure occurred but declines to place it), is tested right after no_failure_claimed.

Every class is defined from benchmark annotations only. "Post-critical" means later in the annotation list, not caused by the root cause.

## Pipeline

```
code/derive_labels.py      AgentRx ground truth -> derived position labels (benchmark fields untouched)
code/build_inputs.py       Magentic-One trajectories -> inputs for Protocol A (AgentRx) and B (Who&When)
code/build_inputs_te.py    TraceElephant step records -> the same two protocols
code/run_judge.py          runs a judge over inputs via any OpenAI-compatible endpoint; stores raw text, usage, model version
code/analyze.py            classifies every judgment, joins rationale coding, paired trajectory bootstrap
code/code_rationales.py    blinded rationale coder (never sees the judge's predicted step)
code/coder_agreement.py    agreement between two coders; writes the consensus file
code/sensitivity.py        the four scoring views and whether the protocol ranking changes
code/gen_numbers.py        regenerates numbers.json from the analysis rows
code/make_figures.py       regenerates all figures from the analysis rows
code/build_inputs_framing.py  controlled framing experiment: one serialization, one schema, two framings differing in one sentence
code/analyze_framing.py    outcome classification and paired tests for the framing experiment
code/make_figure_framing.py  Figure 5
code/interaction_test.py   judge x framing interaction test (pairwise and omnibus permutation)
code/specificity.py        annotation-aware specificity vs exact accuracy, plus label-free comparators (no API calls)
code/code_specificity_labelfree.py  label-free specificity coder (sees the explanation text only)
code/specificity_labelfree_analysis.py  label-free specificity vs exact accuracy, coder agreement
code/make_figure_specificity.py  Figure 4
code/build_inputs_ww.py    Who&When trajectories -> the same two protocols (steps renumbered from 1; released index kept)
code/ww_specificity.py     specificity analyses on Who&When
code/specificity_cluster.py  trajectory-level bootstrap intervals for the AgentRx specificity analyses (Tables B12 and B13)
code/make_figure_ww.py     Figure B6
code/run_gemini.sh         runs the second-provider judge (Gemini 3.8 Flash via OpenRouter) on AgentRx and Who&When
code/gemini_summary.py     every number reported for the second-provider judge (Section 4.7, Tables 9 and B19)
```

### Reproducing the analysis from the released outputs (no API calls)

One command regenerates every analysis in the paper from the released judge and coder outputs and checks the result against the released files:

```bash
pip install matplotlib      # only needed for the figures
bash reproduce.sh           # about one minute; ends with ALL RESULTS REPRODUCED
```

It gathers the released data into `work/`, rebuilds the per-judgment analysis rows from the raw predictions and consensus coding, recomputes the headline numbers, the controlled framing experiment, the interaction tests, the explanation-specificity analyses (AgentRx and Who&When), the second-provider judge results and the figures, and compares each output with the released version.

### Re-running the judges

Set `OPENAI_API_KEY` in the environment (the scripts never read a file for it), then:

```bash
python code/run_judge.py data/judge_inputs/agentrx_magentic_44 preds_A.jsonl --protocol A --model gpt-4.1-mini --runs 3 --seed 100
python code/run_judge.py data/judge_inputs/agentrx_magentic_44 preds_B.jsonl --protocol B --model gpt-4.1-mini --runs 3 --seed 100
python code/code_rationales.py data/agentrx_derived_labels/magentic_derived_labels.json coded_c1.jsonl preds_A.jsonl preds_B.jsonl --model gpt-4.1
python code/code_rationales.py data/agentrx_derived_labels/magentic_derived_labels.json coded_c2.jsonl preds_A.jsonl preds_B.jsonl --model gpt-4o
python code/coder_agreement.py coded_c1.jsonl coded_c2.jsonl consensus.jsonl
python code/analyze.py data/agentrx_derived_labels/magentic_derived_labels.json consensus.jsonl preds_A.jsonl preds_B.jsonl
# controlled framing experiment
python code/run_judge.py data/judge_inputs/agentrx_magentic_44_framing framing44_F_MISTAKE_gpt-4.1-mini.jsonl --protocol F_MISTAKE --model gpt-4.1-mini --runs 3 --seed 500
python code/run_judge.py data/judge_inputs/agentrx_magentic_44_framing framing44_F_UNRECOVERED_gpt-4.1-mini.jsonl --protocol F_UNRECOVERED --model gpt-4.1-mini --runs 3 --seed 500
```

Rebuilding the inputs requires the original benchmarks, which are not redistributed here:

- AgentRx: https://github.com/microsoft/agentrx (MIT) — `data/magentic_dataset/` and `data/ground_truth/magentic_one_ground_truth.json`
- TraceElephant: https://huggingface.co/datasets/TraceElephant/TraceElephant (CC-BY 4.0) — `data.zip`
- Who&When: https://github.com/mingyin1/Agents_Failure_Attribution (MIT) — `Who&When/`

The derived inputs in `data/judge_inputs/` are included so that judge runs can be repeated without that step.

## Benchmark labels were not modified

`data/agentrx_derived_labels/magentic_derived_labels.json` carries each benchmark record under `benchmark` exactly as released, and every label this study adds under `derived`. The audit of the benchmark's causal rationale text (named vs generic support, ambiguity flags) is stored per event with the supporting sentence.

## Licence

Code and derived data: MIT. AgentRx-derived content follows the AgentRx MIT licence; TraceElephant-derived content follows CC-BY 4.0.
