import type { Message } from '../types'
import MarkdownContent from './MarkdownContent'
import ReasoningBlock from './ReasoningBlock'
import SearchResults from './SearchResults'

export default function MessageItem({ message }: { message: Message }) {
  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="max-w-[80%] rounded-2xl bg-blue-600 px-4 py-2.5 whitespace-pre-wrap text-white">
          {message.content}
        </div>
      </div>
    )
  }

  const streaming = message.status === 'streaming'

  return (
    <div className="flex flex-col">
      {message.reasoning_content ? (
        <ReasoningBlock content={message.reasoning_content} hasContent={!!message.content} />
      ) : null}
      {message.search_results ? <SearchResults data={message.search_results} /> : null}
      {streaming && !message.content && !message.reasoning_content && (
        <p className="text-sm text-gray-400">正在思考…</p>
      )}
      {message.content && <MarkdownContent content={message.content} streaming={streaming} />}
      {message.status === 'error' && (
        <p className="mt-2 text-sm text-red-600">生成失败：{message.error}</p>
      )}
    </div>
  )
}
