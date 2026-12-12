# 可执行多端发布门禁

本门禁用于防止“某一端已发布，被错误核销成整个发布已完成”。对应规则见 [发布完整性](release-integrity.md)。不在通用 skill 中保存具体项目的版本、域名、账号或事故证据。

## 影响范围先于发布决策

- 每次生产发布必须对照项目入口清单，分别核对 Web、桌面/PC、移动 App；不存在的端也显式记录 `present: false`，并提供入口盘点证据。官网及主服务、内部依赖同样逐行登记，不能只检查矩阵里已经列出的系统。
- 共享组件、存储、同步、API 客户端和布局变更必须沿调用方确认各端影响。部分能力依赖原生桥，不代表整个版本都是 PC 专属；用户只点名某一端不等于批准其它端保留旧版。
- 用户可见行为的生产发布默认覆盖所有现存客户端。某端继续旧版须有用户或用户指定 reviewer 的明确多端例外，记录本次候选、环境、行为、保留的端、用户可见差异及公开说明。Agent 不得自行签发批准。
- `released`（本次已在前置版本发布）必须证明线上实际产物包含本次行为，不能用更早版本号、源码已合并、预发已通过、原生包构建成功或官网已更新代替。

## 项目中的输入文件

将文件随项目发布方案维护、提交并冻结；Markdown 矩阵与 JSON 使用相同系统 ID 和决策。不得把另一个项目的清单、凭据或临时聊天内容当作证据。

1. `release-entry-inventory.json`：独立盘点的真实入口与系统清单。参照 [入口清单模板](../templates/release-entry-inventory-template.json)。`schemaVersion: 1`，`systems` 的每项包含唯一 `id`、`platform`、布尔 `present` 与非空 `evidence`。
2. `release-matrix.json`：参照 [发布矩阵模板](../templates/release-matrix-template.json)。模板故意使用 `blocked`/`pending` 和占位符；没有完成实际盘点前不能通过检查。
3. 证据文件：相对 `repo-root` 的、位于仓库内的非空文件。原始私有会话或日志留在安全位置，只提交脱敏结果；纯 URL、待填路径、缺失文件或空文件不能充当门禁证据。

`platform` 是 `web`、`desktop`、`mobile`、`website` 或 `other`。生产清单至少显式包含三种客户端；可以有多个 Web、不同 PC 架构或多个移动包，它们必须各有唯一 ID。矩阵与入口清单必须一一对应；遗漏下游、未知 ID、重复 ID 或重复 JSON 键均失败。入口不存在时，矩阵仍须有 `unchanged` 行和证据。

矩阵顶层必填 `schemaVersion: 1`、明确的 `environment`、已冻结的完整 `candidateCommit`、`status`、布尔 `userVisibleChange`、`behaviorId`、`inventory`、`impactEvidence`、`approval`、`systems` 和阶段所需的 `checks`。`behaviorId` 标识同一批用户可见行为，允许不同代码仓库/平台的 source commit 不同，不能用同一个版本字符串假定行为一致。非用户可见的内部发布也须提供影响分析证据，不能仅把布尔值改成 false 来绕过客户端核对。

`approval` 包含 `status: approved`、`source: user | designated-reviewer`、与矩阵一致的 `candidateCommit`/`environment` 及原始授权的脱敏证据路径。候选或范围变更按授权规则重新评审，证据回填不重置已有有效批准。

## 系统行与实际产物

| 字段 | 要求 |
|---|---|
| `id`、`reason`、`evidence` | 必须对应独立入口清单，理由明确且证据文件有效 |
| `decision` | 只能为 `publish`（发布）、`unchanged`（不发布，有证据）、`released`（本次已在前置版本发布）、`blocked`（阻断）；阻断行不能通过门禁 |
| `version`、`entrypoint` | 现存客户端及发布系统必须填入实际/计划版本与固定入口或公开分发地址 |
| `repository`、`sourceCommit`、`rollbackEvidence` | `publish`/`released` 必须填入所属仓库、完整来源 SHA 和回滚证据 |
| `deployment` | `released` 在发布前就必须填写；`publish` 在完成检查前填写。包含真实 `id`（deployment/build/artifact 标识）、`sourceCommit`、`version`、`entrypoint`、`environment`、`behaviorId`、`evidence` |
| `regression` | 已发布产物的真实回归结果，`status: passed` 和证据；health/Ready 不能代替业务回归 |
| `verification` | 完成检查时每行必须 `status: passed` 且有证据；不发布行须核对原版本/配置及兼容性仍满足约束 |

