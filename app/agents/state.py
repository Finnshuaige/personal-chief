"""
Phase 1 — 共享状态类型
所有 agent node 通过 ChefState 传递数据
add_messages reducer 确保节点返回的消息追加而非覆盖
"""
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages


class ChefState(TypedDict):
    # ---- 输入层 ----
    messages: Annotated[list, add_messages]  # LangGraph 要求字段，自动追加
    user_prompt: str                         # 用户原始输入
    image_url: str                           # 图片 URL，空字符串 = 无图
    has_image: bool                          # 是否有图片

    # ---- 👁️ 感知层产出 ----
    ingredients_report: str                  # 食材识别结果

    # ---- 🔍 搜索层产出 ----
    search_results: str                      # 候选菜谱

    # ---- 🎯 策展层产出 ----
    final_report: str                        # 最终推荐报告

    # ---- 路由控制 ----
    next_step: str                           # perception | research | curation | finished