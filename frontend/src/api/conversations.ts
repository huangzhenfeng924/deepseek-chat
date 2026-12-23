import type { AppConfig, Conversation, Message } from '../types'
import { apiFetch } from './client'

export function fetchConfig(): Promise<AppConfig> {
  return apiFetch<AppConfig>('/config')
}

export function listConversations(): Promise<Conversation[]> {
  return apiFetch<Conversation[]>('/conversations')
}

export function createConversation(title?: string): Promise<Conversation> {
  return apiFetch<Conversation>('/conversations', {
    method: 'POST',
    body: JSON.stringify(title ? { title } : {}),
  })
}

export function renameConversation(id: number, title: string): Promise<Conversation> {
  return apiFetch<Conversation>(`/conversations/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  })
}

export function deleteConversation(id: number): Promise<void> {
  return apiFetch<void>(`/conversations/${id}`, { method: 'DELETE' })
}

export function listMessages(id: number): Promise<Message[]> {
  return apiFetch<Message[]>(`/conversations/${id}/messages`)
}