实际产物的 source、version、entrypoint、environment 必须与冻结行一致；用户可见发布的 `behaviorId` 也必须一致。版本、入口或环境漂移失败。脚本不联网获取平台状态，必须先真实 inspect、回归，再据实回填这些字段。

生产现存客户端的 `unchanged` 行，在 `userVisibleChange: true` 时还须提供 `exception`：`status: approved`、`source: user | designated-reviewer`、`approvedBy`、`approvedAt`、`systemId`、`candidateCommit`、`environment`、`behaviorId`、`differences`、`publicExplanation` 和 `evidence`。绑定值必须与当前候选和对应端一致；只写“桌面专属”“沿用独立版本”“用户这次没提”不能通过。

## 两次检查，两个含义

生产部署命令执行前：

```bash
bash scripts/check_release_integrity.sh /path/to/repo <candidate-commit> main \
  --release-matrix /path/to/repo/docs/feature/06-ops/release-matrix.json \
  --stage preflight --report /path/to/evidence/preflight.json
```

`preflight` 检查入口闭包、三端决策、例外、已在前置版本发布的产物、来源/主干/工作树、有效批准，以及 `checks.preview`、`checks.codeReview`、`checks.defaultBranch`。本批 `publish` 行可以尚无生产产物，**通过仅表示发布前检查通过，不能标记 complete**。

所有系统发布、线上回归、观察和归位/清理完成后：

```bash
bash scripts/check_release_integrity.sh /path/to/repo <candidate-commit> main \
  --release-matrix /path/to/repo/docs/feature/06-ops/release-matrix.json \
  --stage complete --report /path/to/evidence/completion-gate.json
```

`complete` 还检查所有实际产物、每行核销与回归，以及 `checks` 中的 `preview`、`codeReview`、`defaultBranch`、`userVerification`、`syntheticProbes`、`dataAfter`、`runtimeLogs`、`aliasDrift`、`publicEntrypoints`、`worktreeSync`、`worktreeCleanup`。每项必须 `status: passed` 且有证据。仅 `dataAfter`（无适用数据副作用）和 `worktreeCleanup`（无本次待清理工作树）允许 `not-applicable`，但须写具体 `reason` 和证据。

只有 **整条命令退出 0**，并且当次报告 `passed: true`、`completionAllowed: true` 时，才允许设置发布记录/Release PR/完成文件为 `complete`。记录命令、退出码、阶段和 `matrixSha256`，绑定所核销的矩阵；字段或证据变化后重新检查。报告应写在工作树外，避免检查本身弄脏发布来源。脚本开跑先使旧成功报告失效，Git 阶段失败不会遗留旧绿灯。

不带 `--release-matrix` 的旧命令现在失败。矩阵自称 `status: complete` 时，即使用 `preflight` 调用也会执行完成证据检查；只有显式 `--stage complete` 才产生允许完成的报告。不得仅凭“脚本运行过”、Git 检查通过或某端产物成功合并 Release PR。

独立校验/测试可运行：

```bash
python3 scripts/check_release_matrix.py --repo-root /path/to/repo \
  --matrix /path/to/repo/docs/feature/06-ops/release-matrix.json --stage complete
```

独立脚本只检查矩阵证据，不代替 Git 门禁；默认目标为 production。预发允许按批准范围先验证部分系统，单独调用时必须显式传 `--environment preview`，预发结果不能用于生产核销。JSON 文件存在和字段匹配不证明内容真实，主 Agent 仍负责平台 inspect、真实业务验证及批准来源审查。
