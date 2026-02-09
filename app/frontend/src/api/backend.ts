import { VITE_API_URL } from '@/utils/env'
import { getSessionToken } from './supabase'

const base = VITE_API_URL.replace(/\/$/, '')

/** Error with HTTP status for auth handling (401/403) */
export class ApiAuthError extends Error {
  constructor(
    message: string,
    public status: number
  ) {
    super(message)
    this.name = 'ApiAuthError'
  }
}

async function authFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const token = await getSessionToken()
  const headers = new Headers(init.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)
  headers.set('Content-Type', 'application/json')
  const r = await fetch(`${base}${path}`, { ...init, headers })
  if (r.status === 401 || r.status === 403) {
    throw new ApiAuthError(await r.text().catch(() => 'Unauthorized'), r.status)
  }
  return r
}

export async function listConversations() {
  const r = await authFetch('/chat/conversations')
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function createConversation() {
  const r = await authFetch('/chat/conversations', { method: 'POST' })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function getConversation(id: string) {
  const r = await authFetch(`/chat/conversations/${id}`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function updateConversation(id: string, title: string) {
  const r = await authFetch(`/chat/conversations/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ title }),
  })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function deleteConversation(id: string) {
  const r = await authFetch(`/chat/conversations/${id}`, { method: 'DELETE' })
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export async function listMessages(conversationId: string) {
  const r = await authFetch(`/chat/conversations/${conversationId}/messages`)
  if (!r.ok) throw new Error(await r.text())
  return r.json()
}

export type StreamEvent =
  | { type: 'conversation_created'; conversation_id: string }
  | { type: 'token'; content: string }
  | { type: 'status'; status: string }
  | { type: 'tool_start'; tool: string }
  | { type: 'tool_end'; tool: string }
  | { type: 'done'; content: string; conversation_id: string }
  | { type: 'error'; message: string }

export async function streamChat(
  message: string,
  conversationId: string | null,
  onEvent: (event: StreamEvent) => void,
  options?: { signal?: AbortSignal }
): Promise<string | null> {
  const token = await getSessionToken()
  if (!token) throw new ApiAuthError('Not authenticated', 401)
  const res = await fetch(`${base}/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ message, conversation_id: conversationId }),
    signal: options?.signal,
  })
  if (!res.ok) {
    const text = await res.text()
    if (res.status === 401 || res.status === 403) {
      throw new ApiAuthError(text || 'Unauthorized', res.status)
    }
    throw new Error(text)
  }
  if (!res.body) throw new Error('No response body')
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let newConversationId: string | null = null
  let currentEvent = ''
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i]
      if (line.startsWith('event: ')) currentEvent = line.slice(7).trim()
      else if (line.startsWith('data: ') && currentEvent) {
        try {
          const data = JSON.parse(line.slice(6))
          if (currentEvent === 'conversation_created') {
            newConversationId = data.conversation_id ?? null
            onEvent({ type: 'conversation_created', conversation_id: data.conversation_id ?? '' })
          } else if (currentEvent === 'token') onEvent({ type: 'token', content: data.content ?? '' })
          else if (currentEvent === 'status') onEvent({ type: 'status', status: data.status ?? '' })
          else if (currentEvent === 'tool_start') onEvent({ type: 'tool_start', tool: data.tool ?? '' })
          else if (currentEvent === 'tool_end') onEvent({ type: 'tool_end', tool: data.tool ?? '' })
          else if (currentEvent === 'done') {
            newConversationId = data.conversation_id ?? null
            onEvent({ type: 'done', content: data.content ?? '', conversation_id: data.conversation_id ?? '' })
          }
          else if (currentEvent === 'error') onEvent({ type: 'error', message: data.message ?? 'Error' })
        } catch (_) {}
        currentEvent = ''
      }
    }
  }
  return newConversationId
}
