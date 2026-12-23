import type { User } from '../types'
import { apiFetch } from './client'

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export function login(username: string, password: string): Promise<AuthResponse> {
  return apiFetch<AuthResponse>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
}

export function register(username: string, password: string): Promise<AuthResponse> {
  return apiFetch<AuthResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  })
}

export function fetchMe(): Promise<User> {
  return apiFetch<User>('/auth/me')
}
