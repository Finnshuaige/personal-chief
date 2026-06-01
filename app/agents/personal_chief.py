"""
🍳 私厨主厨 — LangGraph 编排中枢
四节点条件路由：预处理 → 感知(可选) → 搜索 → 策展
SSE 流式输出（W3C Server-Sent Events 标准协议）
"""
import json as _json
import time

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END

from app.common.logger import logger
from app.common.resources import resources
from app.agents.state import ChefState
from app.agents.perception import create_perception_node, create_preprocess_node
from app.agents.research import create_research_node
from app.agents.curation import create_curation_node

load_dotenv()

# ==================== 初始化资源 ====================
resources.init()

# ==================== 节点工厂（从 ResourceManager 注入共享实例） ====================
preprocess_node = create_preprocess_node(resources.text_model)
perception_node = create_perception_node(resources.text_model, resources.vision_model)
research_node = create_research_node(resources.text_model, resources.tavily)
curation_node = create_curation_node(resources.text_model)

# ==================== 条件路由 ====================
def route_after_preprocess(state: ChefState) -> str:
    """
    预处理后路由决策：
    - 有图片 → 先走感知节点（多模态视觉模型识别食材）
    - 无图片 → 直接走搜索节点（预处理已完成文本→食材清单归一化）
    """
    if state.get("has_image"):
        logger.info("[路由] 有图片 → perception")
        return "perception"
    logger.info("[路由] 无图片 → research（预处理已归一化食材清单）")
    return "research"

# ==================== 编排图：四节点 StateGraph ====================
workflow = StateGraph(ChefState)

# 注册节点
workflow.add_node("preprocess", preprocess_node)   # 新增：文本预处理归一化
workflow.add_node("perception", perception_node)    # 图片食材识别
workflow.add_node("research", research_node)        # Tavily 联网搜索
workflow.add_node("curation", curation_node)        # 评分排序 + 模板输出

# 边定义 — 关键数据流向
workflow.add_edge(START, "preprocess")
workflow.add_conditional_edges(
    "preprocess",
    route_after_preprocess,
    {
        "perception": "perception",
        "research": "research",
    },
)
workflow.add_edge("perception", "research")
workflow.add_edge("research", "curation")
workflow.add_edge("curation", END)

orchestrator = workflow.compile(checkpointer=resources.checkpointer)

# ==================== 对外 API：SSE 流式输出 ====================
def search_recipes(prompt: str, image: str, thread_id: str):
    """
    SSE 流式输出 — 符合 W3C Server-Sent Events 规范。

    事件类型：
    - event: progress  → 阶段进度（前端可显示进度条/状态指示器）
    - event: content   → 最终文本内容（前端逐字追加到对话气泡）
    - event: error     → 错误信息
    - event: done      → 流结束信号（含耗时统计）
    """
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
        "next_step": "preprocess",
    }

    def _emit(event_type: str, data: dict | str) -> str:
        """构造一条标准 SSE 消息（event + data 双字段）。"""
        if isinstance(data, dict):
            payload = _json.dumps(data, ensure_ascii=False)
        else:
            # 纯文本中的换行需要转义，防止破坏 SSE 帧
            payload = data.replace("\n", "\\n")
        return f"event: {event_type}\ndata: {payload}\n\n"

    try:
        # ===== 阶段 1：预处理 =====
        yield _emit("progress", {
            "stage": "preprocess",
            "message": "🧠 正在理解你的需求...",
            "progress": 10,
        })
        start = time.time()

        for update in orchestrator.stream(initial_state, config, stream_mode="updates"):
            for node_name, node_output in update.items():
                # ===== 阶段 2：预处理完成 / 感知 =====
                if node_name == "preprocess":
                    yield _emit("progress", {
                        "stage": "preprocess",
                        "message": "✅ 食材清单整理完成",
                        "progress": 25,
                        "detail": node_output.get("ingredients_report", "")[:200],
                    })

                elif node_name == "perception":
                    yield _emit("progress", {
                        "stage": "perception",
                        "message": "👁️ 正在识别图片中的食材...",
                        "progress": 40,
                    })
                    report = node_output.get("ingredients_report", "")
                    yield _emit("progress", {
                        "stage": "perception",
                        "message": "✅ 食材识别完成",
                        "progress": 50,
                        "detail": report[:200],
                    })

                # ===== 阶段 3：搜索 =====
                elif node_name == "research":
                    yield _emit("progress", {
                        "stage": "research",
                        "message": "🔍 正在搜索最佳菜谱...",
                        "progress": 60,
                    })

                # ===== 阶段 4：策展 → 最终输出 =====
                elif node_name == "curation":
                    yield _emit("progress", {
                        "stage": "curation",
                        "message": "🎯 正在评分排序，为你精选最佳方案...",
                        "progress": 80,
                    })
                    final = node_output.get("final_report", "")
                    elapsed = time.time() - start
                    yield _emit("content", final)
                    yield _emit("done", {
                        "elapsed_sec": round(elapsed, 1),
                        "message": f"✅ 完成，总耗时 {elapsed:.1f}s",
                    })

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[错误]: {error_msg}")
        if "DataInspectionFailed" in error_msg or "data_inspection_failed" in error_msg:
            yield _emit("error", {
                "message": "当前内容触发了安全审核，请尝试更换食材描述或稍后重试。"
            })
        else:
            yield _emit("error", {
                "message": "小厨临时掉线了，请稍后重试 🙇"
            })

# ==================== 会话管理 ====================
def clear_messages(thread_id: str):
    resources.checkpointer.delete_thread(thread_id)
    logger.info(f"[会话] 已清空, thread_id: {thread_id}")


def list_threads() -> list[dict]:
    threads = []
    try:
        cur = resources.conn.cursor()
        cur.execute(
            "SELECT DISTINCT thread_id FROM checkpoints "
            "WHERE checkpoint_ns = '' ORDER BY thread_id DESC"
        )
        for (tid,) in cur.fetchall():
            cur.execute(
                "SELECT metadata FROM checkpoints "
                "WHERE thread_id = ? AND checkpoint_ns = '' "
                "ORDER BY checkpoint_id ASC LIMIT 1",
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
                "SELECT checkpoint FROM checkpoints "
                "WHERE thread_id = ? AND checkpoint_ns = '' "
                "ORDER BY checkpoint_id DESC LIMIT 1",
                (tid,),
            )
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
    checkpoint = resources.checkpointer.get({"configurable": {"thread_id": thread_id}})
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