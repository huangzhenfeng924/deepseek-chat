import { create } from 'zustand'
import {
  deleteConversation as apiDeleteConversation,
  fetchConfig,
  listConversations,
  listMessages,
  renameConversation as apiRenameConversation,
} from '../api/conversations'
import { postSSE } from '../api/sse'
import type { AppConfig, Conversation, Message, ModelId, SearchPayload } from '../types'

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
  sendMessage: (content: string) => Promise<void>
  stopStreaming: () => void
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
      ...(state.activeId === id
        ? { activeId: null, messages: [], streaming: false, abortController: null }
        : {}),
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

  async sendMessage(content) {
    const trimmed = content.trim()
    if (!trimmed || get().streaming) return

    const { activeId, model, deepThink, webSearch } = get()
    const effectiveDeepThink = deepThink || model === 'v4_pro'
    const stamp = Date.now()
    const assistantId = `local-a-${stamp}`
    const userMsg: Message = {
      id: `local-u-${stamp}`,
      role: 'user',
      content: trimmed,
      status: 'done',
    }
    const assistantMsg: Message = {
      id: assistantId,
      role: 'assistant',
      content: '',
      reasoning_content: '',
      model,
      deep_think: effectiveDeepThink,
      web_search: webSearch,
      status: 'streaming',
    }
    const controller = new AbortController()

    set((state) => ({
      messages: [...state.messages, userMsg, assistantMsg],
      streaming: true,
      abortController: controller,
    }))

    const updateAssistant = (fn: (m: Message) => Message) => {
      set((state) => ({
        messages: state.messages.map((m) => (m.id === assistantId ? fn(m) : m)),
      }))
    }

    try {
      const body = {
        conversation_id: activeId,
        content: trimmed,
        model,
        deep_think: effectiveDeepThink,
        web_search: webSearch,
      }
      await postSSE('/chat/stream', body, controller.signal, (event, data) => {
        if (event === 'meta') {
          const cid = data.conversation_id as number
          const title = (data.title as string) ?? '新对话'
          if (get().activeId === null) {
            const now = new Date().toISOString()
            set((state) => ({
              activeId: cid,
              conversations: [
                { id: cid, title, created_at: now, updated_at: now },
                ...state.conversations.filter((c) => c.id !== cid),
              ],
            }))
          }
          const provider = data.provider as AppConfig['provider'] | undefined
          if (provider) {
            set((state) => (state.config ? { config: { ...state.config, provider } } : {}))
          }
        } else if (event === 'search') {
          const payload: SearchPayload = {
            query: (data.query as string) ?? '',
            results: (data.results as SearchPayload['results']) ?? [],
            source: (data.source as SearchPayload['source']) ?? 'mock',
          }
          updateAssistant((m) => ({ ...m, search_results: payload }))
        } else if (event === 'reasoning') {
          updateAssistant((m) => ({
            ...m,
            reasoning_content: (m.reasoning_content ?? '') + ((data.delta as string) ?? ''),
          }))
        } else if (event === 'content') {
          updateAssistant((m) => ({ ...m, content: m.content + ((data.delta as string) ?? '') }))
        } else if (event === 'done') {
          updateAssistant((m) => ({ ...m, status: 'done' }))
        } else if (event === 'error') {
          updateAssistant((m) => ({
            ...m,
            status: 'error',
            error: (data.message as string) ?? '生成失败',
          }))
        }
      })
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        updateAssistant((m) => ({ ...m, status: 'done' }))
      } else {
        updateAssistant((m) => ({
          ...m,
          status: 'error',
          error: err instanceof Error ? err.message : '网络错误',
        }))
      }
    } finally {
      if (get().abortController === controller) {
        set({ streaming: false, abortController: null })
      }
      set((state) => ({
        messages: state.messages.filter(
          (m) =>
            !(
              m.id === assistantId &&
              m.status === 'done' &&
              !m.content &&
              !m.reasoning_content
            ),
        ),
      }))
      void get()
        .loadConversations()
        .catch(() => {})
    }
  },

  stopStreaming() {
    get().abortController?.abort()
  },
}))
