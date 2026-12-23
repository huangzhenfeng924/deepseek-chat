import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'

export default function ChatPage() {
  const user = useAuthStore((s) => s.user)
  const logout = useAuthStore((s) => s.logout)
  const navigate = useNavigate()

  return (
    <div className="flex h-full flex-col items-center justify-center gap-4">
      <p className="text-gray-700">已登录：{user?.username ?? '…'}</p>
      <button
        className="rounded-lg border border-gray-300 px-4 py-2 text-sm hover:bg-gray-50"
        onClick={() => {
          logout()
          navigate('/login')
        }}
      >
        退出登录
      </button>
    </div>
  )
}
