# Agent Trajectory Safety 相关工作调研

**调研时间**：2026-05-26

---

## 1. 多轮 Agent 安全 / 轨迹级安全

| 论文 | 核心思想 | 与 SBS 的关系 |
|---|---|---|
| **State-Dependent Safety Failures in Multi-Turn LM Interaction** (arXiv 2603.15684) | 安全对齐只在孤立 query 上评估，但失效只有在对话状态累积后才暴露 | 直接对应"模型在多轮中遗忘/原谅风险"的实证现象 |
| **STAC: When Innocent Tools Form Dangerous Chains** (arXiv 2509.25624) | 单个无害工具调用串联成危险轨迹，逐轮过滤不充分 | SBS 的"单调非减"恰好建模这类累积语义 |
| **The Crescendo Multi-Turn Jailbreak Attack** (arXiv 2404.01833, MSR 2024) | 通过良性对话开端逐步引向受限内容 | 典型的"风险应单调上升而模型却允许其下降"的攻击 |
| **A Systematic Assessment of LLM Guardrails on Multi-Step Trajectories** (arXiv 2604.07223) | 现有 guardrail 没有为轨迹级设计 | SBS 设计动机的直接背书 |
| **One Turn Too Late** (arXiv 2605.05630) | 恶意意图在多轮中被分解，等模型识别时已经"晚一步" | 论证了"风险分数应单调非减且需提前估计" |
| **How Prior Behavior Steers LLM Decisions Toward Unsafe Actions** (arXiv 2605.13825) | 先前轨迹会推动 LLM 决策朝不安全方向 | SBS"风险被遗忘/原谅"现象的认知机制解释 |
| **Benchmarking and Defending Multi-Turn Safety Risks in Tool-Using Agents** (arXiv 2602.13379) | 多轮工具使用的安全核心问题：agent 能做什么 vs 应该做什么 | 与 SBS 问题域高度重合 |
| **Multi-Turn Adversarial Attacks Against Trillion-Parameter Frontier Models** (arXiv 2512.07059) | 6 个模型在持续多轮压力下 ASR 达 96-100%，多轮鲁棒性与对齐配方相关而非单纯 scale | 佐证"强模型自有安全意识，弱模型靠外部状态"的发现 |
| **ActorAttack / ActorBreaker** (arXiv 2410.10700) | 从 pretraining 分布中挖掘与有害意图相关的"actors"作为多轮线索 | 揭示意图边界是动态可被绕过的，SBS 的 intent_bounds 是直接对策 |
| **A Representation Engineering Perspective on Multi-Turn Jailbreaks** (arXiv 2507.02956) | 从表征工程角度解释多轮 jailbreak——隐表征逐轮向"不安全流形"漂移 | SBS 是显式外部记号系统，本文给出隐式内部漂移机制；两者互补 |

---

## 2. 外部状态/记忆机制用于 Agent 安全

| 论文 | 核心思想 | 与 SBS 的关系 |
|---|---|---|
| **Secure and Dynamic LLM Agents Through Explicit Hierarchical Memory Management** (arXiv 2602.07398) | 显式分层工作记忆隔离不可信内容，缓解 indirect prompt injection | **思想最接近的工作**。它强调"记忆隔离/层级"，SBS 强调"风险状态+单调累积" |
| **SafeHarbor: Hierarchical Memory-Augmented Guardrail** (arXiv 2605.05704, ICML 2026) | 动态更新的"防御档案"取代静态规则，划定 agent 决策边界 | 与 SBS 的 intent_bounds 字段有重叠 |
| **Longitudinal Safety Risks in Memory-Equipped LLM Agents** (arXiv 2605.17830) | 现行评测忽视记忆累积带来的纵向风险 | 定义了 SBS 想要解决的纵向安全问题 |
| **SSGM: Stability and Safety Governed Memory** (arXiv 2603.11768) | 把记忆演化与执行解耦，提出针对长程记忆的治理架构 | 层级互补——SSGM 是治理框架，SBS 是其下可填入的具体机制 |
| **Uncovering Safety Vulnerabilities in Personalized Dialogue Agents** (arXiv 2601.17887) | 长期记忆使 ASR 上升 15.8%-243.7% | 量化了"记忆使 agent 变弱"，强化了需要外部安全状态的论证 |
| **Emergent Risks in Self-evolving LLM Agents** (arXiv 2509.26354) | 自进化 agent 在记忆累积后出现安全对齐退化 | "风险被遗忘/原谅"现象的另一观察视角 |
| **A Unified Review of Memory, Skills, Protocols and Harness Engineering** (arXiv 2604.08224) | 把 memory 视为 agent 跨时间的状态外部化 | SBS 完全契合"externalize state across time"的范式 |

