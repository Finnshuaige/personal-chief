"""
🎯 策展 Agent — 对候选菜谱评分排序并按模板格式化输出
纯 LLM 推理，不依赖外部工具，保证输出风格统一
"""
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from app.common.logger import logger
from app.agents.state import ChefState

CURATION_PROMPT = """你是菜谱策展师，从候选菜谱中精选最合适的推荐给用户。

## 评分标准
- 营养（1-5⭐）：蛋白质+维生素+膳食纤维
- 难度（1-5⭐）：越低越好（耗时短+步骤少+不易翻车）

## 输出模板（推荐 2-3 道）

> **🍳 菜名**
>
> | 维度 | 评分 | 一句话 |
> |------|------|--------|
> | 营养 | ⭐⭐⭐⭐ | 高蛋白低脂 |
> | 难度 | ⭐⭐ | 15分钟零翻车 |
>
> **为什么选它**
> （一两句话推荐理由）
>
> **你需要**
> 已有：xxx | 需购买：xxx
>
> **动手做**
> 1. xxx
> 2. xxx
>
> **小贴士**
> 一条实用技巧

每道菜用 `---` 分割，末尾一句暖心总结。不输出图片链接或"参考图片"。"""


def create_curation_node(model: BaseChatModel):
    def curation_node(state: ChefState) -> dict:
        logger.info("[策展] 开始评分排序...")
        search_results = state.get("search_results", "")
        ingredients = state.get("ingredients_report", "")
        user_content = f"食材：\n{ingredients}\n\n候选菜谱：\n{search_results}"
        try:
            response = model.invoke([SystemMessage(content=CURATION_PROMPT), HumanMessage(content=user_content)])
            result = str(response.content)
        except Exception as e:
            logger.error(f"[策展] 策展失败: {e}")
            result = f"## 菜谱推荐\n\n根据 {state.get('user_prompt', '食材')} 的相关搜索结果，以下是精选推荐。\n\n{search_results[:800]}"
        logger.info(f"[策展] 完成，{len(result)} 字")
        return {"final_report": result, "next_step": "finished"}
    return curation_node