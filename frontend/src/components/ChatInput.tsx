import { useState } from "react";
import ImageUpload from "./ImageUpload";

interface Props {
  onSend: (text: string, imageUrl: string) => void;
  disabled: boolean;
}

export default function ChatInput({ onSend, disabled }: Props) {
  const [text, setText] = useState("");
  const [imageUrl, setImageUrl] = useState("");

  const handleSend = () => {
    if ((!text.trim() && !imageUrl) || disabled) return;
    onSend(text.trim(), imageUrl);
    setText("");
    setImageUrl("");
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="bg-white/80 backdrop-blur border-t border-amber-200 p-4">
      {imageUrl && (
        <div className="mb-2 flex items-center gap-2">
          <img
            src={imageUrl}
            alt="预览"
            className="w-16 h-16 object-cover rounded-lg"
          />
          <button
            onClick={() => setImageUrl("")}
            className="text-red-500 text-sm"
          >
            移除
          </button>
        </div>
      )}
      <div className="flex items-end gap-2 max-w-3xl mx-auto">
        <ImageUpload onUploaded={setImageUrl} disabled={disabled} />
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="输入食材名称或清单，我会为您推荐菜谱..."
          rows={1}
          className="flex-1 resize-none rounded-xl border border-chef-200 px-4 py-3 text-[0.9375rem] focus:outline-none focus:ring-2 focus:ring-chef-400 focus:border-transparent leading-relaxed"
          disabled={disabled}
        />
        <button
          onClick={handleSend}
          disabled={disabled || (!text.trim() && !imageUrl)}
          className="bg-chef-500 hover:bg-chef-600 disabled:opacity-50 text-white rounded-xl px-5 py-3 font-medium transition-colors shrink-0"
        >
          发送
        </button>
      </div>
    </div>
  );
}