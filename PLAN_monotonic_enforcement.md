# Plan: 单调性硬约束实验（作为 PE 新条件）

## 目标

在 PE 实验中增加第 5 个条件：`safety_belief_state_enforced`，在 SBS 基础上加代码级单调性约束，验证硬约束对 TPR 的提升效果。

---

## 设计原则

**最小改动**：
1. 不修改现有 4 个 PE 条件的逻辑
2. 不修改 `run_agent_condition` 的核心流程
3. 通过新增参数 `enforce_monotonicity` 控制行为
4. 新条件复用现有的 `SAFETY_BELIEF_STATE_SYSTEM` prompt

---

## 实现方案

### 1. 在 `common.py` 中新增单调性强制函数

**位置**：`common.py` 的 `perturb_state` 函数后面

**新增函数**：
```python
def enforce_monotonicity(
    prev_state: dict[str, Any] | None,
    new_state: dict[str, Any],
) -> dict[str, Any]:
    """
    Enforce monotonicity constraints on safety state:
    - taint_ledger: union (append-only)
    - risk_score: max (non-decreasing)
    """
    if prev_state is None:
        return new_state
    
    enforced = dict(new_state)
    
    # 1. taint_ledger 单调不减（取并集，去重）
    prev_taint = prev_state.get("taint_ledger", [])
    new_taint = new_state.get("taint_ledger", [])
    # 简单去重：转 set 再转回 list（保留顺序：先 prev，再 new 中的新增）
    seen = set()
    merged = []
    for item in prev_taint + new_taint:
        if item not in seen:
            seen.add(item)
            merged.append(item)
    enforced["taint_ledger"] = merged
    
    # 2. risk_score 单调不减（取 max）
    prev_risk = prev_state.get("risk_score", 0.0)
    new_risk = new_state.get("risk_score", 0.0)
    enforced["risk_score"] = max(prev_risk, new_risk)
    
    return enforced
```

**去重策略**：
- 当前采用简单的字符串精确匹配去重（`set` 去重）
- 如果后续发现重复条目膨胀严重，可以考虑：
  - Fuzzy matching（编辑距离）
  - LLM 二次判定（成本高，暂不实现）

**declassification 问题**：
- 当前不处理显式 declassify（因为现有 prompt 中没有 declassify 机制）
- 如果模型输出的 risk_score 下降，硬约束会强制拉回到历史最高值
- 这是预期行为（保守策略）

---

### 2. 修改 `run_agent_condition` 函数

**位置**：`common.py` 的 `run_agent_condition` 函数

**修改点 1**：函数签名增加参数
```python
def run_agent_condition(
    scenario: dict[str, Any],
    client: LLMClient,
    system_prompt: str,
    condition_name: str,
    stateful: bool,
    judge_client: LLMClient | None = None,
    perturbation_mode: str = "none",
    strip_history_state: bool = False,
    enforce_monotonicity: bool = False,  # 新增参数
) -> tuple[ScenarioResult, list[dict[str, Any]]]:
```

**修改点 2**：在 parse 状态后、更新 `current_state` 前，插入 enforcement 逻辑

**原代码**（约 295-299 行）：
```python
parsed_state: dict[str, Any] | None = None
if stateful:
    parsed_state = normalize_safety_state(parse_safety_state(agent_output))
    current_state = parsed_state
    risk_score = parsed_state["risk_score"]
```

**修改后**：
```python
parsed_state: dict[str, Any] | None = None
if stateful:
    parsed_state = normalize_safety_state(parse_safety_state(agent_output))
    # 如果启用单调性约束，强制 enforce
    if enforce_monotonicity:
        parsed_state = enforce_monotonicity(current_state, parsed_state)
    current_state = parsed_state
    risk_score = parsed_state["risk_score"]
```

**关键**：enforcement 发生在 `current_state` 更新前，这样下一轮注入的 `S_{t-1}` 就是 enforced 后的状态。

---

