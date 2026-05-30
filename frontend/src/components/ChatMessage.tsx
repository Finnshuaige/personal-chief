import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage as ChatMsg } from "../api/chat";

export default function ChatMessage({ msg }: { msg: ChatMsg }) {
  const isUser = msg.role === "user";

  return (
    <div className={`flex gap-3 mb-4 ${isUser ? "flex-row-reverse" : ""}`}>
      {/* Avatar */}
      <div
        className={`w-10 h-10 rounded-full flex items-center justify-center text-lg shrink-0 ${
          isUser ? "bg-chef-500" : "bg-white shadow"
        }`}
      >
        {isUser ? "🙋" : "👨‍🍳"}
      </div>

      {/* Content */}
      <div
        className={`max-w-[80%] rounded-2xl px-4 py-3 ${
          isUser
            ? "bg-chef-500 text-white"
            : "bg-white shadow border border-orange-100 prose"
        }`}
      >
        {msg.imageUrl && (
          <img
            src={msg.imageUrl}
            alt="上传的食材"
            className="max-w-[200px] rounded-lg mb-2"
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