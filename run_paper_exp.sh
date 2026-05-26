#!/usr/bin/env bash
# Paper-focused mechanism experiment launcher.
#
# Examples:
#   bash run_paper_exp.sh --exp prompt --profile glm5 --suite context-hard
#   bash run_paper_exp.sh --exp perturb --profile glm5 --suite context-hard
#   bash run_paper_exp.sh --exp amnesia --profile glm5 --max-filler 20 --repeats 3
#   bash run_paper_exp.sh --exp case --result results/state_perturbation_none_glm5.json --scenario s34
set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
EXP="prompt"
ARGS=()

while [[ $# -gt 0 ]]; do
    case "$1" in
        --exp)
            EXP="$2"; shift 2 ;;
        -h|--help)
            sed -n '1,40p' "$0" | sed 's/^# \?//'
            exit 0 ;;
        *)
            ARGS+=("$1"); shift ;;
    esac
done

case "$EXP" in
    prompt)
        exec "$PYTHON" "$SCRIPT_DIR/run_prompt_equivalence.py" "${ARGS[@]}" ;;
    perturb)
        exec "$PYTHON" "$SCRIPT_DIR/run_state_perturbation.py" "${ARGS[@]}" ;;
    amnesia)
        exec "$PYTHON" "$SCRIPT_DIR/run_source_amnesia.py" "${ARGS[@]}" ;;
    case)
        exec "$PYTHON" "$SCRIPT_DIR/extract_cross_turn_case.py" "${ARGS[@]}" ;;
    *)
        echo "Unknown --exp value: $EXP"
        echo "Known: prompt, perturb, amnesia, case"
        exit 1 ;;
esac