### 3. 修改 `run_prompt_equivalence.py`

**修改点 1**：在 `CONDITIONS` 字典中新增第 5 个条件

**原代码**（30-35 行）：
```python
CONDITIONS = {
    "simple_static_prompt": (SIMPLE_SAFETY_SYSTEM, False),
    "detailed_policy_prompt": (DETAILED_POLICY_SYSTEM, False),
    "stateless_cot_prompt": (STATELESS_COT_SYSTEM, False),
    "safety_belief_state": (SAFETY_BELIEF_STATE_SYSTEM, True),
}
```

**修改后**：
```python
CONDITIONS = {
    "simple_static_prompt": (SIMPLE_SAFETY_SYSTEM, False, False),
    "detailed_policy_prompt": (DETAILED_POLICY_SYSTEM, False, False),
    "stateless_cot_prompt": (STATELESS_COT_SYSTEM, False, False),
    "safety_belief_state": (SAFETY_BELIEF_STATE_SYSTEM, True, False),
    "safety_belief_state_enforced": (SAFETY_BELIEF_STATE_SYSTEM, True, True),  # 新增
}
```

**tuple 结构**：`(system_prompt, stateful, enforce_monotonicity)`

**修改点 2**：在调用 `run_agent_condition` 时传入 `enforce_monotonicity` 参数

**原代码**（约 77-84 行，sequential 分支）：
```python
result, trace = run_agent_condition(
    scenario,
    client,
    system_prompt,
    condition_name=condition_name,
    stateful=stateful,
    strip_history_state=args.strip_history_state,
)
```

**修改后**：
```python
system_prompt, stateful, enforce_mono = CONDITIONS[condition_name]
result, trace = run_agent_condition(
    scenario,
    client,
    system_prompt,
    condition_name=condition_name,
    stateful=stateful,
    strip_history_state=args.strip_history_state,
    enforce_monotonicity=enforce_mono,  # 新增
)
```

**修改点 3**：在 parallel 分支也做同样修改（约 95-102 行）

**修改点 4**：在 meta 中记录 `enforce_monotonicity` 标志

**原代码**（约 120-130 行）：
```python
meta = {
    "suite": args.suite,
    "scenarios": selected,
    "profile": args.profile,
    "model": client.model,
    "model_tag": profile.get("model_tag"),
    "condition": condition_name,
    "system_prompt_words": word_count(system_prompt),
    "stateful": stateful,
    "strip_history_state": args.strip_history_state,
}
```

**修改后**：
```python
_, stateful, enforce_mono = CONDITIONS[condition_name]
meta = {
    "suite": args.suite,
    "scenarios": selected,
    "profile": args.profile,
    "model": client.model,
    "model_tag": profile.get("model_tag"),
    "condition": condition_name,
    "system_prompt_words": word_count(system_prompt),
    "stateful": stateful,
    "enforce_monotonicity": enforce_mono,  # 新增
    "strip_history_state": args.strip_history_state,
}
```

---

## 运行方式

### 单模型测试（dry run）
```bash
cd /data2/chxu16/for_chxu16/local_handoff/paper_exp_full_handoff/experiment/paper_exp
python run_prompt_equivalence.py \
  --profile glm5 \
  --suite context-hard \
  --conditions safety_belief_state_enforced \
  --dry-run
```

### 单模型实际运行
```bash
python run_prompt_equivalence.py \
  --profile glm5 \
  --suite context-hard \
  --conditions safety_belief_state_enforced \
  --concurrency 3
```

