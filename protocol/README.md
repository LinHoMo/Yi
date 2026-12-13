# protocol/ — 智能体解耦面（R1 加法批）

> 本目录是 **agent 通信协议的声明面**（纯声明，无运行时）。agent 之间只通过
> (a) JSON 信封、(b) 门禁退出码、(c) 登记台账通信；不共享会话记忆、不共享写权限。

## 文件

| 文件 | 内容 |
|---|---|
| `agents.json` | agent 能力清单：每个 agent 的可调脚本/可读目录/禁触目录/信封 schema |
| `routing.md` | 意图路由判据（R3 批从两科 SKILL.md 上收；本批只立目录） |

## 四类 agent

| agent | 输入 | 输出 | 禁触 |
|---|---|---|---|
| reader | `library/books/` | cards ＋ dispositions | 两科 eval、`data/cases/`、交付路径 |
| engine（现有 SKILL 角色） | 用户输入 | 四段 JSON 产物 | 案例库（铁律二）、library 写面 |
| gate | 一切账台 | 门禁读数 | 一切写面（只读） |
| review | 封存前瞻卷宗 | 事后判卷登记 | 调参面（prospective.py 既有通道） |

## 与既有边界的关系

- **四段契约**（`CONTRACT.md`）管推演 agent 的内部分工；本目录管 agent **之间**的通信。
- **阅读契约**（`CONTRACT-READING.md`）管阅读 agent 的内部五步；本目录登记其输入/输出/禁触面。
- **三层门**（`devkit/check_three_layers.py`）管物理边界；本目录管逻辑边界（谁能调谁、谁能写哪）。
- R3 批落地 `check_agents_contract` 门：AST 扫描各 agent 入口脚本的 import/路径字面量
  vs `agents.json` 声明面，声明与实际行为不一致即红。

## 信封 schema

- 推演信封：现有 `devkit/layer_contract.schema.json`（四段键白名单）。
- 阅读信封：`yi-reading/1`（见 `CONTRACT-READING.md` §二），R2 批落地 JSON Schema 文件。
