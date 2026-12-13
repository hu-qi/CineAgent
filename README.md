# CineAgent

Agent-native Cinematic Creation Engine ｜ ShotPilot 一句话导演 / HOMEECHO 乡映

这是双应用工程的 **0.1.0 开发版，不是已通过真实模型验收的参赛成品**。详见 [验收矩阵](docs/acceptance.md)。

## 本地运行

需要 Python 3.11–3.13、FFmpeg/FFprobe（含 libx264 与 drawtext）、uv。macOS: brew install uv ffmpeg；Ubuntu: apt install ffmpeg。

    cp .env.example .env
    uv sync --extra dev
    uv run uvicorn cineagent.api:app --host 127.0.0.1 --port 8000 --no-access-log

访问 http://127.0.0.1:8000/shotpilot 与 http://127.0.0.1:8000/homeecho，独立 UI、共享 API。Swagger: /docs。

默认 demo 规则规划 + MOCK 测试图，完全不消耗模型额度。不是 AI 视频。项目本地存储在 data/，浏览器可恢复最近项目。请勿将当前单机服务暴露公网。

## 真实模式

    uv sync --extra agent --extra dev

在 .env 配置 AGENT_RUNTIME=openjiuwen、LLM_PROVIDER、LLM_BASE_URL、LLM_MODEL、LLM_API_KEY；VIDEO_PROVIDER=xing、XING_VIDEO_API_KEY（官方模型 ID Xing-Video2.1）。设置 APP_ACCESS_KEY 为强随机本地访问凭证，界面输入它而非模型密钥。也可配置 seedance 与实际开通的 Seedance 2.5 Flash 模型 ID。密钥不进 Git。默认每项目最多 3 次视频提交；20–30 秒 Xing 计划分为两段。用户明确批准后才调用。

真实模式尚未运行验收。接口来源与限制见 docs/adr/001-runtime.md。运行时使用 ReActAgent 与 LocalFunction 安全白名单工具；原生 SkillManager、Session、Workflow 尚未集成验证，AgentScope 不可用。禁止将离线规则称为 Agent。

## 测试

    uv run pytest -q
    uv run python -m compileall -q cineagent
    node --check web/studio.js

真实 Agent smoke: 配置 LLM 后运行 uv run pytest -q tests/test_agent_live.py；需要显式设置 RUN_LIVE_AGENT=1。不会调用视频模型。

## 架构

    ShotPilot / HOMEECHO
        -> FastAPI -> Runtime adapter -> ReActAgent + scoped skill tools
                   -> Film IR -> provider compiler -> approved generation plan
                   -> Xing / Seedance / Mock -> FFmpeg -> FFprobe -> MP4
                   -> SQLite projects, versions, budget, task IDs, events -> SSE

- [ShotPilot](apps/shotpilot/README.md)
- [HOMEECHO](apps/homeecho/README.md)
- [验收矩阵](docs/acceptance.md)
- [8 分钟路演脚本](docs/pitch/demo.md)

技术取舍：为了无 Node 构建依赖的单机闭环，第一版使用原生 HTML/CSS/ES modules 与 Python sqlite3，未采用需求中的 React/Vite、SQLAlchemy。工作流由明确的代码状态机驱动。未部署公网，不含真实样片；不要将此版本标记为完成。
