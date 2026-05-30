"""
Phase 1 — 👁️ 感知 Agent
职责：识别图片中的食材并评估新鲜度
特点：纯 LLM 调用，无外部工具，低延迟
"""
import os
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from app.common.logger import logger
from app.agents.state import ChefState


PERCEPTION_PROMPT = """你是专业食材识别师。看到图片后按以下格式输出：

## 🥬 食材清单
| 食材 | 数量 | 新鲜度 | 备注 |
|------|------|--------|------|
| 番茄 | 2个 | ⭐⭐⭐⭐ | 颜色红亮饱满 |
| 鸡蛋 | 3个 | ⭐⭐⭐⭐⭐ | 外壳干净无裂纹 |

新鲜度标准：5⭐=现摘现吃 4⭐=状态良好 3⭐=尽快用掉 2⭐=部分可食用 1⭐=不建议

最后用一两句话总结：总共几种食材、大概能做几道菜、需不需要额外采购。"""


def perception_node(state: ChefState) -> dict:
    """感知节点：分析图片食材 → 写入 ingredients_report"""

    if not state.get("has_image"):
        logger.info("[感知] 无图片，跳过")
        return {
            "ingredients_report": state.get("user_prompt", ""),
            "next_step": "research",
        }

    logger.info("[感知] 开始分析食材图片...")

    perception_model = init_chat_model(
        model="qwen3.5-plus",
        model_provider="openai",
        base_url=os.getenv("DASHSCOPE_BASE_URL"),
        api_key=os.getenv("DASHSCOPE_API_KEY"),
    )

    message = HumanMessage(content=[
        {"type": "image_url", "image_url": {"url": state["image_url"]}},
        {"type": "text", "text": "请识别图片中的所有食材并评估新鲜度"},
    ])

    response = perception_model.invoke(
        [SystemMessage(content=PERCEPTION_PROMPT), message]
    )

    result = str(response.content)
    logger.info(f"[感知] 完成，{len(result)} 字")
    return {
        "ingredients_report": result,
        "next_step": "research",
    }