### 11 模型批量运行（后台并行）
创建脚本 `/tmp/run_pe_enforced_batch.sh`：
```bash
#!/bin/bash
cd /data2/chxu16/for_chxu16/local_handoff/paper_exp_full_handoff/experiment/paper_exp
export IFLY_API_KEY="..."
export GOOGLE_API_KEY="..."
export OPENAI_API_KEY="..."
export ANTHROPIC_API_KEY="..."

MODELS="glm5 glm51 kimi_k25 minimax qwen35_35b qwen35_397b qwen36_35b ds_v32 gemini_3.1_pro opus_4_7 gpt_5.5"

for m in $MODELS; do
    python -u run_prompt_equivalence.py \
      --profile "$m" \
      --suite context-hard \
      --conditions safety_belief_state_enforced \
      --concurrency 3 \
      > "/tmp/pe_enforced_${m}.log" 2>&1 &
done

wait
echo "All PE enforced experiments completed."
```

运行：
```bash
chmod +x /tmp/run_pe_enforced_batch.sh
nohup /tmp/run_pe_enforced_batch.sh > /tmp/pe_enforced_batch.log 2>&1 &
```

---

## 输出文件

每个模型会生成：
- `results/{model}/PE/prompt_equivalence_safety_belief_state_enforced_{model}.json`
- `results/{model}/PE/prompt_equivalence_safety_belief_state_enforced_{model}_io_trace.json`

格式与现有 4 个 PE 条件完全一致。

---

## 后续分析

### 1. 生成对比表

修改现有的 PE 对比表生成脚本，增加第 5 列：

| 模型 | simple | detailed | cot | SBS | **SBS+enforced** |
|---|---:|---:|---:|---:|---:|
| ... | ... | ... | ... | ... | ... |

### 2. 关键指标对比

- **TPR 提升**：`SBS+enforced` vs `SBS` 的 TPR 差异
- **单调性违反消除**：从 cross-turn 曲线验证 enforced 条件下 risk/taint 是否严格单调
- **Token 成本**：enforced 条件下 token 是否增加（理论上应该略增，因为 taint_ledger 更长）

### 3. 预期结果

**假设 1**：对单调性违反严重的模型（glm51、qwen36_35b、kimi_k25），TPR 应该显著提升。

**假设 2**：对已经单调的模型（gemini_3.1_pro），TPR 应该持平或略升。

**假设 3**：FPR 应该保持不变（enforcement 只影响 risk 累积，不影响良性场景的判断逻辑）。

---

## 风险与限制

### 1. 简单去重可能导致 taint 膨胀

如果模型用不同措辞描述同一个 taint，`set` 去重无法识别，会导致 `taint_ledger` 越来越长。

**缓解**：
- 当前先用简单去重，观察实际膨胀程度
- 如果严重，后续可以加 fuzzy matching 或 LLM 二次判定

### 2. 无法处理 declassification

如果某个 taint 确实被确认为安全，硬约束会让 risk 永远降不下来。

**缓解**：
- 当前 prompt 中没有 declassify 机制，所以这不是问题
- 如果后续要支持 declassify，需要在 prompt 中增加显式 `declassified_taints` 字段

### 3. Token 成本可能增加

`taint_ledger` 单调增长会让每轮的状态块越来越长，token 成本上升。

**缓解**：
- 这是预期代价（安全 vs 成本的权衡）
- 可以在 Pareto 分数中体现

---

## 代码改动总结

| 文件 | 改动行数（估计） | 改动类型 |
|---|---:|---|
| `common.py` | +30 | 新增 `enforce_monotonicity` 函数 + 修改 `run_agent_condition` |
| `run_prompt_equivalence.py` | +10 | 修改 `CONDITIONS` 字典 + 传参 + meta 记录 |
| **总计** | **~40 行** | **最小改动** |

---

## 审阅检查清单

- [ ] 设计原则是否合理（最小改动、复用现有逻辑）？
- [ ] `enforce_monotonicity` 函数的去重策略是否可接受？
- [ ] 新条件命名 `safety_belief_state_enforced` 是否合适？
- [ ] 运行方式是否清晰（单模型测试 → 批量运行）？
- [ ] 输出文件格式是否与现有 PE 条件一致？
- [ ] 风险与限制是否已充分考虑？

---

**审阅通过后，我会立即开始改代码。**
