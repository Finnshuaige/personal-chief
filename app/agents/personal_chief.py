from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, AIMessageChunk, AIMessage
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END
from app.common.logger import logger
from app.agents.state import ChefState
from app.agents.perception import perception_node
from app.agents.research import research_node
from app.agents.curation import curation_node
import os
import sqlite3

from dotenv import load_dotenv
load_dotenv()

# ==================== 共享基础设施 ====================

tavily = TavilySearch(max_results=5, topic="general")

model = init_chat_model(
    model="qwen3.5-plus",
    model_provider="openai",
    base_url=os.getenv("DASHSCOPE_BASE_URL"),
    api_key=os.getenv("DASHSCOPE_API_KEY"),
)

current_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(current_dir, "..", "db", "personal_chief.db")
os.makedirs(os.path.dirname(db_path), exist_ok=True)
conn = sqlite3.connect(db_path, check_same_thread=False)
checkpointer = SqliteSaver(conn)
checkpointer.setup()

# ==================== 路由函数 ====================

def route_start(state: ChefState) -> str:
    """有图片→先走感知，无图片→直接搜索"""
    if state.get("has_image"):
        return "perception"
    return "research"


# ==================== 编排图 ====================

def build_orchestrator():
    """构建 4-agent 编排 StateGraph"""
    workflow = StateGraph(ChefState)
    workflow.add_node("perception", perception_node)
    workflow.add_node("research", research_node)
    workflow.add_node("curation", curation_node)
    workflow.add_conditional_edges(START, route_start, {
        "perception": "perception",
        "research": "research",
    })
    workflow.add_edge("perception", "research")
    workflow.add_edge("research", "curation")
    workflow.add_edge("curation", END)
    return workflow.compile(checkpointer=checkpointer)


orchestrator = build_orchestrator()

# ==================== 对外 API ====================

def search_recipes(prompt: str, image: str, thread_id: str):
    """多 agent 流式对话——分阶段输出，用户可感知每个 agent 的工作"""
    logger.info(f"[用户]: {prompt}, image: {bool(image)}, thread_id: {thread_id}")
    has_image = bool(image and image.strip())

    config = {"configurable": {"thread_id": thread_id}}
    initial_state: ChefState = {
        "messages": [HumanMessage(content=prompt)],
        "user_prompt": prompt,
        "image_url": image if has_image else "",
        "has_image": has_image,
        "ingredients_report": "",
        "search_results": "",
        "final_report": "",
        "next_step": "perception" if has_image else "research",
    }

    try:
        for update in orchestrator.stream(
            initial_state, config, stream_mode="updates"
        ):
            for node_name, node_output in update.items():
                if node_name == "perception":
                    report = node_output.get("ingredients_report", "")
                    yield f"👁️ **食材分析**\n\n{report}\n\n---\n\n"
                elif node_name == "research":
                    yield "🔍 **菜谱搜索完成，正在评分排序...**\n\n"
                elif node_name == "curation":
                    final = node_output.get("final_report", "")
                    yield final

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[错误]: {error_msg}")
        if "DataInspectionFailed" in error_msg or "data_inspection_failed" in error_msg:
            yield "抱歉，当前内容触发了安全审核。请尝试更换食材描述或稍后重试。"
        else:
            yield "小厨临时掉线了，请稍后重试 🙇"

# 清空会话
def clear_messages(thread_id: str):
    """清空会话"""
    logger.info(f"清空历史消息，thread_id: {thread_id}")
    checkpointer.delete_thread(thread_id)

# 列出所有会话线程
def list_threads() -> list[dict]:
    """列出所有线程，返回 thread_id + 首条用户消息作为标题"""
    import json as _json
    threads = []
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT DISTINCT thread_id FROM checkpoints 
            WHERE checkpoint_ns = '' 
            ORDER BY thread_id DESC
        """)
        for (tid,) in cur.fetchall():
            cur.execute(
                "SELECT metadata FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = '' ORDER BY checkpoint_id ASC LIMIT 1",
                (tid,),
            )
            meta_row = cur.fetchone()
            title = "新对话"
            if meta_row and meta_row[0]:
                try:
                    meta = _json.loads(meta_row[0])
                    title = meta.get("source", "新对话")
                except Exception:
                    pass

            cur.execute(
                "SELECT checkpoint FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = '' ORDER BY checkpoint_id DESC LIMIT 1",
                (tid,),
            )
            cp_row = cur.fetchone()
            preview = ""
            if cp_row:
                try:
                    cp = _json.loads(cp_row[0])
                    msgs = cp.get("channel_values", {}).get("messages", [])
                    if msgs:
                        first = msgs[0]
                        content = first.get("content", "")
                        if isinstance(content, list):
                            for part in content:
                                if isinstance(part, dict) and part.get("type") == "text":
                                    preview = str(part.get("text", ""))[:50]
                                    break
                        elif isinstance(content, str):
                            preview = content[:50]
                except Exception:
                    pass

            if not preview:
                preview = title

            threads.append({
                "thread_id": tid,
                "title": title,
                "preview": preview,
            })
        cur.close()
    except Exception as e:
        logger.error(f"列出线程失败: {e}")
    return threads

# 查询会话历史
def get_messages(thread_id: str) -> list[dict[str, str]]:
    """获取会话历史"""
    logger.info(f"获取历史消息，thread_id: {thread_id}")

    # 根据 thread_id 查询 checkpoint
    checkpoint = checkpointer.get({"configurable": {"thread_id": thread_id}})

    # 如果不存在，返回空列表
    if not checkpoint:
        return []

    # 安全获取 messages
    channel_values = checkpoint.get("channel_values")
    if not channel_values:
        return []

    messages = channel_values.get("messages", [])
    if not messages:
        return []

    # 转换消息格式
    result = []
    for msg in messages:
        if not msg.content:
            continue

        if isinstance(msg, HumanMessage):
            result.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage):
            result.append({"role": "assistant", "content": msg.content})

    return result