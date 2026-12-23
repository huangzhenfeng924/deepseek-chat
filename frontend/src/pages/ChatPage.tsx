import { useEffect } from 'react'
import Composer from '../components/Composer'
import MessageList from '../components/MessageList'
import Sidebar from '../components/Sidebar'
import { useChatStore } from '../store/chat'

export default function ChatPage() {
  const init = useChatStore((s) => s.init)
  const config = useChatStore((s) => s.config)
  const model = useChatStore((s) => s.model)
  const messages = useChatStore((s) => s.messages)

  useEffect(() => {
    void init()
  }, [init])

  const modelLabel = config?.models.find((m) => m.id === model)?.label ?? model

  return (
    <div className="flex h-full">
      <Sidebar />

      <main className="flex min-w-0 flex-1 flex-col bg-white">
        <header className="flex items-center gap-3 border-b border-gray-100 px-6 py-3">
          <span className="text-sm font-medium text-gray-800">DeepSeek 聊天</span>
          <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">{modelLabel}</span>
          {config?.provider === 'mock' && (
            <span className="rounded-full bg-amber-50 px-2 py-0.5 text-xs text-amber-700">模拟模式</span>
          )}
        </header>

        {messages.length === 0 ? (
          <section className="flex flex-1 flex-col items-center justify-center text-gray-400">
            <p className="text-lg">开始新的对话</p>
            <p className="mt-1 text-sm">在下方输入你的问题</p>
          </section>
        ) : (
          <MessageList />
        )}

        <Composer />
      </main>
    </div>
  )
}
