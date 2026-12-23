import { create } from 'zustand'
import { fetchMe, login as apiLogin, register as apiRegister } from '../api/auth'
import { TOKEN_KEY } from '../api/client'
import type { User } from '../types'

interface AuthState {
  token: string | null
  user: User | null
  login: (username: string, password: string) => Promise<void>
  register: (username: string, password: string) => Promise<void>
  logout: () => void
  hydrate: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set, get) => ({
  token: localStorage.getItem(TOKEN_KEY),
  user: null,
  async login(username, password) {
    const res = await apiLogin(username, password)
    localStorage.setItem(TOKEN_KEY, res.access_token)
    set({ token: res.access_token, user: res.user })
  },
  async register(username, password) {
    const res = await apiRegister(username, password)
    localStorage.setItem(TOKEN_KEY, res.access_token)
    set({ token: res.access_token, user: res.user })
  },
  logout() {
    localStorage.removeItem(TOKEN_KEY)
    set({ token: null, user: null })
  },
  async hydrate() {
    const { token, user } = get()
    if (!token || user) return
    try {
      const me = await fetchMe()
      set({ user: me })
    } catch {
      get().logout()
    }
  },
}))
