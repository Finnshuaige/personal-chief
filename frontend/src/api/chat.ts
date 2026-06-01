export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  imageUrl?: string;
}

// ==================== SSE 事件类型（与后端对齐） ====================
export interface SSEProgressEvent {
  stage: string;       // preprocess | perception | research | curation
  message: string;     // 人类可读的阶段描述
  progress: number;    // 0-100 进度百分比
  detail?: string;     // 可选：阶段产出的摘要（如食材清单前200字）
}

export interface SSEDoneEvent {
  elapsed_sec: number;
  message: string;
}

/** SSE 事件回调集合 */
export type SSEEventHandler = {
  onProgress?: (event: SSEProgressEvent) => void;
  onContent?: (text: string) => void;
  onError?: (message: string) => void;
  onDone?: (event: SSEDoneEvent) => void;
};

// ==================== SSE 流式对话（W3C Server-Sent Events 标准协议解析） ====================
export async function streamChat(
  message: string,
  imageUrl: string,
  threadId: string,
  handlers: SSEEventHandler
): Promise<void> {
  const response = await fetch("/api/v1/chat/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      image_url: imageUrl || null,
      thread_id: threadId,
    }),
  });

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) throw new Error("No response body");

  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });

    // 按 SSE 协议解析：每条消息以 \n\n 分隔
    const parts = buffer.split("\n\n");
    // 最后一段可能不完整，保留到下次处理
    buffer = parts.pop() || "";

    for (const part of parts) {
      if (!part.trim()) continue;

      const eventType = extractSSEField(part, "event");
      const data = extractSSEField(part, "data");
      if (!data) continue;

      try {
        const payload = JSON.parse(data);

        switch (eventType) {
          case "progress":
            handlers.onProgress?.(payload as SSEProgressEvent);
            break;
          case "content":
            handlers.onContent?.(payload as string);
            break;
          case "error":
            handlers.onError?.(payload.message || "未知错误");
            break;
          case "done":
            handlers.onDone?.(payload as SSEDoneEvent);
            break;
          default:
            // 兼容旧格式：无 event 类型的纯文本直接当 content
            if (typeof payload === "string") {
              handlers.onContent?.(payload);
            }
        }
      } catch {
        // 非 JSON 数据 → 当作纯文本内容处理
        handlers.onContent?.(data);
      }
    }
  }
}

/** 从 SSE 分块中提取字段值（event: xxx 或 data: xxx） */
function extractSSEField(chunk: string, field: string): string {
  const regex = new RegExp(`^${field}:\\s?(.*)$`, "m");
  const match = chunk.match(regex);
  return match ? match[1].trim() : "";
}

// Get chat history
export async function getMessages(
  threadId: string
): Promise<ChatMessage[]> {
  const response = await fetch(
    `/api/v1/chat/messages?thread_id=${encodeURIComponent(threadId)}`
  );
  const data = await response.json();
  return data.messages || [];
}

// Clear chat history
export async function clearMessages(threadId: string): Promise<boolean> {
  const response = await fetch(
    `/api/v1/chat/messages?thread_id=${encodeURIComponent(threadId)}`,
    { method: "DELETE" }
  );
  const data = await response.json();
  return data.success;
}

// Get OSS pre-signed upload URL
export async function getUploadUrl(
  filename: string
): Promise<{ uploadUrl: string; accessUrl: string }> {
  const response = await fetch(
    `/api/v1/oss/presign?filename=${encodeURIComponent(filename)}`
  );
  return response.json();
}

// 新增类型
export interface ThreadInfo {
  thread_id: string;
  title: string;
  preview: string;
}

// 新增：获取线程列表
export async function listThreads(): Promise<ThreadInfo[]> {
  const response = await fetch("/api/v1/chat/threads");
  const data = await response.json();
  return data.threads || [];
}