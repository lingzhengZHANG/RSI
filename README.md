# RSI · project4test

RSI（递归自我改进）工作区，按三类内容组织：

```
project4test/
├── docs/       方案与复盘文档（01–07）
├── insight/    论文洞察页（RSI洞察.html + 论文库 + 知识库）
└── code/       可运行实现（scaffold / rsi_loop / rsi_v2）
```

## 目录说明

### docs/ — 方案与复盘

| 文件 | 内容 |
|---|---|
| [01-总览与流程图.html](docs/01-总览与流程图.html) | 一页看懂：流程图、联通图、经验生命周期、五阶段 |
| [02-关键机制.md](docs/02-关键机制.md) | 联通方案、严重度、版本号、经验累积机制、本机部署 |
| [03-执行手册与SOP.md](docs/03-执行手册与SOP.md) | P0–P4 详细步骤、验收清单、日常 SOP |
| [04-业务新洞察.html](docs/04-业务新洞察.html) / [.md](docs/04-业务新洞察.md) | 业务洞察（可视化版 / 文字版） |
| [05-RSI打通-完整流程.md](docs/05-RSI打通-完整流程.md) | rsi_loop 打通全流程说明 |
| [06-RSI评审与优化.md](docs/06-RSI评审与优化.md) | rsi_loop 评审 + rsi_v2 优化方案 |
| [07-扩展评测与缺陷修复.md](docs/07-扩展评测与缺陷修复.md) | 第二轮扩展评测与缺陷修复 |

### insight/ — 论文洞察页

- 打开 [RSI洞察.html](insight/RSI洞察.html) 浏览 63 篇论文图谱
- [RSI-KB.md](insight/RSI-KB.md)：论文知识库
- `assets/`：页面样式与数据脚本
- 论文全文通过页面内 arXiv / OpenReview 链接查看，不再存放本地 PDF

### code/ — 可运行实现

| 目录 | 说明 | 运行 |
|---|---|---|
| [scaffold/](code/scaffold/README.md) | 经验积累最小骨架（提取 → 聚类 → 入库 → 检索 → 周报） | `cd code/scaffold && python3 -m evolution.cli demo` |
| [rsi_loop/](code/rsi_loop/README.md) | RSI 打通基础版（report v2 → 台账 → 经验 → 周报） | `cd code/rsi_loop && python3 pipeline.py` |
| [rsi_v2/](code/rsi_v2/README.md) | 评审优化版（契约/台账/治理/门禁/注入/周报） | `cd code/rsi_v2 && python3 pipeline.py` |

均为 Python 3.9+ 标准库，无第三方依赖。
