import { ArrowUp, Brain, Globe, Square } from 'lucide-react'
import { useState } from 'react'
import { useChatStore } from '../store/chat'

export default function Composer() {
  const model = useChatStore((s) => s.model)
  const deepThink = useChatStore((s) => s.deepThink)
  const webSearch = useChatStore((s) => s.webSearch)
  const streaming = useChatStore((s) => s.streaming)
  const config = useChatStore((s) => s.config)
  const setModel = useChatStore((s) => s.setModel)
  const setDeepThink = useChatStore((s) => s.setDeepThink)
  const setWebSearch = useChatStore((s) => s.setWebSearch)
  const sendMessage = useChatStore((s) => s.sendMessage)
  const stopStreaming = useChatStore((s) => s.stopStreaming)
  const [text, setText] = useState('')

  const models = config?.models ?? [
    { id: 'flash' as const, label: 'flash' },
    { id: 'v4_pro' as const, label: 'v4 Pro' },
  ]

  function submit() {
    if (streaming || !text.trim()) return
    const content = text
    setText('')
    void sendMessage(content)
  }

  return (
    <div className="border-t border-gray-100 bg-white px-6 py-4">
      <div className="mx-auto max-w-3xl rounded-2xl border border-gray-200 bg-white p-2 shadow-sm">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
          rows={2}
          placeholder="给 DeepSeek 发送消息（Enter 发送，Shift+Enter 换行）"
          className="max-h-48 w-full resize-none bg-transparent px-2 py-1.5 outline-none"
        />
        <div className="mt-1 flex flex-wrap items-center gap-2 px-1">
          <div className="flex rounded-lg bg-gray-100 p-0.5">
            {models.map((m) => (
              <button
                key={m.id}
                disabled={streaming}
                onClick={() => setModel(m.id)}
                className={`rounded-md px-2.5 py-1 text-xs disabled:opacity-60 ${
                  model === m.id ? 'bg-white font-medium text-gray-900 shadow-sm' : 'text-gray-500'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
          <button
            disabled={streaming || model === 'v4_pro'}
            onClick={() => setDeepThink(!deepThink)}
            title={model === 'v4_pro' ? 'v4 Pro 始终深度思考' : '深度思考'}
            className={`flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs disabled:opacity-60 ${
              deepThink ? 'bg-blue-50 text-blue-700' : 'text-gray-500 hover:bg-gray-100'
            }`}
          >
            <Brain size={14} /> 深度思考
          </button>
          <button
            disabled={streaming}
            onClick={() => setWebSearch(!webSearch)}
            className={`flex items-center gap-1 rounded-lg px-2.5 py-1 text-xs disabled:opacity-60 ${
              webSearch ? 'bg-blue-50 text-blue-700' : 'text-gray-500 hover:bg-gray-100'
            }`}
          >
            <Globe size={14} /> 联网搜索
          </button>
          <div className="flex-1" />
          {streaming ? (
            <button
              onClick={stopStreaming}
              className="flex items-center gap-1 rounded-lg bg-gray-900 px-3 py-1.5 text-xs text-white hover:bg-gray-700"
            >
              <Square size={12} /> 停止
            </button>
          ) : (
            <button
              onClick={submit}
              disabled={!text.trim()}
              className="flex items-center gap-1 rounded-lg bg-blue-600 px-3 py-1.5 text-xs text-white hover:bg-blue-700 disabled:opacity-40"
            >
              <ArrowUp size={14} /> 发送
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
