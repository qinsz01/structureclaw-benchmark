# L4 小样本试验生成器（准备稿）

本增量用于 NAS 上的隔离开发试验，不创建 `corpora/` 版本，不改变旧评分、正式入口、pin 或资格。尚未实现 C/M，不能据此启动完整试验或声称完成前沿设计校准。

`probe_v6.py` 接受维护者预先固定的分层抽样文件，保留原题 t1 的结构及来源字段，输出独立单轮变体。A 的参考由 `mechanics_v6.reference_a` 独立计算；B 复制原私参，重新生成施工图。图片审阅清单始终以 `actualVisualReviewComplete=false` 输出，必须另存维护者实际审阅记录，不能把生成清单当作看图证明。

```sh
python -m scripts.research300_v3.probe_v6 --variant B --sample NAS/SAMPLE.json --output NAS/B-draft --review NAS/B-rendering.json
python -m scripts.research300_v3.probe_v6 --variant A --sample NAS/SAMPLE.json --references NAS/A-references --output NAS/A-draft --review NAS/A-generation.json
python -m unittest scripts.research300_v3.test_probe_v6
node --test scripts/research300_v3/test_evaluate_v36.cjs
python -m scripts.research300_v3.audit_probe_v6 --sample NAS/SAMPLE.json --edition NAS/B-draft --output NAS/B-source-audit.json
```

`evaluate-v36.cjs` 和工程指标模块是 v3.5 的独立复制，只增加每项指标的组合域选择；原文件保持不变。相关自身、等价、物理篡改及维护者原生检查入口为 `check-corpus-v36.cjs` 和 `check_native_v36.cjs`。当前闭包只覆盖这些开发检查，完整候选入口及其外部 pin 校验尚未实现。

`norms_v6.py` 的 a/b 类稳定系数采用 GB 50017-2017 印刷表，而非重算公式并舍入；规范出处、原版逐项核对、网上转写差异及尚未核验项保留在维护者 NAS 记录。C/M 使用之前仍须完成型钢目录、截面分类、承载力公式和最优性证明。

公开输入会核对附件清单与实际文件一致，B 不允许另发 CSV 或文字中的检查几何表。构件明细图同时列出材料及原转角。结构审计逐项比较原模板及参考设计中的几何、支座、材料、局部轴、名义截面划分和来源字段；B 私参还要求字节相等。这些自动检查不代替逐图目读。
