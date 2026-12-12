#!/usr/bin/env bash
# Gemini 3.8 Flash judge via OpenRouter: AgentRx (3 runs) and Who&When (1 run), both protocols, four jobs in parallel; api_error rows dropped and retried between passes.
cd "$(dirname "$0")/.."   # run from the repository root with OPENAI_API_KEY set to an OpenRouter key; outputs are written to the repository root
G=(--base-url https://openrouter.ai/api/v1 --model google/gemini-3.8-flash --retries 5 --extra '{"reasoning":{"effort":"minimal"}}')
clean() { python3 -I -c "
import json,sys; f=sys.argv[1]
try: L=[l for l in open(f) if json.loads(l).get('parse_status')!='api_error']
except FileNotFoundError: L=[]
open(f,'w').writelines(L); print(f, len(L))" "$1"; }
job() { # inputs out protocol runs seed
  for pass in 1 2 3 4; do python3 -I code/run_judge.py $1 $2 --protocol $3 --runs $4 --seed $5 "${G[@]}" >> log_gemini_$3_$(basename $1).txt 2>&1; clean $2 >> log_gemini.txt; done; }
job data/judge_inputs/agentrx_magentic_44 preds44_A_gemini.jsonl A 3 100 &
job data/judge_inputs/agentrx_magentic_44 preds44_B_gemini.jsonl B 3 100 &
job data/judge_inputs/whowhen_184 ww184_A_gemini.jsonl A 1 700 &
job data/judge_inputs/whowhen_184 ww184_B_gemini.jsonl B 1 700 &
wait; echo GEMINI_DONE >> log_gemini.txt
