import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage as ChatMsg } from "../api/chat";

export default function ChatMessage({ msg }: { msg: ChatMsg }) {
  const isUser = msg.role === "user";

  return (
    <div className={`flex gap-3 mb-5 ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`w-9 h-9 rounded-full flex items-center justify-center text-base shrink-0 ${
          isUser ? "bg-chef-500 text-white" : "bg-white shadow-sm border"
        }`}
      >
        {isUser ? "🙋" : "👨‍🍳"}
      </div>

      <div
        className={`max-w-[78%] rounded-2xl px-5 py-3.5 text-[0.9375rem] leading-relaxed ${
          isUser
            ? "bg-chef-500 text-white shadow-sm"
            : "bg-white shadow-sm border border-chef-100 prose"
        }`}
      >
        {msg.imageUrl && (
          <img
            src={msg.imageUrl}
            alt="上传的食材"
            className="max-w-[180px] rounded-lg mb-2"
          />
        )}
        {isUser ? (
          <p className="whitespace-pre-wrap">{msg.content}</p>
        ) : (
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {msg.content}
          </ReactMarkdown>
        )}
      </div>
    </div>
  );
}