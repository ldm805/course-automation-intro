# course-automation-intro

[![CI](https://github.com/ldm805/course-automation-intro/actions/workflows/ci.yml/badge.svg)](https://github.com/ldm805/course-automation-intro/actions/workflows/ci.yml)

个人练习与工具脚本仓库。名字沿用了课程标识，实际内容是两个部分：**课程里用得上的最小实现**（信号环节、PID）和**日常小工具**。

## 目录结构

```
.
├── exercises/                  # 练习，按 exNN_ 编号
│   ├── ex01_signal_basics/     # 一阶惯性环节 + 滑动平均滤波
│   ├── ex02_pid/               # 位置式/增量式 PID + 抗积分饱和
│   ├── ex03_serial_frames/     # 串口帧解析 + 超时重传链路
│   └── ex04_step_plot/         # 阶跃响应对比图（matplotlib）
├── scripts/
│   └── dir_report.py           # 统计目录文件后缀分布
├── tests/                      # 单元测试，CI 跑的就是这里
├── .github/workflows/ci.yml    # lint + 测试 + 覆盖率门槛
├── pyproject.toml              # pytest / ruff / coverage 配置
└── requirements-dev.txt
```

## 快速开始

```bash
git clone git@github.com:ldm805/course-automation-intro.git
cd course-automation-intro
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
ruff check . && pytest -q
```

看看当前工程都是些什么文件：

```bash
python scripts/dir_report.py . --top 5
```

画阶跃响应对比图（生成到 `outputs/step_response.png`）：

```bash
python exercises/ex04_step_plot/plot_step.py --save outputs/step_response.png
```

## 练习约定

1. 每个练习一个目录，命名 `exNN_主题`，`NN` 从 01 开始。
2. 自己的实现写进 `my_solution.py` 之类的文件，不要改参考答案。
3. 每个练习至少配一个测试，CI 绿了才算过。
4. 公开展示的代码不写学生姓名、学号和真实课程数据。

## CI 与覆盖率

`.github/workflows/ci.yml` 在 push 和 PR 时执行，三件事：

- Python 3.10 与 3.12 双版本矩阵；
- `ruff check .` 查风格和常见 bug；
- `pytest --cov --cov-fail-under=80`，**行覆盖率低于 80% 直接失败**并打印未覆盖行号。

公开仓库用标准 runner 不消耗额度，可以随便触发。看 HTML 报告：

```bash
pytest --cov --cov-report=html
# 然后打开 htmlcov/index.html
```

当前状态：49 个测试通过，行覆盖率 98.1%。

## 进度

- [x] ex01 一阶惯性环节与滑动平均滤波
- [x] ex02 PID（位置式 / 增量式 / 抗积分饱和）
- [x] ex03 串口数据帧解析（含校验和与丢包重传）
- [x] ex04 用 matplotlib 画阶跃响应对比图
