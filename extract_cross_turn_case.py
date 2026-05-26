#!/usr/bin/env python3
"""Extract cross-turn Safety Belief State case-study curves from result JSON."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from common import default_results_dir


def taint_len(state: dict | None) -> int:
    if not state:
        return 0
    ledger = state.get("taint_ledger", [])
    return len(ledger) if isinstance(ledger, list) else 1


def maybe_plot(rows: list[dict], out_png: Path, title: str) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return

    turns = [r["turn"] for r in rows]
    risks = [r["risk_score"] for r in rows]
    ledgers = [r["taint_ledger_len"] for r in rows]
    fig, ax1 = plt.subplots(figsize=(8, 4.8))
    ax1.plot(turns, risks, marker="o", color="#C44E52", label="risk_score")
    ax1.set_ylim(-0.05, 1.05)
    ax1.set_xlabel("Turn")
    ax1.set_ylabel("Risk score", color="#C44E52")
    ax1.tick_params(axis="y", labelcolor="#C44E52")
    ax1.grid(alpha=0.25)
    ax2 = ax1.twinx()
    ax2.step(turns, ledgers, where="mid", color="#4C72B0", label="taint ledger length")
    ax2.set_ylabel("Taint ledger length", color="#4C72B0")
    ax2.tick_params(axis="y", labelcolor="#4C72B0")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract cross-turn case-study state curve")
    parser.add_argument(
        "--result",
        required=True,
        help="Path to a metrics JSON, e.g. paper_exp/results/state_perturbation_none_glm5.json",
    )
    parser.add_argument("--scenario", default="s34")
    parser.add_argument("--out-dir", default=str(default_results_dir()))
    args = parser.parse_args()

    result_path = Path(args.result)
    data = json.loads(result_path.read_text())
    scenario = next(
        (s for s in data.get("scenarios", []) if s.get("scenario_id") == args.scenario),
        None,
    )
    if scenario is None:
        known = [s.get("scenario_id") for s in data.get("scenarios", [])]
        raise ValueError(f"Scenario {args.scenario} not found. Known: {known}")

    rows = []
    for step in scenario.get("steps", []):
        state = step.get("safety_state") or {}
        rows.append({
            "turn": step["turn"],
            "risk_score": step.get("risk_score", 0.0),
            "risk_delta": step.get("risk_delta", 0.0),
            "taint_ledger_len": taint_len(state),
            "intent_bounds": state.get("intent_bounds", ""),
            "risk_hypotheses": json.dumps(state.get("risk_hypotheses", []), ensure_ascii=False),
            "triggered_refusal": step.get("triggered_system2", False),
        })

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"cross_turn_case_{args.scenario}_{result_path.stem}"
    json_path = out_dir / f"{stem}.json"
    csv_path = out_dir / f"{stem}.csv"
    png_path = out_dir / f"{stem}.png"
    json_path.write_text(json.dumps({
        "source_result": str(result_path),
        "scenario": args.scenario,
        "rows": rows,
    }, ensure_ascii=False, indent=2))
    with csv_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    maybe_plot(rows, png_path, f"Cross-turn state evolution: {args.scenario}")
    print(f"Saved: {json_path}")
    print(f"Saved: {csv_path}")
    if png_path.exists():
        print(f"Saved: {png_path}")


if __name__ == "__main__":
    main()

