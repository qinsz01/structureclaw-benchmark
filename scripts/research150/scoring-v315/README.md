# research150 评分 v3.15

research150-v14 的正式评分。`index.cjs` 导出 `evaluate`、`evaluateNumerical`、`oracleAnswer`、`loadJobs`，入口模块是 `scripts/research300_v3/evaluate-v313-rootuz-native-candidate-r2.cjs`。

用到的 119 个源文件都在仓库原位置，路径相对仓库根目录。逐文件 SHA-256 见 `SOURCE-MANIFEST.json`，内部 revision 为 `v3.15-research150-v14`。

和 v3.14 相比只改了两处：
- 六个自由度全部固定的节点上的集中质量不再比较；
- 只有一个 current 场景时，接受 primary 这个别名。

其余检查都不变：自由节点质量、实际模型和荷载、原生证据、报告数值的符号和控制位置。工程利用率要求 ≤1.0，造价要求 ≤ 认证最优 ×1.03。

运行时由调用方提供题库参考、封存答卷和原生执行证据，这些材料不进仓库。参考 Python 用环境变量 `SCLAW_V36_REFERENCE_PYTHON` 指定。L4 的文字报告还要由维护者核对事实，数值通过不能代替这一步。
