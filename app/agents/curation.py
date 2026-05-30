"""
Phase 1 — 🎯 策展 Agent
职责：对候选菜谱评分排序 + 按模板格式化输出
特点：纯 LLM 推理，无外部工具，保证输出风格统一
"""
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from app.common.logger import logger
from app.agents.state import ChefState


CURATION_PROMPT = """你是菜谱策展师，负责从候选菜谱中精选最合适的推荐给用户。

## 评分标准
- 营养（1-5⭐）：蛋白质+维生素+膳食纤维
- 难度（1-5⭐）：越低越好（耗时短+步骤少+不易翻车）

## 输出模板（只推荐 2-3 道）

> **🍳 菜名**
>
> | 维度 | 评分 | 一句话 |
> |------|------|--------|
> | 营养 | ⭐⭐⭐⭐ | 高蛋白低脂 |
> | 难度 | ⭐⭐ | 15分钟零翻车 |
>
> **为什么选它**
> （一两句话说明推荐理由）
>
> **你需要**
> 已有：xxx | 需购买：xxx
>
> **动手做**
> 1. xxx
> 2. xxx
> 3. xxx
>
> **小贴士**
> 一条实用技巧

---

每道菜之间用 `---` 分割，末尾一句暖心总结。不要输出图片链接或"参考图片"。"""


def curation_node(state: ChefState) -> dict:
    """策展节点：评分排序 + 格式化 → 写入 final_report"""

    logger.info("[策展] 开始评分排序...")

    search_results = state.get("search_results", "")
    ingredients = state.get("ingredients_report", "")

    curation_model = init_chat_model(
        model="qwen3.5-plus",
        model_provider="openai",
        base_url=os.getenv("DASHSCOPE_BASE_URL"),
        api_key=os.getenv("DASHSCOPE_API_KEY"),
    )

    user_content = f"""食材情况：
{ingredients}

候选菜谱：
{search_results}

请精选 2-3 道最合适的菜谱并按模板输出。"""

    response = curation_model.invoke([
        SystemMessage(content=CURATION_PROMPT),
        HumanMessage(content=user_content),
    ])

    result = str(response.content)
    logger.info(f"[策展] 完成，{len(result)} 字")
    return {
        "final_report": result,
        "next_step": "finished",
    }