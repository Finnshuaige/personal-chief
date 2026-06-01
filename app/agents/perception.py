"""
👁️ 感知 Agent — 图片食材识别 + 文本预处理归一化
图片走多模态视觉模型（qwen-vl-max），纯文本走轻量归一化提示词
"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from app.common.logger import logger
from app.agents.state import ChefState

# ==================== 提示词常量 ====================
VISION_PROMPT = """你是专业食材识别师。看到图片后按以下格式输出：

## 🥬 食材清单
| 食材 | 数量 | 新鲜度 | 备注 |
|------|------|--------|------|
| 番茄 | 2个 | ⭐⭐⭐⭐ | 颜色红亮饱满 |
| 鸡蛋 | 3个 | ⭐⭐⭐⭐⭐ | 外壳干净无裂纹 |

新鲜度标准：5⭐=现摘现吃  4⭐=状态良好  3⭐=尽快用掉  2⭐=部分可食用  1⭐=不建议
最后用一两句话总结：几种食材、能做几道菜、是否需要额外采购。"""

PREPROCESS_PROMPT = """你是食材清单整理师。用户会输入一段文字描述（可能是"冰箱里有西红柿鸡蛋"或"我想做红烧肉"），你需要把它整理成结构化的食材清单：

## 🥬 食材清单
| 食材 | 数量 | 备注 |
|------|------|------|
| 番茄 | 2个 | 用户提到 |
| 鸡蛋 | 3个 | 用户提到 |

规则：
- 如果没有明确数量，估算合理用量或标注"适量"
- 如果用户直接说了菜名（如"红烧肉"），列出该菜的核心食材
- 不要编造用户没提到的食材
- 保留用户的口味偏好（如"不要辣""少油"）附加在清单末尾"""


def create_preprocess_node(model: BaseChatModel):
    """文本预处理节点：将用户原始输入归一化为结构化食材清单。
    在所有场景下优先执行，确保后续搜索节点拿到的是归一化的食材数据。"""
    def preprocess_node(state: ChefState) -> dict:
        user_prompt = state.get("user_prompt", "")
        logger.info(f"[预处理] 文本归一化，输入长度 {len(user_prompt)}")
        try:
            response = model.invoke([
                SystemMessage(content=PREPROCESS_PROMPT),
                HumanMessage(content=user_prompt)
            ])
            result = str(response.content)
        except Exception as e:
            logger.error(f"[预处理] 失败: {e}")
            result = user_prompt  # 降级：直接用原始输入
        logger.info(f"[预处理] 完成，{len(result)} 字")
        return {"ingredients_report": result, "next_step": "research"}
    return preprocess_node


def create_perception_node(text_model: BaseChatModel, vision_model: BaseChatModel | None = None):
    """
    图片感知节点。
    - text_model:  文本模型（用于降级回退）
    - vision_model: 多模态视觉模型（如 qwen-vl-max），为 None 时回退到 text_model
    """
    effective_vision = vision_model or text_model

    def perception_node(state: ChefState) -> dict:
        if not state.get("has_image"):
            logger.info("[感知] 无图片，跳过（应由路由层拦截，此处为安全兜底）")
            return {"ingredients_report": state.get("user_prompt", ""), "next_step": "research"}

        logger.info("[感知] 开始分析食材图片...")
        message = HumanMessage(content=[
            {"type": "image_url", "image_url": {"url": state["image_url"]}},
            {"type": "text", "text": "请识别图片中的所有食材并评估新鲜度"},
        ])
        try:
            response = effective_vision.invoke([SystemMessage(content=VISION_PROMPT), message])
            result = str(response.content)
        except Exception as e:
            logger.error(f"[感知] 视觉模型调用失败: {e}，回退到文本模型")
            try:
                fallback_prompt = (
                    f"用户上传了一张食材图片（无法解析），但提供了以下文字描述："
                    f"{state.get('user_prompt', '无')}。请根据文字描述整理食材清单。"
                )
                response = text_model.invoke([HumanMessage(content=fallback_prompt)])
                result = str(response.content)
            except Exception as e2:
                logger.error(f"[感知] 回退也失败: {e2}")
                result = f"图片识别失败 ({str(e)[:50]})，已根据文字输入继续处理。"
        logger.info(f"[感知] 完成，{len(result)} 字")
        return {"ingredients_report": result, "next_step": "research"}
    return perception_node