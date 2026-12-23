import { create } from 'zustand'
import {
  deleteConversation as apiDeleteConversation,
  fetchConfig,
  listConversations,
  listMessages,
  renameConversation as apiRenameConversation,
} from '../api/conversations'
import type { AppConfig, Conversation, Message, ModelId } from '../types'

export interface ChatState {
  conversations: Conversation[]
  activeId: number | null
  messages: Message[]
  config: AppConfig | null
  model: ModelId
  deepThink: boolean
  webSearch: boolean
  streaming: boolean
  abortController: AbortController | null
  init: () => Promise<void>
  loadConversations: () => Promise<void>
  selectConversation: (id: number) => Promise<void>
  newConversation: () => void
  deleteConversation: (id: number) => Promise<void>
  renameConversation: (id: number, title: string) => Promise<void>
  setModel: (m: ModelId) => void
  setDeepThink: (v: boolean) => void
  setWebSearch: (v: boolean) => void
}

function abortCurrent(get: () => ChatState) {
  get().abortController?.abort()
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  activeId: null,
  messages: [],
  config: null,
  model: 'flash',
  deepThink: false,
  webSearch: false,
  streaming: false,
  abortController: null,

  async init() {
    const [config, conversations] = await Promise.all([fetchConfig(), listConversations()])
    set({ config, conversations })
  },

  async loadConversations() {
    const conversations = await listConversations()
    set({ conversations })
  },

  async selectConversation(id) {
    abortCurrent(get)
    set({ activeId: id, messages: [] })
    const messages = await listMessages(id)
    if (get().activeId !== id) return
    set({ messages: messages.map((m) => ({ ...m, status: 'done' as const })) })
  },

  newConversation() {
    abortCurrent(get)
    set({ activeId: null, messages: [], streaming: false, abortController: null })
  },

  async deleteConversation(id) {
    if (get().activeId === id) abortCurrent(get)
    await apiDeleteConversation(id)
    set((state) => ({
      conversations: state.conversations.filter((c) => c.id !== id),
      ...(state.activeId === id ? { activeId: null, messages: [], streaming: false, abortController: null } : {}),
    }))
  },

  async renameConversation(id, title) {
    const updated = await apiRenameConversation(id, title)
    set((state) => ({
      conversations: state.conversations.map((c) => (c.id === id ? updated : c)),
    }))
  },

  setModel(m) {
    set((state) => ({ model: m, deepThink: m === 'v4_pro' ? true : state.deepThink }))
  },

  setDeepThink(v) {
    if (get().model === 'v4_pro' && !v) return
    set({ deepThink: v })
  },

  setWebSearch(v) {
    set({ webSearch: v })
  },
}))
