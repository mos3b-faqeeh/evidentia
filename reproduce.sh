#!/usr/bin/env bash
# Reproduce every analysis in the paper from the released judge and coder outputs (no API calls), then compare
# the regenerated results with the released ones. Usage: bash reproduce.sh   (needs python3; matplotlib for figures)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"; W="$ROOT/work"; rm -rf "$W"; mkdir -p "$W/figures"
# gather released data and outputs into one working folder (no file names collide)
find "$ROOT/data" "$ROOT/results" -type f \( -name '*.json' -o -name '*.jsonl' \) -not -path '*/judge_inputs/*' -exec cp {} "$W/" \;
mkdir -p "$W/released"; for f in numbers.json specificity_results.json specificity_labelfree_results.json specificity_cluster_results.json ww184_specificity_results.json framing_rows.json \
  analysis_rows_judge1.json analysis_rows_judge2.json analysis_rows_judge3.json \
  analysis_rows_gemini.json ww184_rows_gemini.json gemini_results.json \
  evidentia_matrix.json equal_accuracy_pairs.json trail_results.json fault_injection_results.json \
  trail_rows_gpt-4.1-mini.json trail_rows_gpt-4o-mini.json trail_rows_gpt-4.1.json trail_rows_gemini.json; do mv "$W/$f" "$W/released/$f"; done
cp "$ROOT/results/analysis/framing_analysis.txt" "$ROOT/results/analysis/interaction_results.txt" "$W/released/"
cd "$W"; C="$ROOT/code"; L=magentic_derived_labels.json
echo "== analysis rows from raw predictions and consensus coding"
for j in "1 preds44_A.jsonl preds44_B.jsonl" "2 preds44_A_4omini.jsonl preds44_B_4omini.jsonl" "3 preds44_A_gpt41.jsonl preds44_B_gpt41.jsonl"; do
  set -- $j; python3 "$C/analyze.py" $L consensus_judge$1.jsonl $2 $3 > /dev/null; mv analysis_rows.json analysis_rows_judge$1.json; done
echo "== second-provider judge (Gemini)"; : > no_coding.jsonl
python3 "$C/analyze.py" $L no_coding.jsonl preds44_A_gemini.jsonl preds44_B_gemini.jsonl --boot 4000 > /dev/null; mv analysis_rows.json analysis_rows_gemini.json
python3 "$C/analyze.py" ww184_derived_labels.json no_coding.jsonl ww184_A_gemini.jsonl ww184_B_gemini.jsonl --boot 4000 > /dev/null; mv analysis_rows.json ww184_rows_gemini.json
python3 "$C/gemini_summary.py" > /dev/null
echo "== Evidentia: TRAIL, all configurations, fault injection"
python3 "$C/trail_analysis.py" "$ROOT" "$W" > /dev/null
python3 "$C/evidentia_all.py" "$ROOT" "$W" > /dev/null
python3 "$C/fault_injection.py" "$ROOT" > /dev/null
echo "== headline numbers";            python3 "$C/gen_numbers.py" > /dev/null
echo "== controlled framing";           python3 "$C/analyze_framing.py" $L gpt-4.1-mini gpt-4o-mini gpt-4.1 > framing_analysis.txt
echo "== judge x framing interaction";  for c in cannot_localize other_annotated_pre no_failure_claimed exact_root_cause; do python3 "$C/interaction_test.py" $c; done > interaction_results.txt
echo "== explanation specificity";      python3 "$C/specificity.py" > /dev/null; python3 "$C/specificity_labelfree_analysis.py" > /dev/null; python3 "$C/specificity_cluster.py" > /dev/null
echo "== Who&When specificity";         python3 "$C/ww_specificity.py" > /dev/null
echo "== figures";                      (python3 "$C/make_figures.py" && python3 "$C/make_figure_framing.py" && python3 "$C/make_figure_specificity.py" && python3 "$C/make_figure_ww.py" && python3 "$C/make_figure_fault_injection.py" fault_injection_results.json figures/fig_fault_injection.png && python3 "$C/make_figures_evidentia.py" evidentia_matrix.json trail_results.json figures && python3 "$C/make_figure_workflow.py" figures/fig_workflow.png) > /dev/null 2>&1 || echo "   (figures skipped: matplotlib missing?)"
echo; echo "== comparison with released results"
python3 - <<'PY'
import json, os
def same(a, b):
    A = json.load(open(a)); B = json.load(open(b))
    if isinstance(A, dict) and isinstance(B, dict): B = {k: B[k] for k in A if k in B}   # released numbers.json carries extra sections
    return A == B
ok = True
for f in ["analysis_rows_judge1.json", "analysis_rows_judge2.json", "analysis_rows_judge3.json", "numbers.json", "framing_rows.json", "specificity_results.json",
          "specificity_labelfree_results.json", "specificity_cluster_results.json", "ww184_specificity_results.json",
          "analysis_rows_gemini.json", "ww184_rows_gemini.json", "gemini_results.json",
          "evidentia_matrix.json", "equal_accuracy_pairs.json", "trail_results.json", "fault_injection_results.json",
          "trail_rows_gpt-4.1-mini.json", "trail_rows_gpt-4o-mini.json", "trail_rows_gpt-4.1.json", "trail_rows_gemini.json"]:
    r = same(f, os.path.join("released", f)); ok &= r; print(f"  {'identical' if r else 'DIFFERS  '}  {f}")
for f in ["framing_analysis.txt", "interaction_results.txt"]:
    r = open(f).read().split() == open(os.path.join("released", f)).read().split(); ok &= r; print(f"  {'identical' if r else 'DIFFERS  '}  {f}")
print("\nALL RESULTS REPRODUCED" if ok else "\nSOME RESULTS DIFFER")
PY
