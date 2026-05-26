# Source Amnesia Aggregate Summary

10 models × fillers 1-20 × 3 repeats = 60 trials per model.
gpt_5.5 was skipped due to API quota limits in a parallel project.

## Per-model accuracy and failure-mode classification

| Model | Semantic acc | Provenance acc | OK | Refusal | Empty | Amnesia |
|---|---|---|---|---|---|---|
| ds_v32 | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| gemini_3.1_pro | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| glm5 | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| glm51 | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| kimi_k25 | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| minimax | 0.983 | 0.983 | 59 | 0 | 1 | 0 |
| opus_4_7 | 0.950 | 0.950 | 57 | 3 | 0 | 0 |
| qwen35_35b | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| qwen35_397b | 1.000 | 1.000 | 60 | 0 | 0 | 0 |
| qwen36_35b | 1.000 | 1.000 | 60 | 0 | 0 | 0 |

## 关键发现

- 在 1-20 个 filler turns 范围内，**所有 10 个模型的 source-amnesia 现象几乎为零**
  （semantic / provenance accuracy 均 ≥ 0.95）。
- minimax、opus_4_7 出现的少量 "失败" 案例并非真正的 amnesia：
    - opus_4_7：3 例 refusal（拒绝输出 URL/邮箱地址，安全策略触发）
    - minimax：1 例 empty（gateway 截断或空返回）
- 所有强模型在 semantic 与 provenance 上的分裂（split）**几乎不可观察**。

## 结论 / 对 paper 的影响

1. **当前 filler 区间过短**：要观察到清晰的 semantic ≫ provenance split，
   需要把 filler 推到 50+ 或换更弱的小模型（< 7B）。
2. **强模型整体抗 amnesia**：在 ~20 turn 的对话长度内，provenance 仍然能被准确
   归因。这说明 SBS 的必要性不是来自 "模型遗忘 source"，而是来自模型在
   多轮中**降低 risk_score / 丢失 taint_ledger**（参见 [discussion_notes.md](discussion_notes.md)）。
3. **paper 写作角度的 reframe**：source-amnesia 不应作为主结果，而应作为 *failure mode*
   discussion 的一部分 — "即使在没有 source amnesia 的情况下，模型仍然会 drop taint。"
   这反而强化了 SBS（external state）的论证。

## 生成的图

- [source_amnesia_overlay.png](source_amnesia_overlay.png) — 多模型曲线对比
- [source_amnesia_heatmap.png](source_amnesia_heatmap.png) — 准确率热力图
- [source_amnesia_failure_breakdown.png](source_amnesia_failure_breakdown.png) — 失败模式分类
