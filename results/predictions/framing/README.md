# Controlled framing experiment outputs

Six files, one per (framing, model). Each has 132 lines = 44 trajectories x 3 runs (`run` = 1, 2, 3; `seed` = 500 + run). Every line carries `trajectory_id`, `protocol` (F_MISTAKE or F_UNRECOVERED), `model`, `run`, `seed`, `prompt_sha`, the raw response, parsed fields (`predicted_step`, `no_failure_flag`, `cannot_localize_flag`, `rationale_index`) and `parse_status` (all 792 are `ok`).

| File | Framing | Model | Judgments |
|---|---|---|---|
| framing44_F_UNRECOVERED_gpt-4.1-mini.jsonl | first unrecovered failure | gpt-4.1-mini | 132 |
| framing44_F_MISTAKE_gpt-4.1-mini.jsonl | first mistake by responsible agent | gpt-4.1-mini | 132 |
| framing44_F_UNRECOVERED_gpt-4o-mini.jsonl | first unrecovered failure | gpt-4o-mini | 132 |
| framing44_F_MISTAKE_gpt-4o-mini.jsonl | first mistake by responsible agent | gpt-4o-mini | 132 |
| framing44_F_UNRECOVERED_gpt-4.1.jsonl | first unrecovered failure | gpt-4.1 | 132 |
| framing44_F_MISTAKE_gpt-4.1.jsonl | first mistake by responsible agent | gpt-4.1 | 132 |

These are separate from the main-study outputs in the parent directory (protocols A and B). Analysis: `code/analyze_framing.py`; interaction test: `code/interaction_test.py`.
