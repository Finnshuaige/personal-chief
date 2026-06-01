"""
共享资源管理器 — 单例化的 LLM 客户端、搜索工具、数据库连接
使用模块级懒加载 + 线程安全锁 + 显式生命周期管理

设计原则：
1. 模块级实例 _instance 保证全局唯一
2. 懒初始化：首次调用 init() 时才建立连接，避免导入时产生网络开销
3. 显式 shutdown()：FastAPI lifespan 中调用，确保数据库连接优雅关闭
4. 线程安全：threading.Lock 防止并发初始化竞态
"""
import os
import sqlite3
import threading
from typing import Optional
from dataclasses import dataclass, field

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_tavily import TavilySearch
from langgraph.checkpoint.sqlite import SqliteSaver

from app.common.logger import logger


@dataclass
class ResourceManager:
    """大模型客户端与外部工具的单例管理器。

    所有 LangGraph 节点共享同一组资源实例，避免每次图运转重复初始化：
    - text_model:   文本 LLM（搜索 Agent、策展 Agent、预处理节点共用）
    - vision_model: 多模态视觉 LLM（感知节点图片识别专用）
    - tavily:       Tavily 联网搜索工具
    - checkpointer: SQLite 持久化的 LangGraph 检查点
    """

    # ---- 全局单例 ----
    _instance: Optional["ResourceManager"] = field(default=None, init=False)

    # ---- LLM 客户端 ----
    text_model: Optional[BaseChatModel] = None
    vision_model: Optional[BaseChatModel] = None

    # ---- 搜索工具 ----
    tavily: Optional[TavilySearch] = None

    # ---- 数据库 ----
    conn: Optional[sqlite3.Connection] = None
    checkpointer: Optional[SqliteSaver] = None

    # ---- 内部状态 ----
    _initialized: bool = False
    _lock: threading.Lock = field(default_factory=threading.Lock)

    @classmethod
    def get_instance(cls) -> "ResourceManager":
        """获取全局唯一实例（懒创建）。Python 模块天然单例，多次调用返回同一对象。"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def init(self) -> None:
        """初始化所有共享资源（幂等 — 多次调用安全，只执行一次）。"""
        if self._initialized:
            return

        with self._lock:
            if self._initialized:  # 双重检查锁定
                return

            api_key = os.getenv("DASHSCOPE_API_KEY")
            base_url = os.getenv(
                "DASHSCOPE_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1",
            )
            if not api_key:
                raise RuntimeError("DASHSCOPE_API_KEY 未设置，请检查 .env 文件")

            # ---- 1. 文本模型（搜索、策展、预处理共用） ----
            text_model_name = os.getenv("TEXT_MODEL_NAME", "qwen-plus")
            self.text_model = init_chat_model(
                model=text_model_name,
                model_provider="openai",
                base_url=base_url,
                api_key=api_key,
            )
            logger.info(f"[资源] 文本模型 {text_model_name} 初始化完成")

            # ---- 2. 视觉模型（图片食材识别专用） ----
            vision_model_name = os.getenv("VISION_MODEL_NAME", "qwen-vl-max")
            try:
                self.vision_model = init_chat_model(
                    model=vision_model_name,
                    model_provider="openai",
                    base_url=base_url,
                    api_key=api_key,
                )
                logger.info(f"[资源] 视觉模型 {vision_model_name} 初始化完成")
            except Exception as e:
                logger.warning(
                    f"[资源] 视觉模型 {vision_model_name} 不可用: {e}，"
                    f"图片识别将回退到文本模型"
                )
                self.vision_model = None

            # ---- 3. Tavily 搜索工具 ----
            self.tavily = TavilySearch(max_results=5, topic="general")
            logger.info("[资源] Tavily 搜索工具初始化完成")

            # ---- 4. SQLite 检查点持久化 ----
            current_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(current_dir, "..", "db", "personal_chief.db")
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
            self.conn = sqlite3.connect(db_path, check_same_thread=False)
            self.checkpointer = SqliteSaver(self.conn)
            self.checkpointer.setup()
            logger.info(f"[资源] SQLite 检查点初始化完成: {db_path}")

            self._initialized = True

    def shutdown(self) -> None:
        """优雅关闭 — 释放数据库连接等外部资源。"""
        if self.conn:
            try:
                self.conn.close()
                logger.info("[资源] SQLite 连接已关闭")
            except Exception as e:
                logger.error(f"[资源] 关闭连接失败: {e}")
        self._initialized = False

    # ---- 便捷属性 ----
    @property
    def is_vision_available(self) -> bool:
        """视觉模型是否可用（用于前端判断是否展示图片上传入口等）"""
        return self.vision_model is not None


# ==================== 模块级全局引用（Python 模块天然单例） ====================
# 所有导入此模块的文件共享同一个 resources 实例
resources = ResourceManager.get_instance()
