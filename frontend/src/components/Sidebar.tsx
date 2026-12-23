import { Check, LogOut, Pencil, Plus, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { useChatStore } from '../store/chat'

export default function Sidebar() {
  const conversations = useChatStore((s) => s.conversations)
  const activeId = useChatStore((s) => s.activeId)
  const selectConversation = useChatStore((s) => s.selectConversation)
  const newConversation = useChatStore((s) => s.newConversation)
  const deleteConversation = useChatStore((s) => s.deleteConversation)
  const renameConversation = useChatStore((s) => s.renameConversation)
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)
  const navigate = useNavigate()

  const [editingId, setEditingId] = useState<number | null>(null)
  const [draft, setDraft] = useState('')

  function startRename(id: number, title: string) {
    setEditingId(id)
    setDraft(title)
  }

  async function commitRename(id: number) {
    const title = draft.trim()
    setEditingId(null)
    if (title) {
      try {
        await renameConversation(id, title)
      } catch {
        /* keep previous title on failure */
      }
    }
  }

  async function handleDelete(id: number) {
    if (!window.confirm('确定删除该会话吗？')) return
    try {
      await deleteConversation(id)
    } catch {
      /* ignore */
    }
  }

  return (
    <aside className="flex w-72 shrink-0 flex-col border-r border-gray-200 bg-gray-50">
      <div className="p-3">
        <button
          onClick={newConversation}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-gray-200 bg-white py-2 text-sm font-medium text-gray-700 shadow-sm hover:bg-gray-100"
        >
          <Plus size={16} /> 新建会话
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-2 pb-2">
        {conversations.length === 0 && (
          <p className="px-3 py-6 text-center text-xs text-gray-400">暂无会话</p>
        )}
        {conversations.map((c) => (
          <div
            key={c.id}
            className={`group flex items-center gap-1 rounded-lg px-2 py-2 text-sm ${
              c.id === activeId ? 'bg-blue-50 text-blue-700' : 'text-gray-700 hover:bg-gray-100'
            }`}
          >
            {editingId === c.id ? (
              <>
                <input
                  autoFocus
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') void commitRename(c.id)
                    if (e.key === 'Escape') setEditingId(null)
                  }}
                  onBlur={() => void commitRename(c.id)}
                  maxLength={100}
                  className="min-w-0 flex-1 rounded border border-blue-400 bg-white px-1.5 py-0.5 text-sm outline-none"
                />
                <button
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => void commitRename(c.id)}
                  className="p-1 text-blue-600"
                  title="保存"
                >
                  <Check size={14} />
                </button>
                <button
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => setEditingId(null)}
                  className="p-1 text-gray-500"
                  title="取消"
                >
                  <X size={14} />
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={() => void selectConversation(c.id)}
                  className="min-w-0 flex-1 truncate text-left"
                  title={c.title}
                >
                  {c.title}
                </button>
                <button
                  onClick={() => startRename(c.id, c.title)}
                  className="hidden p-1 text-gray-400 hover:text-gray-700 group-hover:block"
                  title="重命名"
                >
                  <Pencil size={14} />
                </button>
                <button
                  onClick={() => void handleDelete(c.id)}
                  className="hidden p-1 text-gray-400 hover:text-red-600 group-hover:block"
                  title="删除"
                >
                  <Trash2 size={14} />
                </button>
              </>
            )}
          </div>
        ))}
      </nav>

      <div className="flex items-center justify-between border-t border-gray-200 px-4 py-3">
        <span className="truncate text-sm text-gray-600">{user?.username ?? '…'}</span>
        <button
          onClick={() => {
            logout()
            navigate('/login')
          }}
          className="flex items-center gap-1 rounded-lg px-2 py-1 text-sm text-gray-500 hover:bg-gray-200 hover:text-gray-800"
          title="退出登录"
        >
          <LogOut size={14} /> 退出
        </button>
      </div>
    </aside>
  )
}
