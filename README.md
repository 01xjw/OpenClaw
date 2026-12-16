# OpenClaw × Radeon Cloud Agents

用一张咖啡店小票、一份销售报表和两个有缺陷的打字程序，学习如何让四个 OpenClaw Agent 分工审查、修复并验证代码。所有在线推理统一指向 **Strata 上的 Qwen4**。练习环境无需下载模型权重。

[中文实验手册](notebooks/Strata_CN.ipynb) · [English workshop](notebooks/Strata_EN.ipynb) · [English setup](README_EN.md) · [Radeon Cloud Agents](https://developer.amd.com.cn/radeon/agents)

> **验证范围**　已在 Windows 上用参考解跑过原始测试，并校验 OpenClaw 2026.7.1 配置。中国站 Strata Qwen4 的实际模型 ID、服务兼容性和在线任务仍待实例验证。不要把离线数据当成模型成绩。

## 整体技术架构

```mermaid
flowchart TB
    User[学员] --> RC[Radeon Cloud Agents]
    RC --> ST[Strata 推理服务]
    ST --> Q[Qwen4]
    User --> NB[Jupyter Notebook 或命令行]
    NB --> Runner[workshop.py]
    Runner --> OC[OpenClaw 内嵌运行时]
    User -. 可选交互 .-> GW[OpenClaw Gateway]
    GW --> OC
    OC -. 统一模型调用 .-> ST
    OC --> Main[Main 规划与汇总]
    Main --> P[Performance 性能审查]
    Main --> R[Readability 可读性审查]
    P --> Notes[两份独立审查意见]
    R --> Notes
    Notes --> Summary[Main 汇总]
    Summary --> F[Fixer 修复]
    F --> Tests[pytest 和原始 verify.py]
    Tests -. 失败反馈 .-> F
    Runner --> OCR[RapidOCR 文字提取]
    OCR --> Skill[ocr-reader Skill]
    Skill --> Main
    style RC fill:#991b1b,color:#fff
    style ST fill:#b91c1c,color:#fff
    style OC fill:#1e40af,color:#fff
```

图中的角色连线表示任务流。Python 调度器负责启动 OpenClaw、并行派发两份审查、收集文件和执行测试。批处理用 `openclaw agent --local`，本地运行的是 Agent，模型仍通过 HTTPS 调用。审查员只有读取工具。Main 和 Fixer 可在各自工作区读写。每个角色都指定同一模型，禁用备用路由。

## 1 · 在 Radeon Cloud 准备服务

1. 登录中国站 [Agents](https://developer.amd.com.cn/radeon/agents)，在 **Local AI → Change the model** 里选择 **Qwen4-35B-A3B**。本次看到的默认选项是 Qwen3.8-Flash-Next。
2. 有可用的 Strata 实例时优先复用。新建实验可选择 **Temporary workspace → 2 h → Start OpenCode**。临时工作区随实例删除，结束前需导出报告。
3. 工作区就绪后，先从服务说明或启动日志核实推理引擎为 Strata，再确认运行实验的环境能访问其 OpenAI 兼容接口。页面上的模型名不能证明后端引擎，也未必等于 API 模型 ID。若接口只在工作区内可用，请在该工作区内运行实验。不要把 Agents 网页地址当作推理地址。
4. 记录服务入口、推理密钥、模型 ID 和上下文长度。不要把平台登录凭据当作推理密钥。

如果看到 “You already have an active instance”，请保留正在使用的实例，核对首页和「积分与用量」。如果两处都未显示可管理的实例，请联系平台支持核对占用状态。此时尚未进入模型验证阶段。

在一次性工作环境里运行实验。测试会执行模型写入的 Python 代码，工作目录隔离无法代替操作系统沙箱。请勿挂载个人目录、云端管理凭据或 Docker 套接字。

```bash
git clone -b radeon-cloud-strata https://github.com/01xjw/OpenClaw.git
cd OpenClaw
cp .env.example .env
```

用编辑器填写 `.env`，每行一个值，无引号。也可以直接注入同名环境变量，环境变量优先。

| 变量 | 内容 |
|---|---|
| STRATA_BASE_URL | 服务给出的 HTTPS 地址，保留路由前缀，以 /v1 结尾 |
| STRATA_API_KEY | 仅供推理使用的密钥 |
| STRATA_MODEL | 该服务 /v1/models 返回的 Qwen4 完整 ID |
| STRATA_CONTEXT | 实例实际上下文长度，示例为 32768 |

## 2 · 启动实验室

推荐使用容器。构建上下文排除密钥和运行记录。打开终端打印的带令牌 Jupyter 链接，选择中文或英文 Notebook。

```bash
docker build -t rc-openclaw .
docker run --rm -p 127.0.0.1:8888:8888 --env-file .env rc-openclaw
```

也可以在已有的 Node.js 24、Python 3.12 环境中安装。

```bash
npm install -g openclaw@2026.7.1
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt jupyterlab
python strata.py
python workshop.py all
```

Windows PowerShell 用 `.\.venv\Scripts\Activate.ps1` 激活环境。容器退出前请导出需要保留的报告。

## 3 · 逐项验收

`python strata.py` 检查模型列表、聊天、普通与流式工具调用和多轮回传，然后同时发出两条 SSE 请求。分别记录首段文本和完整请求耗时，单位为秒。Token 统计取自服务返回值。预检失败会停止在线实验。

用 `python workshop.py <步骤>` 执行单项，或用 `all` 顺序运行全部练习。每次会在 `.runs/` 下打印新目录，原始练习和验证程序保持不变。

| 步骤 | 学员操作 | 判断依据 |
|---|---|---|
| setup | 查看生成的 openclaw.json 和各角色 AGENTS.md | CLI 配置校验成功，不发起推理 |
| typing | 对比 stats.py 修复前后的百分比运算 | 原始 107 项测试通过 |
| ocr | 核对小票抬头、票号和金额 | CORNER CAFE、2026-0918-0457、380.00 |
| sales | 比较两位审查员对 report.py 的建议 | 总额 856.0、第一名 Linus、两份意见和汇总 |
| challenge | 检查 Fixer 如何修正 typing_stats.py | 4 项测试及 verify.py 结构检查通过 |
| bonus | 比较文字与图片解码 | 两组各 4 项测试，核对四个计算结果 |

审查记录位于每次运行的 `sloppy-sales-reviews/` 和 `catch-the-bug-reviews/`。课堂上请检查报告是否具体指出重复扫描、无用代码和计算错误。修复最多尝试三轮。图片版解码会用原始文字映射补查 OCR 漏识别的字符。RapidOCR 负责识字，语义整理交给 Qwen4。

## 4 · 交互模式

运行 `python workshop.py gateway`，保持终端打开。在另一终端设置相同的 STRATA_API_KEY，使用程序打印的运行目录启动交互界面。

```bash
export OPENCLAW_CONFIG_PATH="<运行目录>/openclaw.json"
export OPENCLAW_STATE_DIR="<运行目录>/state"
openclaw tui
```

可尝试输入「请解释准确率 50% 的含义，并设计三个边界测试」。需要自动派发审查和验证时使用上面的批处理命令。

## 5 · 离线排查与复现

2026-12-16 在 Windows、Python 3.12、Node 24 和 OpenClaw 2026.7.1 上的记录如下。

| 验证方式 | 实际结果 |
|---|---|
| 本地参考解 | 打字 107 项、最终挑战 4 项、两组解码各 4 项通过，原始 verify.py 通过 |
| 原图 OCR 与销售样例 | 小票三个字段匹配，销售结果为 856.0 和 Linus |
| 配置与校验逻辑 | 7 项单元测试通过，中英文 Notebook 格式有效 |
| OpenClaw + 回环接口 | 固定响应驱动工具写入、双审查、汇总和 Fixer，原始验收通过。Gateway 健康检查 HTTP 200 |
| 未验证 | 中国站真实 Qwen4 推理、Docker 镜像构建 |

- `python workshop.py offline` 在新副本应用参考解并检查原始测试、销售结果和 OCR。无需密钥或模型。
- `python tests/replay.py all` 使用回环 HTTP 服务和固定响应测试 OpenClaw CLI。它不会衡量模型的推理质量。
- 401 或 403 时核对推理密钥和站点。404 时检查服务路径及 /v1 是否重复。工具回传或并发测试失败时请检查服务支持的协议及并发限制。
- 完成后关闭不再使用的云服务。避免公开运行目录、会话记录和带令牌的链接。

本项目基于 [code-junki/OpenClaw Workshop](https://github.com/code-junki/OpenClaw) 改编，保留原始练习与验收逻辑。
