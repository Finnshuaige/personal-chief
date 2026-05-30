"""
🔍 搜索 Agent — 基于食材搜索菜谱并提炼做法
绑定搜索工具，走 agent 循环（思考→搜索→总结）
"""
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from app.common.logger import logger
from app.agents.state import ChefState

RESEARCH_PROMPT = """你是资深食谱搜索师。收到食材清单后：

1. 调用 web_search 搜索 "<食材> 家常做法" 或 "<食材1>+<食材2> 菜谱"
2. 萃取菜名、核心步骤、调味要点、大概耗时
3. 整理为简洁清单
4. 网红但不实用的菜，标注风险

输出格式：
## 🔍 候选菜谱
1. **番茄炒蛋** | ⏱~10分钟
   - 步骤：炒蛋备用→炒番茄→合炒调味
   - 调味：盐、糖、葱花"""


def create_research_node(model: BaseChatModel, search_tool: BaseTool):
    research_agent = create_agent(model=model, tools=[search_tool], system_prompt=RESEARCH_PROMPT)

    def research_node(state: ChefState) -> dict:
        logger.info("[搜索] 开始搜索菜谱...")
        ingredients = state.get("ingredients_report") or state.get("user_prompt", "")
        try:
            result = research_agent.invoke({"messages": [HumanMessage(content=f"可用食材：\n{ingredients}")]})
            last_msg = result["messages"][-1]
            search_results = str(last_msg.content) if hasattr(last_msg, "content") else ""
        except Exception as e:
            logger.error(f"[搜索] 搜索失败: {e}")
            search_results = f"搜索暂时不可用，根据已有知识为以下食材推荐：\n{ingredients}"
        logger.info(f"[搜索] 完成，{len(search_results)} 字")
        return {"search_results": search_results or "未找到相关菜谱", "next_step": "curation"}
    return research_node