"""
Phase 1 — 🔍 搜索 Agent
职责：基于食材清单搜索菜谱并提炼可行做法
特点：绑定 TavilySearch 工具，走 agent 循环（思考→搜索→总结）
"""
import os
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from langchain_core.messages import HumanMessage
from langchain_tavily import TavilySearch
from app.common.logger import logger
from app.agents.state import ChefState


RESEARCH_PROMPT = """你是资深食谱搜索师。收到食材清单后：

1. 调用 web_search 搜索 "<食材> 家常做法" 或 "<食材1>+<食材2> 菜谱"
2. 从搜索结果萃取：菜名、核心步骤、调味要点、大概耗时
3. 整理为简洁清单
4. 如果某个菜网上很火但不实用，标注风险

输出格式：
## 🔍 候选菜谱
1. **番茄炒蛋**
   - 步骤：炒蛋备用→炒番茄→合炒调味
   - 耗时：~10分钟
   - 调味：盐、糖、葱花
2. ..."""


def research_node(state: ChefState) -> dict:
    """搜索节点：调用带工具的 research agent → 写入 search_results"""

    logger.info("[搜索] 开始搜索菜谱...")

    ingredients = state.get(
        "ingredients_report",
        state.get("user_prompt", ""),
    )

    research_model = init_chat_model(
        model="qwen3.5-plus",
        model_provider="openai",
        base_url=os.getenv("DASHSCOPE_BASE_URL"),
        api_key=os.getenv("DASHSCOPE_API_KEY"),
    )

    search_tool = TavilySearch(max_results=5, topic="general")

    research_agent = create_agent(
        model=research_model,
        tools=[search_tool],
        system_prompt=RESEARCH_PROMPT,
    )

    result = research_agent.invoke({
        "messages": [HumanMessage(content=f"可用食材：\n{ingredients}")]
    })

    last_msg = result["messages"][-1]
    search_results = (
        str(last_msg.content)
        if hasattr(last_msg, "content")
        else "搜索未返回结果"
    )

    logger.info(f"[搜索] 完成，{len(search_results)} 字")
    return {
        "search_results": search_results,
        "next_step": "curation",
    }