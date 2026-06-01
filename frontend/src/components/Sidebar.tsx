import type { ThreadInfo } from "../api/chat";

interface Props {
  threads: ThreadInfo[];
  activeThreadId: string;
  onSwitch: (threadId: string) => void;
  onDelete: (threadId: string) => void;
  onNew: () => void;
  isOpen: boolean;
  onToggle: () => void;
}

export default function Sidebar({
  threads,
  activeThreadId,
  onSwitch,
  onDelete,
  onNew,
  isOpen,
  onToggle,
}: Props) {
  return (
    <>
      {/* 暗色遮罩层 */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-40 transition-opacity duration-300"
          onClick={onToggle}
        />
      )}

      {/* 侧边栏面板 */}
      <aside
        className={`fixed top-0 left-0 h-full w-80 bg-white z-50 transform transition-transform duration-300 ease-out flex flex-col shadow-2xl ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* 顶部区域 */}
        <div className="px-4 pt-5 pb-3 border-b border-gray-100">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-gray-700">历史记录</h2>
            <button
              onClick={onToggle}
              className="text-gray-400 hover:text-gray-600 transition-colors p-1"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <button
            onClick={() => {
              onNew();
              onToggle();
            }}
            className="w-full bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white font-medium text-sm py-2.5 rounded-xl transition-all shadow-md hover:shadow-lg flex items-center justify-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            新对话
          </button>
        </div>

        {/* 对话列表 */}
        <div className="flex-1 overflow-y-auto px-3 py-2">
          {threads.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-gray-400">
              <span className="text-4xl mb-3">📭</span>
              <p className="text-sm">暂无历史记录</p>
              <p className="text-xs mt-1">开始一段新对话吧</p>
            </div>
          ) : (
            <div className="space-y-1">
              {threads.map((t) => (
                <div
                  key={t.thread_id}
                  className={`group flex items-center gap-3 px-3 py-2.5 rounded-xl cursor-pointer transition-all ${
                    t.thread_id === activeThreadId
                      ? "bg-orange-50 border border-orange-200"
                      : "hover:bg-gray-50 border border-transparent"
                  }`}
                  onClick={() => {
                    onSwitch(t.thread_id);
                    onToggle();
                  }}
                >
                  {/* 图标 */}
                  <div
                    className={`w-8 h-8 rounded-lg flex items-center justify-center text-sm shrink-0 ${
                      t.thread_id === activeThreadId
                        ? "bg-orange-500 text-white"
                        : "bg-gray-100 text-gray-500"
                    }`}
                  >
                    💬
                  </div>
                  {/* 内容 */}
                  <div className="min-w-0 flex-1">
                    <p
                      className={`text-sm font-medium truncate ${
                        t.thread_id === activeThreadId
                          ? "text-orange-700"
                          : "text-gray-700"
                      }`}
                    >
                      {t.title}
                    </p>
                    <p className="text-xs text-gray-400 truncate mt-0.5">
                      {t.preview}
                    </p>
                  </div>
                  {/* 删除按钮 */}
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onDelete(t.thread_id);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-gray-300 hover:text-red-500 transition-all shrink-0 p-1"
                    title="删除"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 底部 */}
        <div className="px-4 py-3 border-t border-gray-100">
          <p className="text-xs text-gray-400 text-center">
            👨‍🍳 私厨助手 v1.0
          </p>
        </div>
      </aside>
    </>
  );
}