import { ChevronDown, ChevronRight } from 'lucide-react'
import { useState } from 'react'

export default function ReasoningBlock({ content, hasContent }: { content: string; hasContent: boolean }) {
  const [manual, setManual] = useState<boolean | null>(null)
  const open = manual ?? !hasContent

  return (
    <div className="mb-2 rounded-xl border border-gray-200 bg-gray-50">
      <button
        onClick={() => setManual(!open)}
        className="flex w-full items-center gap-1.5 px-3 py-2 text-sm text-gray-600 hover:text-gray-800"
      >
        {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        深度思考{hasContent ? '' : '中…'}
      </button>
      {open && (
        <div className="max-h-64 overflow-y-auto whitespace-pre-wrap px-3 pb-3 text-xs leading-6 text-gray-500">
          {content}
        </div>
      )}
    </div>
  )
}
