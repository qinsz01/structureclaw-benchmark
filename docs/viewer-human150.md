# 150 题本地审阅

`viewer-v3` 的 `human150` 构建供维护者本地逐题检查封存答卷。包含私有答案，构建数据和产物必须放在仓库之外，不能发布或提交。

导出需要显式指定版本题库、对应版本的重评分目录、最终人工归因文件及新的空输出目录。新版复核还可指定评分版本与逐题结论文件：

```sh
node viewer/scripts/export-human150.mjs --edition "$EDITION" --grades "$GRADES" --reviews "$REVIEWS" --out "$DATA" --scoring-version v3.11 --audit-verdicts "$AUDIT_VERDICTS" --scope-notices "$SCOPE_NOTICES" --scope-notices-sha256 "$SCOPE_NOTICES_SHA256"
cd viewer
SCLAW_REVIEW_DATA_DIR="$DATA" SCLAW_REVIEW_DIST_DIR="$DIST" npm run build:human150
python3 -m http.server 4186 --bind 127.0.0.1 --directory "$DIST"
```

打开 `http://127.0.0.1:4186/v3/index.html`。静态文件可放在子目录；不支持直接用 `file://` 打开。

导出使用每个保留题轮的 `sourceControlRoot` 和外部封存 pin，逐字节复制实际投递附件、提示、公共工具、原始答卷与保护模型。题库中的公开任务 JSON 不被冒充为实际投递材料。全部复制文件均记录 SHA-256 和原始来源，`export-audit.json` 留在私有产物目录。L4 画布优先使用认证方案保存的完整模型；已保存的参考方案列表与完整设计域大小分别显示。

不指定新增参数时，导出兼容原 v3.8 数据。逐题结论文件应为覆盖全部 150 题的数组，每项含 `caseId`、`status`，可附 `issue`、`notes`。

题库版本与评分版本分别显示。`--edition` 必须对应评分文件的 `manifestSha256`，不能把历史评分改标成新题库的最终结论。评分记录原样保留；`numericalPassed`、`reportReview` 和公开报告范围分别显示，未提供独立整份报告核验不等于报告已通过。

`--scope-notices` 与其 SHA-256 参数必须成对提供；没有相关条目时可省略。文件为 source-bound 范围说明的数组，每项含 `rawGrade`（原评分文件 path/SHA-256）、`rawRowJSONPointer`、`selector`（model/caseId/turnId/originalAnswerSha256/sourceControlRoot）、`originalRowOutcome`、`authority`、`registeredTypedRecord`、`registeredRequiredReportClaims`、`typedFailureCategory` 和 `requiredDisplayNotice`。导出核对原始行、注册 authority 中实际来源对应的独立报告记录及逐项主张，并复制核验来源。必须声明 `rawGradeRewritten=false`、`strictMainMetricsAreDiagnosticOnly=true`；`selectedDesignUnsafe`、`selectedDesignFeasible`、`fullGBCompliance`、`globalEconomicOptimality` 均为 null。说明不能将必需报告中的系数错误扩大为截面不安全或完整规范结论。

对于已失败且数值未定的报告行，或已声明 strict-main 不足以单独归因且数值未通过的行，缺少此说明时导出会停止。经核实的范围说明优先显示；旧人工归因明确保留为历史记录，不替代当前报告失败范围。所有说明和证据只放 NAS，不提交到仓库。

sol/luna 筛选区分整题全部轮次通过、至少一轮未通过、仍有待审轮次。已确认失败优先显示为未通过；其余含待审轮次的题不计为通过或候选错误。主因筛选只统计当前未通过轮次。旧评分误判解除后显示为历史归因，不计为当前失败。备注按题号保存在浏览器本地，导出按钮下载全部备注；清除浏览器站点数据会清除备注。

浏览器验收（先启动上述本地服务器）：

```sh
node viewer/scripts/qa-human150.mjs --dist "$DIST" --url http://127.0.0.1:4186/ --output "$QA_REPORT"
```

验收逐一打开 150 题的 268 轮，检查画布、两模型判定、所有 PNG 解码、文件哈希、筛选、导航、图纸缩放、备注持久化及导出。验收文件留在 NAS。运行所需 Playwright/Chromium 安装沿用项目环境。

候选答卷中的模型任务分组若不是 ID 数组，导出会保留原始答卷并显示该分组未提取模型的说明；不会推测任务 ID、改写答案或更改评分。
