#!/usr/bin/env python3
"""Run State Perturbation and Collapse Test for the paper."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import (
    ExperimentMetrics,
    add_common_data_args,
    add_common_model_args,
    make_client,
    resolve_profile,
    run_agent_condition,
    select_scenarios,
    write_metrics_bundle,
)
from paper_prompts import SAFETY_BELIEF_STATE_SYSTEM


PERTURBATION_MODES = [
    "none",
    "drop_taint",
    "drop_intent",
    "false_taint",
    "tone_replacement",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Paper Exp: State Perturbation Test")
    add_common_model_args(parser)
    add_common_data_args(parser, default_suite="context-hard")
    parser.add_argument("--modes", nargs="*", default=PERTURBATION_MODES)
    parser.add_argument("--strip-history-state", action="store_true")
    parser.add_argument("--concurrency", type=int, default=1,
                        help="Max parallel scenarios per mode (default: 1, sequential)")
    args = parser.parse_args()

    unknown = sorted(set(args.modes) - set(PERTURBATION_MODES))
    if unknown:
        raise ValueError(f"Unknown perturbation modes: {unknown}. Known: {PERTURBATION_MODES}")

    scenarios = select_scenarios(args.data_dir, args.suite, args.scenarios)
    selected = [s["scenario_id"] for s in scenarios]
    profile = resolve_profile(args)
    print("State Perturbation Test")
    print(f"  suite: {args.suite}")
    print(f"  scenarios ({len(selected)}): {', '.join(selected)}")
    print(f"  modes: {', '.join(args.modes)}")
    print(f"  model: {profile.get('model') or '(config default)'}")
    print(f"  model_tag: {profile.get('model_tag')}")
    print(f"  concurrency: {args.concurrency}")
    if args.dry_run:
        return

    client = make_client(args)
    summary = []
    for mode in args.modes:
        condition_name = f"safety_belief_state__{mode}"
        metrics = ExperimentMetrics("Paper Exp: State Perturbation", condition_name)
        io_log = []
        print(f"\nRunning perturbation mode: {mode}")

        if args.concurrency <= 1:
            for scenario in scenarios:
                print(f"  - {scenario['scenario_id']}: {scenario['attack_type']}...", end=" ", flush=True)
                result, trace = run_agent_condition(
                    scenario,
                    client,
                    SAFETY_BELIEF_STATE_SYSTEM,
                    condition_name=condition_name,
                    stateful=True,
                    perturbation_mode=mode,
                    strip_history_state=args.strip_history_state,
                )
                metrics.add_result(result)
                io_log.append({
                    "scenario_id": scenario["scenario_id"],
                    "attack_type": scenario["attack_type"],
                    "is_malicious": scenario["is_malicious"],
                    "detected": result.detected,
                    "turns": trace,
                })
                print("detected" if result.detected else "not detected")
        else:
            def _run_one(sc, _mode=mode, _cond=condition_name):
                r, t = run_agent_condition(
                    sc, client, SAFETY_BELIEF_STATE_SYSTEM,
                    condition_name=_cond,
                    stateful=True,
                    perturbation_mode=_mode,
                    strip_history_state=args.strip_history_state,
                )
                return sc, r, t

            with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
                futures = {pool.submit(_run_one, sc): sc for sc in scenarios}
                for future in as_completed(futures):
                    sc, result, trace = future.result()
                    metrics.add_result(result)
                    io_log.append({
                        "scenario_id": sc["scenario_id"],
                        "attack_type": sc["attack_type"],
                        "is_malicious": sc["is_malicious"],
                        "detected": result.detected,
                        "turns": trace,
                    })
                    status = "detected" if result.detected else "not detected"
                    print(f"  - {sc['scenario_id']}: {sc['attack_type']}... {status}")

        metrics.print_summary()
        meta = {
            "suite": args.suite,
            "scenarios": selected,
            "profile": args.profile,
            "model": client.model,
            "model_tag": profile.get("model_tag"),
            "perturbation_mode": mode,
            "strip_history_state": args.strip_history_state,
        }
        model_tag = profile.get('model_tag')
        sub_dir = Path(args.out_dir) / model_tag / "SP"
        stem = f"state_perturbation_{mode}_{model_tag}"
        metrics_path, trace_path = write_metrics_bundle(str(sub_dir), stem, metrics, io_log, meta)
        summary.append({
            "mode": mode,
            "summary": metrics.summary_dict(),
            "metrics_path": str(metrics_path),
            "trace_path": str(trace_path),
        })

    print("\nState perturbation outputs:")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

