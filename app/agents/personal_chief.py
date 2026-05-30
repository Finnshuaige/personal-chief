import os
import sqlite3
import json as _json

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, AIMessage
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END

from app.common.logger import logger
from app.agents.state import ChefState
from app.agents.perception import create_perception_node
from app.agents.research import create_research_node
from app.agents.curation import create_curation_node

load_dotenv()

# ==================== 环境变量校验 ====================
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
if not DASHSCOPE_API_KEY:
    raise RuntimeError("DASHSCOPE_API_KEY 未设置，请检查 .env 文件")

# ==================== 共享基础设施（单例） ====================
model = init_chat_model(
    model="qwen3.5-plus",
    model_provider="openai",
    base_url=DASHSCOPE_BASE_URL,
    api_key=DASHSCOPE_API_KEY,
)
tavily = TavilySearch(max_results=5, topic="general")

current_dir = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(current_dir, "..", "db", "personal_chief.db")
os.makedirs(os.path.dirname(db_path), exist_ok=True)
conn = sqlite3.connect(db_path, check_same_thread=False)
checkpointer = SqliteSaver(conn)
checkpointer.setup()

# ==================== 节点工厂（注入共享资源） ====================
perception_node = create_perception_node(model)
research_node = create_research_node(model, tavily)
curation_node = create_curation_node(model)

# ==================== 路由 ====================
def route_start(state: ChefState) -> str:
    return "perception" if state.get("has_image") else "research"

# ==================== 编排图 ====================
workflow = StateGraph(ChefState)
workflow.add_node("perception", perception_node)
workflow.add_node("research", research_node)
workflow.add_node("curation", curation_node)
workflow.add_conditional_edges(START, route_start, {"perception": "perception", "research": "research"})
workflow.add_edge("perception", "research")
workflow.add_edge("research", "curation")
workflow.add_edge("curation", END)
orchestrator = workflow.compile(checkpointer=checkpointer)

# ==================== 对外 API ====================
def search_recipes(prompt: str, image: str, thread_id: str):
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
        for update in orchestrator.stream(initial_state, config, stream_mode="updates"):
            for node_name, node_output in update.items():
                if node_name == "perception":
                    report = node_output.get("ingredients_report", "")
                    yield f"👁️ **食材分析**\n\n{report}\n\n---\n\n"
                elif node_name == "research":
                    yield "🔍 **菜谱搜索完成，正在评分排序...**\n\n"
                elif node_name == "curation":
                    yield node_output.get("final_report", "菜谱整理中...")
    except Exception as e:
        error_msg = str(e)
        logger.error(f"[错误]: {error_msg}")
        if "DataInspectionFailed" in error_msg or "data_inspection_failed" in error_msg:
            yield "抱歉，当前内容触发了安全审核，请尝试更换食材描述或稍后重试。"
        else:
            yield "小厨临时掉线了，请稍后重试 🙇"

# ==================== 会话管理 ====================
def clear_messages(thread_id: str):
    checkpointer.delete_thread(thread_id)
    logger.info(f"[会话] 已清空, thread_id: {thread_id}")


def list_threads() -> list[dict]:
    threads = []
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT thread_id FROM checkpoints WHERE checkpoint_ns = '' ORDER BY thread_id DESC")
        for (tid,) in cur.fetchall():
            cur.execute("SELECT metadata FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = '' ORDER BY checkpoint_id ASC LIMIT 1", (tid,))
            meta_row = cur.fetchone()
            title = "新对话"
            if meta_row and meta_row[0]:
                try:
                    meta = _json.loads(meta_row[0])
                    title = meta.get("source", "新对话")
                except Exception:
                    pass

            cur.execute("SELECT checkpoint FROM checkpoints WHERE thread_id = ? AND checkpoint_ns = '' ORDER BY checkpoint_id DESC LIMIT 1", (tid,))
            cp_row = cur.fetchone()
            preview = title
            if cp_row:
                try:
                    cp = _json.loads(cp_row[0])
                    msgs = cp.get("channel_values", {}).get("messages", [])
                    if msgs:
                        content = msgs[0].get("content", "")
                        if isinstance(content, list):
                            for part in content:
                                if isinstance(part, dict) and part.get("type") == "text":
                                    preview = str(part.get("text", ""))[:50]
                                    break
                        elif isinstance(content, str):
                            preview = content[:50]
                except Exception:
                    pass

            threads.append({"thread_id": tid, "title": title, "preview": preview})
        cur.close()
    except Exception as e:
        logger.error(f"[线程列表] 查询失败: {e}")
    return threads


def get_messages(thread_id: str) -> list[dict[str, str]]:
    logger.info(f"[消息历史] thread_id: {thread_id}")
    checkpoint = checkpointer.get({"configurable": {"thread_id": thread_id}})
    if not checkpoint:
        return []
    channel_values = checkpoint.get("channel_values")
    if not channel_values:
        return []
    messages = channel_values.get("messages", [])
    result = []
    for msg in messages:
        if not msg.content:
            continue
        role = "user" if isinstance(msg, HumanMessage) else "assistant"
        result.append({"role": role, "content": str(msg.content)})
    return result