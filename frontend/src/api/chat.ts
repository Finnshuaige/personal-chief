export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  imageUrl?: string;
}

// SSE streaming chat
export async function* streamChat(
  message: string,
  imageUrl: string,
  threadId: string
): AsyncGenerator<string> {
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
    // Yield accumulated text in chunks
    while (buffer.length > 100) {
      yield buffer.slice(0, 100);
      buffer = buffer.slice(100);
    }
  }
  if (buffer) yield buffer;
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