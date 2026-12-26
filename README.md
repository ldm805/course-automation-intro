# course-automation-intro

[![CI](https://github.com/ldm805/course-automation-intro/actions/workflows/ci.yml/badge.svg)](https://github.com/ldm805/course-automation-intro/actions/workflows/ci.yml)

个人练习与工具脚本仓库。名字沿用了课程标识，实际内容是两个部分：**课程练习的最小实现**（先放一阶惯性环节和滑动平均滤波）和**日常用得上的小工具**。

## 目录结构

```
.
├── exercises/                 # 练习，按 exNN_ 编号，一个主题一个目录
│   └── ex01_signal_basics/
│       ├── README.md          # 这一节要做什么、验收标准
│       └── signal.py          # 参考实现
├── scripts/                   # 工具脚本
│   └── dir_report.py          # 统计目录里文件后缀分布
├── tests/                     # 单元测试，CI 跑的就是这里
├── .github/workflows/ci.yml   # 推代码自动 lint + 测试
├── pyproject.toml             # pytest 与 ruff 配置
└── requirements-dev.txt
```

## 快速开始

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
ruff check . && pytest -q
```

跑一下工具脚本，看看当前工程都是些什么文件：

```bash
python scripts/dir_report.py .
```

## 练习约定

1. 每个练习一个目录，命名 `exNN_主题`，`NN` 从 01 开始，方便按顺序看。
2. 练习自己的实现新建文件（例如 `my_solution.py`），不要直接改 `signal.py`，那个是参考答案。
3. 每个练习配至少一个测试放在 `tests/`，先写测试再写实现，CI 绿了才算过。
4. 公开展示的代码不写课程真实数据、学生姓名和学号。

## 关于 CI

`.github/workflows/ci.yml` 在每次 push 和 PR 时跑一遍：Python 3.10 和 3.12 各建一个环境，`ruff check` 查风格和明显 bug，`pytest` 跑测试。公开仓库使用标准 runner 不消耗额度，可以随便触发。

## 下一步

- [ ] 补 ex02：PID 位置式/增量式实现与对比
- [ ] 补 ex03：串口数据帧解析
- [ ] 用 `pytest-cov` 出一份覆盖率报告