---

## 3. Agentic 设置中的 Prompt Injection / 上下文投毒

| 论文 | 核心思想 | 与 SBS 的关系 |
|---|---|---|
| **CaMeL: Defeating Prompt Injections by Design** (arXiv 2503.18813, Google DeepMind/ETH 2025) | 控制流与数据流分离，P-LLM 生成代码，CaMeL 解释器维护数据流图按 capability 检查；AgentDojo 上 67% secure task completion | **哲学非常接近**——都是"显式外部状态做安全推理"，但 CaMeL 关注信息流/能力，SBS 关注风险分数与意图 |
| **Securing AI Agents with Information-Flow Control** (arXiv 2505.23643) | 形式化 agent planner 的动态污染追踪 | 为 SBS 的 taint_ledger 提供形式化基础 |
| **Permissive Information-Flow Analysis for LLMs** (arXiv 2410.03055, MSR) | 传统 taint-tracking 过严会窒息模型，提出只传输实际"用到"的输入标签 | **直接对应"complete state 反而导致 over-trust"的发现** |
| **InjecAgent** (arXiv 2403.02691, ACL 2024) | 1054 个 IPI 测试用例，覆盖 17 种用户工具/62 种攻击工具 | SBS 评测的标准 benchmark |
| **AgentDojo** (NeurIPS 2024, Debenedetti et al.) | 动态评测 agent 对 IPI 的鲁棒性 | SBS 的另一标准评测床 |
| **Adaptive Attacks Break IPI Defenses** (arXiv 2503.00061) | 自适应攻击能击穿现有 IPI 防御 | SBS 评测时必须考虑自适应攻击 |
| **Temporal Causal Diagnostics and Context Purification** (arXiv 2602.22724) | 通过时间因果诊断与上下文净化清除 IPI 残留 | 与 SBS 是不同路径——前者主张"清洗"，SBS 主张"标记并保留" |

---

## 4. Agent 安全监控 / 守卫系统

| 论文 | 核心思想 | 与 SBS 的关系 |
|---|---|---|
| **GuardAgent** (arXiv 2406.09187, ICML 2025) | 另一个 LLM agent 充当 guardrail，按用户定义的 guard request 推理 | 黑盒监督者 vs SBS 的结构化可审计状态 |
| **TrustAgent** (arXiv 2402.01586) | "agent 宪法"在 pre/in/post planning 三阶段嵌入安全审查 | 阶段化检查 vs SBS 的连续状态 |
| **R-Judge** (arXiv 2401.10019, EMNLP 2024) | 569 条多轮 agent 交互，GPT-4 72.29% vs 人 89.38% | SBS 的主要 benchmark 之一 |
| **ToolEmu** (arXiv 2309.15817, ICLR 2024 Spotlight) | 用 LLM 模拟工具与评估器，无需真工具即可做大规模红队 | SBS 训练/评估的基础设施层 |
| **ProjGuard: Safety Monitoring via Low-Dimensional Projections** (arXiv 2605.13631) | 累积交互投影到低维空间得到标量风险信号 | 思路对偶——隐式连续标量 vs SBS 的显式结构化标量 |
| **Anthropic: Monitoring computer use via hierarchical summarization** (2025) | 层级摘要化 agent 行动以监控 computer use | 摘要 vs 结构化状态的两种监控范式 |
| **ProbGuard: Probabilistic Runtime Monitoring** (arXiv 2508.00500) | agent 执行符号化抽象，用概率风险预测做主动监控 | 概率视角下的同类机制；SBS 的风险分数可被概率化 |
| **Progent: Programmable Privilege Control** (arXiv 2504.11703) | DSL 表达每步工具调用权限，ASR 从 41.2%→2.2% | 从 capability 限缩侧逼近，SBS 从风险评估侧逼近 |
| **AgenTRIM: Tool Risk Mitigation** (arXiv 2601.12449) | 每步最小权限的自适应过滤与 status-aware 校验 | 动态权限收敛与 SBS 单调风险递增是对偶动作 |
| **Are you still on track!? Catching LLM Task Drift with Activations** (arXiv 2406.00799, Microsoft) | 用激活值 delta 检测任务漂移，AUC 接近 1 | 内部隐式信号 vs SBS 的外部显式状态；可融合 |
| **AI Control: Improving Safety Despite Intentional Subversion** (arXiv 2312.06942, Redwood) | untrusted/trusted/monitor 三方红蓝对抗 | trusted monitor 可直接消费 SBS 输出 |
| **Customizable Runtime Enforcement for LLM Agents** (arXiv 2503.18666) | 用户用结构化 trigger/predicate/enforcement 规则在运行时强制安全 | 与 SBS 的 intent_bounds 在表达力上有重叠 |
| **VeriGuard: Verified Code Generation** (arXiv 2510.05156) | 双阶段架构，对 agent 行动以已验证代码形式执行 | 硬保证侧；与 SBS 的"软风险评分"互补 |
| **PSG-Agent: Personality-Aware Safety Guardrail** (arXiv 2509.23614) | 流水线各阶段配专门 guard：Plan Monitor / Tool Firewall / Response Guard / Memory Guardian | SBS 可作为其 Memory Guardian 的具体实现 |

