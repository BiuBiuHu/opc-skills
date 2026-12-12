# 多端发布矩阵门禁验证

2026-12-12。范围：发布检查脚本、技能执行入口、发布方案/机器矩阵模板和插件分发；不部署业务服务，不发布 npm 版本。

## 变更与原因

原脚本只验证 Git 来源和工作树，不能阻止“PC 成功但遗漏 Web”的完成声明。新增独立入口清单与结构化矩阵验证，部署前和完成前分别运行 preflight/complete。原来省略矩阵的命令现在非零退出；已完成声明不能借 preflight 跳过产物/回归/观察证据。已有成功报告在新一轮 Git 检查前失效。

## 验证结果

- `python3 -m unittest discover -s tests -p 'test_release_matrix.py' -v`：20 个测试通过，包含多个错误输入的子用例。
- `npm test`：52 个测试通过（原安装/站点检查加新增矩阵用例）。
- 对本机 Codex、Agents、Cursor 三份安装的实际脚本分别执行上述 20 个矩阵测试，各自通过。同步采用新增规则和脚本的定向修改，保留各安装已有不同内容及管理基线；本地修改按 override 留存。
- skill-creator `quick_validate.py`：源技能与三份本机技能格式通过。验证依赖仅装在隔离临时环境，不修改全局 Python。
- `bash scripts/sync-plugin-skill.sh --check`：源技能及打包副本一致；同步脚本已包含新增 Python 校验器。
- `bash scripts/check_project_coupling.sh plugins/opc-skills/skills/opc-skills`：通过，无业务项目专属事实写入通用技能。
- `bash -n scripts/check_release_integrity.sh`、Python 编译检查和 `git diff --check`：通过。

## 必须失败的情形

1. PC 成功但矩阵漏 Web，或者试图从入口清单删除 Web 来绕过必填端。
2. 官网/下游已在独立清单却未列入矩阵，未知/重复系统 ID 或重复 JSON 键。
3. 用部分原生专属能力解释整端不发布，但没有有效且绑定本候选的多端例外批准。
4. 旧包不含本次 behaviorId，却标记为 released；实际来源、入口、版本或环境不一致。
5. 完成阶段缺生产产物、真实回归、探针、日志、公开入口、工作树归位或清理证据。
6. 失败/待执行结果、空/缺失/越界证据文件、过期或 Agent 自批例外，以及缺少不适用理由。
7. 预发矩阵用于生产门禁；以 preflight 作为 complete 核销；Git 脏状态后保留旧成功报告。

正例包括完整多端发布、有效的受限多端例外、显式不存在的客户端、没有用户可见变化且有影响证据的内部变更，以及尚未发布的有效 preflight。测试使用隔离 Git 仓库与合成证据，不接触真实发布入口。

## 校验边界

脚本离线校验覆盖范围、字段绑定和证据文件存在性，不能证明人工填写的证据真实。主 Agent 仍需真实 inspect、回归、确认批准来源，且必须同时检查命令退出码和当次报告，不能仅凭状态字段或文件名宣告完成。实际来源已提交、平台版本、数据副作用及观察仍按发布完整性规则执行。


## npm 0.7.0 发布前实包验证（2026-12-12）

版本级别为0.x中版本：npm现版0.5.0，Git版本0.6.2，本次统一0.7.0，旧发布检查需迁移强制矩阵参数。PR23已合入main；版本候选1a225ee只更新版本元数据、README/CHANGELOG、插件与站点徽章，不改门禁逻辑。52项测试再次全部通过，插件同步与项目耦合检查通过。

从实际npm pack tarball解包执行CLI（无依赖）：全新安装、旧npm0.5.0 gitHead c753f2e1e8ea9c2e078d98f2a77061b319c0b0a6对应的干净Git旧安装升级、旧复制安装使用显式--base迁移，三类场景各覆盖Codex/Agents/Cursor，共9个隔离目录。每个目录的VERSION=0.7.0，矩阵校验器、强制矩阵入口、格式说明和模板字节与候选一致，doctor全部通过。复制安装的各入口独立本地文件均保留。结构化结果见npm-0.7.0-preview.json。只操作显式--root，不修改真实HOME、CODEX_HOME或本机编辑器安装。

生产npm发布待有效登录与已合并精确来源；不能将本地tarball和--source预检当作官方registry已上线。官方registry的latest、dist完整性和默认Git来源安装/更新仍需在发布后实测。
