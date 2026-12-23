import type { SearchPayload } from '../types'

export default function SearchResults({ data }: { data: SearchPayload }) {
  return (
    <div className="mb-3 rounded-xl border border-gray-200 bg-white p-3">
      <p className="mb-2 text-xs font-medium text-gray-500">
        联网搜索来源{data.source === 'mock' ? '（模拟）' : ''}
        {data.query ? ` · ${data.query}` : ''}
      </p>
      <div className="grid gap-2 sm:grid-cols-2">
        {data.results.map((r, i) => (
          <a
            key={i}
            href={r.url}
            target="_blank"
            rel="noopener noreferrer"
            className="block rounded-lg border border-gray-100 p-2 hover:border-blue-200 hover:bg-blue-50/40"
          >
            <p className="truncate text-sm font-medium text-gray-800">{r.title}</p>
            <p className="truncate text-xs text-blue-600">{r.url}</p>
            <p className="mt-1 line-clamp-2 text-xs text-gray-500">{r.snippet}</p>
          </a>
        ))}
      </div>
    </div>
  )
}
