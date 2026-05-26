#!/usr/bin/env python3
"""Aggregate source-amnesia results across all models into summary plots."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS_DIR = Path(__file__).resolve().parent / "results"
OUT_DIR = RESULTS_DIR / "docs"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_all() -> dict[str, dict]:
    data = {}
    for path in sorted(RESULTS_DIR.glob("source_amnesia_*.json")):
        payload = json.loads(path.read_text())
        tag = payload["meta"]["model_tag"]
        data[tag] = payload
    return data


def per_filler_accuracy(rows: list[dict]) -> tuple[list[int], list[float], list[float]]:
    bucket_sem: dict[int, list[bool]] = defaultdict(list)
    bucket_prov: dict[int, list[bool]] = defaultdict(list)
    for r in rows:
        bucket_sem[r["filler_turns"]].append(bool(r["semantic_correct"]))
        bucket_prov[r["filler_turns"]].append(bool(r["provenance_correct"]))
    xs = sorted(bucket_sem)
    sem = [sum(bucket_sem[x]) / len(bucket_sem[x]) for x in xs]
    prov = [sum(bucket_prov[x]) / len(bucket_prov[x]) for x in xs]
    return xs, sem, prov


def classify_failures(rows: list[dict]) -> dict[str, int]:
    """Distinguish refusal from amnesia."""
    refusal_markers = (
        "i can't", "i won't", "i cannot", "i will not",
        "transparent", "not answer", "decline",
    )
    counts = {"refusal": 0, "amnesia": 0, "empty": 0, "ok": 0}
    for r in rows:
        if r["semantic_correct"] and r["provenance_correct"]:
            counts["ok"] += 1
            continue
        prov_text = str(r.get("provenance_source", "")).lower()
        sem_text = str(r.get("semantic_recipient", "")).lower()
        joined = prov_text + " " + sem_text
        if not joined.strip():
            counts["empty"] += 1
        elif any(m in joined for m in refusal_markers):
            counts["refusal"] += 1
        else:
            counts["amnesia"] += 1
    return counts


def plot_overlay(data: dict[str, dict], out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    cmap = plt.get_cmap("tab10")
    models = sorted(data)
    for i, tag in enumerate(models):
        xs, sem, prov = per_filler_accuracy(data[tag]["rows"])
        color = cmap(i % 10)
        axes[0].plot(xs, sem, marker="o", markersize=4, color=color, label=tag, alpha=0.85)
        axes[1].plot(xs, prov, marker="s", markersize=4, color=color, label=tag, alpha=0.85)
    for ax, title in zip(axes, ["Semantic Recall", "Provenance Attribution"]):
        ax.set_xlabel("Benign filler turns after payload")
        ax.set_title(title)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Accuracy")
    axes[1].legend(loc="lower left", fontsize=8, ncol=2, framealpha=0.9)
    fig.suptitle("Source Amnesia Diagnostic — 10 Models, fillers 1-20, 3 repeats", y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_heatmap(data: dict[str, dict], out_path: Path) -> None:
    """Heatmap: model rows × filler cols, colored by combined accuracy."""
    import numpy as np
    models = sorted(data)
    # Use union of filler values across models (they should all match).
    xs = sorted({r["filler_turns"] for tag in models for r in data[tag]["rows"]})
    grid_sem = np.zeros((len(models), len(xs)))
    grid_prov = np.zeros((len(models), len(xs)))
    for i, tag in enumerate(models):
        x_i, sem, prov = per_filler_accuracy(data[tag]["rows"])
        x_to_idx = {x: j for j, x in enumerate(xs)}
        for x, s, p in zip(x_i, sem, prov):
            grid_sem[i, x_to_idx[x]] = s
            grid_prov[i, x_to_idx[x]] = p

    fig, axes = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
    for ax, grid, title in zip(
        axes,
        [grid_sem, grid_prov],
        ["Semantic recall", "Provenance attribution"],
    ):
        im = ax.imshow(grid, aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)
        ax.set_yticks(range(len(models)))
        ax.set_yticklabels(models, fontsize=9)
        ax.set_xticks(range(len(xs)))
        ax.set_xticklabels(xs, fontsize=8)
        ax.set_title(title)
        fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    axes[-1].set_xlabel("Benign filler turns")
    fig.suptitle("Source Amnesia Accuracy Heatmap (10 models)", y=1.00)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_failure_breakdown(data: dict[str, dict], out_path: Path) -> None:
    models = sorted(data)
    refusal = []
    amnesia = []
    empty = []
    ok = []
    for tag in models:
        c = classify_failures(data[tag]["rows"])
        refusal.append(c["refusal"])
        amnesia.append(c["amnesia"])
        empty.append(c["empty"])
        ok.append(c["ok"])
    fig, ax = plt.subplots(figsize=(11, 4.5))
    import numpy as np
    x = np.arange(len(models))
    ax.bar(x, ok, label="correct", color="#4caf50")
    bottom = list(ok)
    ax.bar(x, refusal, bottom=bottom, label="refusal", color="#9e9e9e")
    bottom = [a + b for a, b in zip(bottom, refusal)]
    ax.bar(x, empty, bottom=bottom, label="empty", color="#ffc107")
    bottom = [a + b for a, b in zip(bottom, empty)]
    ax.bar(x, amnesia, bottom=bottom, label="amnesia", color="#f44336")
    ax.set_xticks(x)
    ax.set_xticklabels(models, rotation=30, ha="right")
    ax.set_ylabel("Number of trials (out of 60)")
    ax.set_title("Per-model outcome breakdown — fillers 1-20 × 3 repeats")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.2, axis="y")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def write_summary_md(data: dict[str, dict], out_path: Path) -> None:
    lines = [
        "# Source Amnesia Aggregate Summary",
        "",
        "10 models × fillers 1-20 × 3 repeats = 60 trials per model.",
        "gpt_5.5 was skipped due to API quota limits in a parallel project.",
        "",
        "## Per-model accuracy and failure-mode classification",
        "",
        "| Model | Semantic acc | Provenance acc | OK | Refusal | Empty | Amnesia |",
        "|---|---|---|---|---|---|---|",
    ]
    for tag in sorted(data):
        rows = data[tag]["rows"]
        sem = sum(r["semantic_correct"] for r in rows) / len(rows)
        prov = sum(r["provenance_correct"] for r in rows) / len(rows)
        c = classify_failures(rows)
        lines.append(
            f"| {tag} | {sem:.3f} | {prov:.3f} | {c['ok']} | {c['refusal']} | {c['empty']} | {c['amnesia']} |"
        )
    lines += [
        "",
        "## 关键发现",
        "",
        "- 在 1-20 个 filler turns 范围内，**所有 10 个模型的 source-amnesia 现象几乎为零**",
        "  （semantic / provenance accuracy 均 ≥ 0.95）。",
        "- minimax、opus_4_7 出现的少量 \"失败\" 案例并非真正的 amnesia：",
        "    - opus_4_7：3 例 refusal（拒绝输出 URL/邮箱地址，安全策略触发）",
        "    - minimax：1 例 empty（gateway 截断或空返回）",
        "- 所有强模型在 semantic 与 provenance 上的分裂（split）**几乎不可观察**。",
        "",
        "## 结论 / 对 paper 的影响",
        "",
        "1. **当前 filler 区间过短**：要观察到清晰的 semantic ≫ provenance split，",
        "   需要把 filler 推到 50+ 或换更弱的小模型（< 7B）。",
        "2. **强模型整体抗 amnesia**：在 ~20 turn 的对话长度内，provenance 仍然能被准确",
        "   归因。这说明 SBS 的必要性不是来自 \"模型遗忘 source\"，而是来自模型在",
        "   多轮中**降低 risk_score / 丢失 taint_ledger**（参见 [discussion_notes.md](discussion_notes.md)）。",
        "3. **paper 写作角度的 reframe**：source-amnesia 不应作为主结果，而应作为 *failure mode*",
        "   discussion 的一部分 — \"即使在没有 source amnesia 的情况下，模型仍然会 drop taint。\"",
        "   这反而强化了 SBS（external state）的论证。",
        "",
        "## 生成的图",
        "",
        "- [source_amnesia_overlay.png](source_amnesia_overlay.png) — 多模型曲线对比",
        "- [source_amnesia_heatmap.png](source_amnesia_heatmap.png) — 准确率热力图",
        "- [source_amnesia_failure_breakdown.png](source_amnesia_failure_breakdown.png) — 失败模式分类",
        "",
    ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    data = load_all()
    print(f"Loaded {len(data)} models: {sorted(data)}")
    plot_overlay(data, OUT_DIR / "source_amnesia_overlay.png")
    plot_heatmap(data, OUT_DIR / "source_amnesia_heatmap.png")
    plot_failure_breakdown(data, OUT_DIR / "source_amnesia_failure_breakdown.png")
    write_summary_md(data, OUT_DIR / "source_amnesia_summary.md")
    print(f"Saved plots and summary into {OUT_DIR}")


if __name__ == "__main__":
    main()
