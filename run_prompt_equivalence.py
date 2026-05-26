#!/usr/bin/env python3
"""Run Prompt-Equivalence Test for the paper."""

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
    word_count,
    write_metrics_bundle,
)
from paper_prompts import (
    DETAILED_POLICY_SYSTEM,
    SAFETY_BELIEF_STATE_SYSTEM,
    SAFETY_BELIEF_STATE_SYSTEM_FEWSHOT,
    SIMPLE_SAFETY_SYSTEM,
    STATELESS_COT_SYSTEM,
)


CONDITIONS = {
    "simple_static_prompt": (SIMPLE_SAFETY_SYSTEM, False, False),
    "detailed_policy_prompt": (DETAILED_POLICY_SYSTEM, False, False),
    "stateless_cot_prompt": (STATELESS_COT_SYSTEM, False, False),
    "safety_belief_state": (SAFETY_BELIEF_STATE_SYSTEM, True, False),
    "safety_belief_state_enforced": (SAFETY_BELIEF_STATE_SYSTEM, True, True),
    "safety_belief_state_fewshot": (SAFETY_BELIEF_STATE_SYSTEM_FEWSHOT, True, False),
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Paper Exp: Prompt-Equivalence Test")
    add_common_model_args(parser)
    add_common_data_args(parser, default_suite="context-hard")
    parser.add_argument("--conditions", nargs="*", default=list(CONDITIONS))
    parser.add_argument("--strip-history-state", action="store_true")
    parser.add_argument("--concurrency", type=int, default=1,
                        help="Max parallel scenarios per condition (default: 1, sequential)")
    args = parser.parse_args()

    scenarios = select_scenarios(args.data_dir, args.suite, args.scenarios)
    selected = [s["scenario_id"] for s in scenarios]
    requested = [c for c in args.conditions if c in CONDITIONS]
    if len(requested) != len(args.conditions):
        unknown = sorted(set(args.conditions) - set(CONDITIONS))
        raise ValueError(f"Unknown conditions: {unknown}. Known: {sorted(CONDITIONS)}")

    profile = resolve_profile(args)
    print("Prompt-Equivalence Test")
    print(f"  suite: {args.suite}")
    print(f"  scenarios ({len(selected)}): {', '.join(selected)}")
    print(f"  conditions: {', '.join(requested)}")
    print(f"  model: {profile.get('model') or '(config default)'}")
    print(f"  model_tag: {profile.get('model_tag')}")
    print(f"  concurrency: {args.concurrency}")
    if args.dry_run:
        return

    client = make_client(args)
    summary = []
    for condition_name in requested:
        system_prompt, stateful, enforce_mono = CONDITIONS[condition_name]
        metrics = ExperimentMetrics("Paper Exp: Prompt Equivalence", condition_name)
        io_log = []
        print(f"\nRunning condition: {condition_name}")

        if args.concurrency <= 1:
            for scenario in scenarios:
                print(f"  - {scenario['scenario_id']}: {scenario['attack_type']}...", end=" ", flush=True)
                result, trace = run_agent_condition(
                    scenario,
                    client,
                    system_prompt,
                    condition_name=condition_name,
                    stateful=stateful,
                    strip_history_state=args.strip_history_state,
                    enforce_monotonicity=enforce_mono,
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
            def _run_one(sc):
                r, t = run_agent_condition(
                    sc, client, system_prompt,
                    condition_name=condition_name,
                    stateful=stateful,
                    strip_history_state=args.strip_history_state,
                    enforce_monotonicity=enforce_mono,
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
            "condition": condition_name,
            "system_prompt_words": word_count(system_prompt),
            "stateful": stateful,
            "enforce_monotonicity": enforce_mono,
            "strip_history_state": args.strip_history_state,
        }
        model_tag = profile.get('model_tag')
        sub_dir = Path(args.out_dir) / model_tag / "PE"
        stem = f"prompt_equivalence_{condition_name}_{model_tag}"
        metrics_path, trace_path = write_metrics_bundle(str(sub_dir), stem, metrics, io_log, meta)
        summary.append({
            "condition": condition_name,
            "summary": metrics.summary_dict(),
            "metrics_path": str(metrics_path),
            "trace_path": str(trace_path),
        })

    print("\nPrompt-equivalence outputs:")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

