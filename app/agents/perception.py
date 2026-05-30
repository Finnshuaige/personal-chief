"""
👁️ 感知 Agent — 识别图片食材并评估新鲜度
纯 LLM 调用，不依赖外部工具，追求低延迟
"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from app.common.logger import logger
from app.agents.state import ChefState

PERCEPTION_PROMPT = """你是专业食材识别师。看到图片后按以下格式输出：

## 🥬 食材清单
| 食材 | 数量 | 新鲜度 | 备注 |
|------|------|--------|------|
| 番茄 | 2个 | ⭐⭐⭐⭐ | 颜色红亮饱满 |
| 鸡蛋 | 3个 | ⭐⭐⭐⭐⭐ | 外壳干净无裂纹 |

新鲜度：5⭐=现摘现吃  4⭐=状态良好  3⭐=尽快用掉  2⭐=部分可食用  1⭐=不建议
最后用一两句话总结：几种食材、能做几道菜、是否需要额外采购。"""


def create_perception_node(model: BaseChatModel):
    def perception_node(state: ChefState) -> dict:
        if not state.get("has_image"):
            logger.info("[感知] 无图片，跳过")
            return {"ingredients_report": state.get("user_prompt", ""), "next_step": "research"}

        logger.info("[感知] 开始分析食材图片...")
        message = HumanMessage(content=[
            {"type": "image_url", "image_url": {"url": state["image_url"]}},
            {"type": "text", "text": "请识别图片中的所有食材并评估新鲜度"},
        ])
        try:
            response = model.invoke([SystemMessage(content=PERCEPTION_PROMPT), message])
            result = str(response.content)
        except Exception as e:
            logger.error(f"[感知] 识别失败: {e}")
            result = f"图片识别失败 ({str(e)[:50]})，已根据文字输入继续处理。"
        logger.info(f"[感知] 完成，{len(result)} 字")
        return {"ingredients_report": result, "next_step": "research"}
    return perception_node