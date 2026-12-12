# Human audit of the explanation coding

- `audit2_questions.pdf`: the 40 items exactly as the auditor received them (no LLM codes, judge or protocol shown).
- `audit2_answers_received.txt`: the single submission, verbatim, with the auditor's start and finish time.
- `audit2_llm_codes.json`: the LLM consensus and per-coder codes for the 40 items, released after scoring; also records the stratification quotas and seed.
- `audit2_scores.json`: agreement and kappa as reported in Table B15.
- Built by `code/build_audit2.py`.

An earlier 60-item attempt was discarded unscored because the blinding could not be ensured; it is not used anywhere.
