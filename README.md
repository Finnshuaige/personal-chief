# 👨‍🍳 私厨助手

上传食材图片或输入清单，AI 自动识别、搜菜、评分、出菜谱。

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.108+-009688?logo=fastapi)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0+-white?logo=langchain)](https://langchain.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://react.dev)

---

## 预览

| 初始界面  | 食材识别 | 历史记录 |
|-------|----------|----------|
| ![welcome](docs/images/chief-welcome.png) | ![scan](docs/images/chief-ingredient-scan.png) | ![history](docs/images/chief-history-view.png) |

---

## 快速开始

```bash
git clone https://github.com/finn522628/personal-chief.git
cd personal-chief
```

**1. 环境配置**

```bash
cp .env.example .env
# 编辑 .env 填入 API Key
```

必需：
- `DASHSCOPE_API_KEY` — 通义千问多模态模型
- `TAVILY_API_KEY` — 实时食谱搜索

可选：
- `LANGSMITH_API_KEY` — 调用链追踪
- `OSS_ACCESS_KEY_ID / OSS_ACCESS_KEY_SECRET` — 图片上传

**2. 后端**

```bash
pip install uv && uv sync
python -m app.main
```

**3. 前端**

```bash
cd frontend && npm install && npm run dev
```

浏览器打开 `http://localhost:3000`，前后端已通过 Vite proxy 打通。

---

## 架构

---

## 技术栈

| 层 | 技术 |
|----|------|
| 编排 | LangGraph · StateGraph |
| 模型 | 通义千问 qwen-plus (DashScope) |
| 搜索 | Tavily Search API |
| 后端 | FastAPI · Uvicorn · LangChain |
| 前端 | Vite · React 18 · TypeScript · Tailwind CSS |
| 存储 | SQLite (会话记忆) · 阿里云 OSS (图片) |

---

## License

MIT