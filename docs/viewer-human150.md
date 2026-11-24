# 150 题本地审阅

`viewer-v3` 的 `human150` 构建供维护者本地逐题检查封存答卷。包含私有答案，构建数据和产物必须放在仓库之外，不能发布或提交。

导出需要显式指定版本题库、v3.8 重评分目录、最终人工归因文件及新的空输出目录：

```sh
node viewer/scripts/export-human150.mjs --edition "$EDITION" --grades "$GRADES" --reviews "$REVIEWS" --out "$DATA"
cd viewer
SCLAW_REVIEW_DATA_DIR="$DATA" SCLAW_REVIEW_DIST_DIR="$DIST" npm run build:human150
python3 -m http.server 4186 --bind 127.0.0.1 --directory "$DIST"
```

打开 `http://127.0.0.1:4186/v3/index.html`。静态文件可放在子目录；不支持直接用 `file://` 打开。

导出使用每个保留题轮的 `sourceControlRoot` 和外部封存 pin，逐字节复制实际投递附件、提示、公共工具、原始答卷与保护模型。题库中的公开任务 JSON 不被冒充为实际投递材料。全部复制文件均记录 SHA-256 和原始来源，`export-audit.json` 留在私有产物目录。L4 画布优先使用认证方案保存的完整模型；已保存的参考方案列表与完整设计域大小分别显示。

sol/luna 筛选按整题全部轮次通过或至少一轮未通过；主因筛选只统计当前未通过轮次。旧评分误判解除后显示为历史归因，不计为当前失败。备注按题号保存在浏览器本地，导出按钮下载全部备注；清除浏览器站点数据会清除备注。

浏览器验收（先启动上述本地服务器）：

```sh
node viewer/scripts/qa-human150.mjs --dist "$DIST" --url http://127.0.0.1:4186/ --output "$QA_REPORT"
```

验收逐一打开 150 题的 268 轮，检查画布、两模型判定、所有 PNG 解码、文件哈希、筛选、导航、图纸缩放、备注持久化及导出。验收文件留在 NAS。运行所需 Playwright/Chromium 安装沿用项目环境。
