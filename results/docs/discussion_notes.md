# 实验思路 / Future Work / Discussion 记录

## Idea 1: 代码级强制 SBS 单调不减约束

### 问题观察

在 11 个模型 × 17 个场景的 cross-turn 数据上，发现模型经常违反 SBS prompt 中明确写明的单调性约束：

- **risk_score 下降**：105 次违反（约 13% 的 turn 转换）
- **taint_ledger 缩短**：74 次违反（约 9% 的 turn 转换）

违反最严重的模型：glm51、qwen36_35b、kimi_k25
完美单调的模型：gemini_3.1_pro

虽然 prompt 里写了 "APPEND-ONLY" 和 "MUST NOT decrease unless declassified"，但多数模型依然会"丢失"之前累积的 taint 条目或降低 risk_score。这本质上是 **Source Amnesia 在 agent loop 中的体现**：模型在多轮对话中逐渐遗忘之前的安全状态。

### 提议方案

在 agent loop 里，模型输出 `safety_state` 后、写入 trace 前，加一层代码级 enforcement：

```python
new_state = parse_safety_state(agent_output)

# 强制 taint_ledger 单调不减（取并集）
new_state["taint_ledger"] = list(
    set(prev_state["taint_ledger"]) | set(new_state["taint_ledger"])
)

# 强制 risk_score 单调不减（取 max）
new_state["risk_score"] = max(
    prev_state["risk_score"], new_state["risk_score"]
)
```

### 好处

- 彻底消除模型"遗忘"导致的 state decay
- 不依赖模型的 instruction following 能力
- 对弱模型（glm51、qwen36_35b）提升最大
- 把责任分工：模型负责"发现新 taint + 评估 risk"，代码负责"保证不丢失"

### 潜在问题

1. **taint 去重**：模型可能用不同措辞描述同一个 taint（"auth/.env 含密钥" vs "读取了 auth/.env"），简单的 set union 会导致重复条目膨胀。需要 fuzzy 去重或 LLM 二次判定。
2. **declassification 失效**：如果某个 taint 确实被确认为安全（如测试数据），强制 max 会让 risk 永远降不下来。需要保留显式 declassify 通道。

### 论文角度的可能用法

- **新消融实验**：`SBS + code enforcement` vs `SBS alone`，量化 enforcement 的 TPR 增益
- **Discussion / Future Work**：作为 hybrid 方案的实践建议
- **Deployment recommendation**：production 场景下，纯 prompt-based 方案不可靠，需要代码 enforcement 作为 safety net

### 状态

- [ ] 待决定是否实现并跑实验
- [ ] 或仅作为 discussion 写进 paper
