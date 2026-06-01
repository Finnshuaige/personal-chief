import { useState, useCallback, useRef, useEffect } from "react";
import { v4 as uuidv4 } from "uuid";
import {
  streamChat,
  getMessages,
  clearMessages,
  listThreads,
  ChatMessage,
  ThreadInfo,
} from "../api/chat";

const THREAD_TITLES_KEY = "chef_thread_titles";

function loadTitles(): Record<string, string> {
  try {
    return JSON.parse(localStorage.getItem(THREAD_TITLES_KEY) || "{}");
  } catch {
    return {};
  }
}

function saveTitle(threadId: string, title: string) {
  const titles = loadTitles();
  titles[threadId] = title;
  localStorage.setItem(THREAD_TITLES_KEY, JSON.stringify(titles));
}

function removeTitle(threadId: string) {
  const titles = loadTitles();
  delete titles[threadId];
  localStorage.setItem(THREAD_TITLES_KEY, JSON.stringify(titles));
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [threads, setThreads] = useState<ThreadInfo[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string>(() => uuidv4());
  const threadIdRef = useRef<string>(activeThreadId);

  // Sync ref
  useEffect(() => {
    threadIdRef.current = activeThreadId;
  }, [activeThreadId]);

  // Load thread list from server
  const refreshThreads = useCallback(async () => {
    try {
      const serverThreads = await listThreads();
      const titles = loadTitles();
      const serverIds = new Set(serverThreads.map((t) => t.thread_id));
      const serverMerged = serverThreads.map((t) => ({
        ...t,
        title: titles[t.thread_id] || t.title,
      }));
      // 合并：服务端优先，但保留本地独有的新线程
      setThreads((prev) => {
        const localOnly = prev.filter((t) => !serverIds.has(t.thread_id));
        return [...localOnly, ...serverMerged];
      });
    } catch {
      // Silent
    }
  }, []);

  // Initial load
  useEffect(() => {
    refreshThreads();
  }, []);

  // Load current thread messages
  const loadActiveThread = useCallback(async () => {
    try {
      const history = await getMessages(activeThreadId);
      setMessages(history || []);
    } catch {
      setMessages([]);
    }
  }, [activeThreadId]);

  useEffect(() => {
    loadActiveThread();
  }, [loadActiveThread]);

  // Switch thread
  const switchThread = useCallback(async (threadId: string) => {
    setActiveThreadId(threadId);
  }, []);

  // Send message
  const sendMessage = useCallback(
    async (text: string, imageUrl: string = "") => {
      if ((!text.trim() && !imageUrl) || isStreaming) return;

      const userMsg: ChatMessage = {
        role: "user",
        content: text,
        imageUrl: imageUrl || undefined,
      };

      setMessages((prev) => [...prev, userMsg]);
      setIsStreaming(true);
      setError(null);

      // Save title from first message
      const titleText = text || (imageUrl ? "图片识别" : "新对话");
      saveTitle(threadIdRef.current, titleText.slice(0, 30));
      // 立即更新侧边栏标题
      const shortTitle = titleText.slice(0, 30);
      setThreads((prev) =>
        prev.map((t) =>
          t.thread_id === threadIdRef.current
            ? { ...t, title: shortTitle, preview: titleText.slice(0, 50) }
            : t
        )
      );

      let assistantContent = "";

      try {
        setMessages((prev) => [...prev, { role: "assistant", content: "" }]);

        await streamChat(
          text || "请帮我识别图片中的食材并推荐菜谱",
          imageUrl,
          threadIdRef.current,
          {
            onProgress: (event) => {
              // 阶段进度回调 — 可用于驱动进度条 UI
              console.log(
                `[${event.stage}] ${event.message} (${event.progress}%)`
              );
            },
            onContent: (text) => {
              // 内容逐段追加 — 驱动对话气泡实时渲染
              assistantContent += text;
              setMessages((prev) => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  content: assistantContent,
                };
                return updated;
              });
            },
            onError: (msg) => {
              setError(msg);
            },
            onDone: (event) => {
              console.log(`✅ 完成，耗时 ${event.elapsed_sec}s`);
            },
          }
        );

        // Refresh thread list after successful response
        refreshThreads();
      } catch (e) {
        setError(e instanceof Error ? e.message : "请求失败");
        setMessages((prev) => {
          const updated = [...prev];
          updated[updated.length - 1] = {
            ...updated[updated.length - 1],
            content:
              assistantContent ||
              "抱歉，服务暂时不可用。请稍后重试，或手动输入您有的食材清单。",
          };
          return updated;
        });
      } finally {
        setIsStreaming(false);
      }
    },
    [isStreaming, refreshThreads]
  );

  // Clear chat
  const clearChat = useCallback(async () => {
    await clearMessages(threadIdRef.current);
    removeTitle(threadIdRef.current);
    const newId = uuidv4();
    setActiveThreadId(newId);
    setMessages([]);
    refreshThreads();
  }, [refreshThreads]);

  // Delete a specific thread
  const deleteThread = useCallback(
    async (threadId: string) => {
      await clearMessages(threadId);
      removeTitle(threadId);
      if (threadId === activeThreadId) {
        const newId = uuidv4();
        setActiveThreadId(newId);
        setMessages([]);
      }
      refreshThreads();
    },
    [activeThreadId, refreshThreads]
  );

  // New conversation
  const newChat = useCallback(() => {
    const newId = uuidv4();
    setActiveThreadId(newId);
    setMessages([]);
    // 立即在侧边栏显示，不等后端确认
    setThreads((prev) => [
      { thread_id: newId, title: "🆕 新对话", preview: "点击发送消息开始对话" },
      ...prev,
    ]);
  }, []);

  return {
    messages,
    isStreaming,
    error,
    threads,
    activeThreadId,
    sendMessage,
    clearChat,
    switchThread,
    deleteThread,
    newChat,
    refreshThreads,
  };
}