import { useState } from "react";
import { getUploadUrl } from "../api/chat";

interface Props {
  onUploaded: (accessUrl: string) => void;
  disabled: boolean;
}

export default function ImageUpload({ onUploaded, disabled }: Props) {
  const [uploading, setUploading] = useState(false);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      const ext = file.name.split(".").pop() || "jpg";
      const filename = `chef/${Date.now()}-${Math.random().toString(36).slice(2)}.${ext}`;
      const { uploadUrl, accessUrl } = await getUploadUrl(filename);

      await fetch(uploadUrl, {
        method: "PUT",
        body: file,
        headers: { "Content-Type": file.type },
      });

      onUploaded(accessUrl);
    } catch {
      alert("图片上传失败，请重试");
    } finally {
      setUploading(false);
    }
  };

  return (
    <label
      className={`cursor-pointer p-2 rounded-full transition-colors ${
        disabled ? "opacity-50 cursor-not-allowed" : "hover:bg-amber-100"
      }`}
    >
      {uploading ? (
        <span className="animate-spin inline-block">⏳</span>
      ) : (
        <span className="text-xl">📷</span>
      )}
      <input
        type="file"
        accept="image/*"
        onChange={handleUpload}
        disabled={disabled || uploading}
        className="hidden"
      />
    </label>
  );
}