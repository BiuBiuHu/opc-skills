# opc-skills 0.7.0 npm 发布方案

2026-12-12，release-gated。用户明确要求「把 PR #23 合并到 main，再发布新版 npm，确保以后安装和更新 opc-skills 也能用上这套多端发布门禁」。据此批准 main 合并、版本元数据、公开 npm 发布及安装/更新验证；不扩大为业务服务部署或费用变更。

PR23已合入main，功能来源为5a4bb64558a5429067e0ec60853823ca5c5cde41，merge ba17abbe86c992d8abec909284dabc3699f7cec7。当前 npm latest为0.5.0；Git元数据为0.6.2。目标0.7.0是0.x中版本：新增强制多端门禁且旧发布检查命令需要补充矩阵参数，包含既有来源基线/安全合并安装器升级。没有修改收费或业务账号。

| 分发入口/系统 | 决策 | 版本/来源与证据 |
|---|---|---|
| npm CLI opc-skills | 发布 | package.json、VERSION、README、插件版本和静态站徽章对齐0.7.0；只从已合并main精确来源打包；记录tarball完整性和registry gitHead |
| Git main skill/plugin payload | 发布 | 包含PR23的规则、Python校验器和矩阵模板；npm CLI从受校验的Git来源获取该payload，新装和更新都必须包含脚本 |
| Web业务客户端 | 不发布（证据） | 本项目为CLI/技能，无Web业务客户端；site是文档站，单独列出 |
| PC业务安装包 | 不发布（证据） | 无桌面应用或原生业务包，本地编辑器的skill目录属于同一payload的多个发现入口 |
| 移动业务App | 不发布（证据） | 无移动App或商店分发，不以CLI的Node运行环境冒充移动客户端 |
| 文档站GitHub Pages | 不主动扩大发布范围 | 版本文件与中英文徽章同步提交，既有main工作流自行触发；npm与GitHub主仓库是本次公开安装入口。检查站点状态并如实记录，不冒充站点已部署 |
| 后端/数据库/队列/付费服务 | 不发布（证据） | npm注册元数据及Git版本以外无服务代码、迁移或业务数据副作用 |

预发验证采用本地tarball与隔离--root，不覆盖真实用户安装：执行52项原回归；新CLI全新安装；从npm0.5.0对应Git来源的干净旧安装更新；复制安装显式--base迁移并保留各入口独立本地文件；doctor和新门禁负例。候选通过后创建版本PR、合入main并冻结merge source，再从干净精确来源npm pack并对比产物。

生产明确使用 https://registry.npmjs.org/，不受用户全局镜像registry影响，不输出认证令牌。npm登录/2FA由用户完成；本机凭据失效时不借用或打印其它账号凭据。发布前检查版本未被占用、npm身份/包权限和打包内容；只有已授权的0.7.0发布到latest。

发布后从官方registry实际下载0.7.0，校验dist.integrity/shasum与本地包、latest和CLI版本；使用npm exec/npx实际执行新装、旧装更新及doctor，确认每个发现入口存在check_release_matrix.py和强制矩阵脚本。记录不带矩阵/漏Web/缺完成证据的失败以及完整矩阵通过。复核Git默认分支包含冻结来源，保存本轮证据并安全归位工作树。

公开版本保持不可变，不覆盖/取消已发布的0.7.0。失败停止核销，必要时将latest指回0.5.0并另发修正版；Git payload若有功能错误，按独立修复PR处理，不以仅回退npm标签掩盖main来源问题。登录或网络不足仅记录blocked/partially-released，不宣称已发布。

所有阶段原始日志、隔离安装与tarball保留于工作树外的发布证据目录；完成结果回填同一feature报告和PR。npm认证、token、2FA不写入报告或仓库。