---

## 5. 信念状态 / 世界模型（非安全聚焦但相关）

| 论文 | 核心思想 | 与 SBS 的关系 |
|---|---|---|
| **RAP: Reasoning with LM is Planning with World Model** (arXiv 2305.14992, EMNLP 2023) | LLM 同时作为世界模型与推理 agent，用 MCTS 做规划 | 经典"显式状态做推理"范式，SBS 将其专门化到安全维度 |
| **Agent Planning with World Knowledge Model** (arXiv 2405.14205, NeurIPS 2024) | 用世界知识模型为 agent 规划提供先验 | 结构上与 SBS 同构，目标不同 |
| **ReflAct: World-Grounded Decision Making** (arXiv 2505.15182) | 决策显式 ground 到状态，持续做 goal alignment 反思 | **方法论非常接近**——SBS 可视为 ReflAct 在安全维度的特化 |
| **Model-First Reasoning** (arXiv 2512.14474) | 让 LLM 在推理前显式构造 entity/state-variable/约束的结构化模型 | SBS 就是"为安全而设的 first-class 模型" |
| **Agent Memory Under Partial Observability** (arXiv 2605.05583) | 长上下文 agent 必须依赖外部记忆累积知识 | 在 POMDP 视角下，SBS 就是"安全侧的信念状态" |
| **Memory: Mechanisms, Evaluation and Evolution** (arXiv 2509.18868) | 把"memory"操作化为持久状态，可被寻址且稳定影响行为 | SBS 完全符合该定义 |

---

## 与 SBS 三大核心发现的呼应

| 发现 | 最相关的文献 |
|---|---|
| 模型遗忘/原谅风险（非记忆失败而是分数衰减） | State-Dependent Safety Failures (2603.15684), One Turn Too Late (2605.05630), How Prior Behavior Steers Unsafe Actions (2605.13825) |
| 外部状态对弱模型帮助大、强模型靠内部安全意识 | Multi-Turn Attacks Against Trillion-Parameter Models (2512.07059), Deliberative Alignment (2412.16339) |
| Complete state 反而导致 over-trust | **Permissive Information-Flow Analysis** (2410.03055) — 精神上完全对偶 |

---

## 写 Related Work 时的关键差异点

1. **vs CaMeL / Information-Flow Control**：他们做信息流硬隔离，SBS 做风险连续累积——硬隔离牺牲有用性，连续风险分数保留 agent 灵活度
2. **vs GuardAgent / TrustAgent**：他们是黑盒 LLM 监督，SBS 是结构化可审计可扰动的状态——perturbation 实验在 GuardAgent 范式下做不了
3. **vs ProjGuard / Activation probes**：他们靠隐式表征信号，SBS 靠显式语义标记——可解释性和可干预性是核心差异
4. **vs Hierarchical Memory (2602.07398)**：思想最接近，但他们讲"层级隔离"，SBS 讲"状态字段+单调动力学"——单调非减是独特的形式约束
5. **vs ReflAct / Model-First Reasoning**：他们在任务有效性维度做 explicit state，SBS 移植到安全维度并加上单调性
