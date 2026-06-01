import { useEffect, useRef, useState } from "react";
import Background from "./components/Background";
import ChatMessage from "./components/ChatMessage";
import ChatInput from "./components/ChatInput";
import Sidebar from "./components/Sidebar";
import { useChat } from "./hooks/useChat";

export default function App() {
  const {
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
  } = useChat();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="min-h-screen relative flex">
      <Background />

      {/* Sidebar - overlay style */}
      <Sidebar
        threads={threads}
        activeThreadId={activeThreadId}
        onSwitch={switchThread}
        onDelete={deleteThread}
        onNew={newChat}
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen(!sidebarOpen)}
      />

      {/* Main chat area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="bg-white/60 backdrop-blur border-b border-amber-200 px-4 py-3 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-3">
            {/* Hamburger - always visible */}
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="text-gray-500 hover:text-gray-700 transition-colors p-1.5 rounded-lg hover:bg-gray-100"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <span className="text-2xl">👨‍🍳</span>
            <div>
              <h1 className="text-base font-semibold text-gray-700">私厨助手</h1>
              <p className="text-[0.6875rem] text-gray-400 tracking-wide">
                上传食材图片或输入清单，智能推荐菜谱
              </p>
            </div>
          </div>
          <button
            onClick={clearChat}
            className="text-sm text-gray-500 hover:text-red-500 transition-colors"
          >
            清空对话
          </button>
        </header>

        {/* Messages */}
        <main className="flex-1 overflow-y-auto px-4 py-6">
          <div className="max-w-3xl mx-auto">
            {messages.length === 0 && (
              <div className="text-center py-20">
                <span className="text-6xl block mb-4">🍳</span>
                <h2 className="text-2xl font-bold text-gray-600 mb-2">
                  今天想吃什么？
                </h2>
                <p className="text-gray-400">
                  上传食材照片，或输入你有的食材，我来帮你安排！
                </p>
              </div>
            )}

            {messages.map((msg, i) => (
              <ChatMessage key={i} msg={msg} />
            ))}

            {isStreaming &&
              messages[messages.length - 1]?.content === "" && (
                <div className="flex gap-3 mb-4">
                  <div className="w-10 h-10 rounded-full bg-white shadow flex items-center justify-center text-lg shrink-0">
                    👨‍🍳
                  </div>
                  <div className="bg-white shadow border border-orange-100 rounded-2xl px-4 py-3">
                    <span className="inline-flex gap-1">
                      <span className="w-2 h-2 bg-amber-400 rounded-full animate-bounce" />
                      <span className="w-2 h-2 bg-amber-400 rounded-full animate-bounce [animation-delay:0.1s]" />
                      <span className="w-2 h-2 bg-amber-400 rounded-full animate-bounce [animation-delay:0.2s]" />
                    </span>
                  </div>
                </div>
              )}

            {error && (
              <div className="text-center text-red-500 text-sm py-2">{error}</div>
            )}

            <div ref={bottomRef} />
          </div>
        </main>

        {/* Input */}
        <div className="lg:pl-0">
          <ChatInput onSend={sendMessage} disabled={isStreaming} />
        </div>
      </div>
    </div>
  );
}