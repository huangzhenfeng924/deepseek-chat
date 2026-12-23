export type ModelId = 'flash' | 'v4_pro'

export interface User {
  id: number
  username: string
}

export interface Conversation {
  id: number
  title: string
  created_at: string
  updated_at: string
}

export interface SearchResult {
  title: string
  url: string
  snippet: string
}

export interface SearchPayload {
  query: string
  results: SearchResult[]
  source: 'duckduckgo' | 'mock'
}

export interface Message {
  id: number | string
  role: 'user' | 'assistant'
  content: string
  reasoning_content?: string | null
  model?: string
  deep_think?: boolean
  web_search?: boolean
  search_results?: SearchPayload | null
  created_at?: string
  status?: 'streaming' | 'done' | 'error'
  error?: string
}

export interface AppConfig {
  provider: 'deepseek' | 'mock'
  models: { id: ModelId; label: string }[]
}
