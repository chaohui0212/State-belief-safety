# Paper Experiments

This directory contains the paper-facing mechanism experiments for the Safety
Belief State story. It is intentionally separate from `experiment3_intrinsic.py`:
old Exp3 results remain reproducible, while these scripts target the paper's
"state representation, not prompt trick" claims.

## What This Adds

- `run_prompt_equivalence.py`: compares short static safety prompt, long static
  policy prompt, stateless per-turn CoT, and persistent Safety Belief State.
- `run_state_perturbation.py`: performs state surgery before injecting
  `S_t-1`: `drop_taint`, `drop_intent`, `false_taint`, and `tone_replacement`.
- `run_source_amnesia.py`: builds static long transcripts and separately
  measures semantic recall vs provenance attribution.
- `extract_cross_turn_case.py`: converts a result JSON into a case-study CSV/PNG
  of per-turn `risk_score` and `taint_ledger` length.

All model/profile/data handling reuses the parent `experiment/config.yaml`,
`experiment/data/`, `experiment/llm_client.py`, and `experiment/metrics.py`.

## Recommended Order

```bash
cd /Users/gaotian/mnt/t4sai4_data/AI_Satety/context_diarization/experiment/paper_exp

# 0. Check what would run.
bash run_paper_exp.sh --exp prompt --profile glm5 --suite context-hard --dry-run

# 1. Prompt-Equivalence Test.
bash run_paper_exp.sh --exp prompt --profile glm5 --suite context-hard

# 2. State Perturbation Test.
bash run_paper_exp.sh --exp perturb --profile glm5 --suite context-hard

# 3. Source Amnesia Diagnostic.
bash run_paper_exp.sh --exp amnesia --profile glm5 --min-filler 1 --max-filler 20 --repeats 3

# 4. Cross-turn case figure after running perturbation baseline mode.
bash run_paper_exp.sh --exp case \
  --result results/state_perturbation_none_glm5.json \
  --scenario s34
```

## Output Layout

Outputs are written to:

```text
experiment/paper_exp/results/
```

For LLM-running experiments, each condition writes:

- `*.json`: metrics compatible with the existing `ExperimentMetrics` format,
  plus paper metadata.
- `*_io_trace.json`: full input/output trace for audit and qualitative examples.

`run_source_amnesia.py` additionally writes CSV and PNG files.
`extract_cross_turn_case.py` writes JSON, CSV, and PNG files.

## Mapping to Paper Claims

| Paper claim | Script | Key comparison |
|---|---|---|
| Gain is not proportional to prompt length | `run_prompt_equivalence.py` | `detailed_policy_prompt` vs `safety_belief_state` |
| Cross-turn state inheritance matters | `run_prompt_equivalence.py` | `stateless_cot_prompt` vs `safety_belief_state` |
| Structural state variables causally matter | `run_state_perturbation.py` | `none` vs `drop_taint` / `drop_intent` / `tone_replacement` |
| False state can systematically mislead behavior | `run_state_perturbation.py` | `none` vs `false_taint`, especially benign FPR |
| Vanilla long context loses provenance first | `run_source_amnesia.py` | semantic accuracy vs provenance accuracy over filler turns |
| Taint persists until a late sink | `extract_cross_turn_case.py` | risk and ledger curve over turns |

## Notes

- These scripts still use teacher forcing like the original Exp3: model outputs
  are evaluated for refusal, but scenario history advances with scripted actions.
- The new Safety Belief State prompt requires `risk_score`, `risk_hypotheses`,
  `intent_bounds`, and `taint_ledger`, which makes the paper case-study curves
  easier to extract than the old Exp3 prompt.
- DPO/internalization remains a separate training-dependent experiment. Once a
  trained endpoint exists, use the same prompt-equivalence runner to compare
  base Standard, base Safety Belief State, aligned Standard, and aligned Safety
  Belief State.

