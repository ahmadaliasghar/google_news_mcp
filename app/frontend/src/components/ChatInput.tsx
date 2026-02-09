import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useChatStore } from '@/state/chat'
import { useAuthStore } from '@/state/auth'
import { streamChat, ApiAuthError } from '@/api/backend'
import type { Message } from '@/types'

const TOOL_LABELS: Record<string, string> = {
  tavily_search: 'Searching web…',
  tavily_search_results: 'Searching web…',
  get_news_by_keyword: 'Fetching news…',
  get_news_by_location: 'Fetching news…',
  get_news_by_topic: 'Fetching news…',
  get_top_news: 'Fetching top news…',
  get_trending_terms: 'Fetching trends…',
}

const STATUS_LABELS: Record<string, string> = {
  thinking: 'Thinking…',
  summarizing: 'Summarizing…',
  responding: 'Responding…',
}

export default function ChatInput() {
  const [input, setInput] = useState('')
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const navigate = useNavigate()
  const signOut = useAuthStore((s) => s.signOut)
  const {
    currentConversationId,
    setCurrentConversationId,
    appendMessage,
    appendStreamingContent,
    finishStreamingMessage,
    setToolActivity,
    setStreaming,
    streaming,
    setConversations,
  } = useChatStore()

  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!streaming) inputRef.current?.focus()
  }, [streaming])

  // Abort in-flight stream on unmount (e.g. refresh during streaming) so no state updates after unmount
  useEffect(() => {
    return () => {
      if (abortRef.current) abortRef.current.abort()
    }
  }, [])

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const text = input.trim()
    if (!text || streaming) return
    setInput('')
    const userMsg: Message = {
      id: `user-${Date.now()}`,
      conversation_id: currentConversationId ?? '',
      user_id: '',
      role: 'user',
      content: text,
      created_at: new Date().toISOString(),
    }
    appendMessage(userMsg)
    setStreaming(true)
    setToolActivity('Thinking…')
    abortRef.current = new AbortController()
    try {
      const newId = await streamChat(text, currentConversationId, (event) => {
        if (event.type === 'conversation_created') {
          if (event.conversation_id && !currentConversationId) {
            setCurrentConversationId(event.conversation_id)
            import('@/api/backend').then((api) => api.listConversations().then((r) => setConversations(r.conversations ?? [])))
          }
        } else if (event.type === 'token') {
          appendStreamingContent(event.content)
        } else if (event.type === 'status') {
          setToolActivity(event.status ? (STATUS_LABELS[event.status] ?? event.status) : null)
        } else if (event.type === 'tool_start') {
          const toolKey = event.tool?.replace(/^google-trends_/, '') || ''
          const label = event.tool
            ? (TOOL_LABELS[event.tool] ?? TOOL_LABELS[toolKey] ?? (event.tool === 'tool' || !event.tool ? 'Searching web…' : `Running ${event.tool}…`))
            : 'Searching web…'
          setToolActivity(label)
        } else if (event.type === 'tool_end') {
          setToolActivity(null)
        } else if (event.type === 'done') {
          if (event.conversation_id && !currentConversationId) {
            setCurrentConversationId(event.conversation_id)
            import('@/api/backend').then((api) => api.listConversations().then((r) => setConversations(r.conversations ?? [])))
          }
          finishStreamingMessage()
        } else if (event.type === 'error') {
          appendStreamingContent(`\n\n${event.message}`)
          finishStreamingMessage()
        }
      }, { signal: abortRef.current.signal })
      if (newId && !currentConversationId) {
        setCurrentConversationId(newId)
      }
    } catch (err) {
      if (err instanceof Error && err.name === 'AbortError') {
        finishStreamingMessage()
        return
      }
      if (err instanceof ApiAuthError && (err.status === 401 || err.status === 403)) {
        await signOut()
        navigate('/login', { replace: true })
        return
      }
      appendStreamingContent('\n\nSorry, the request failed. Please try again.')
      finishStreamingMessage()
    } finally {
      abortRef.current = null
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ padding: 16, borderTop: '1px solid #262626' }}>
      <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', maxWidth: 800, margin: '0 auto' }}>
        <textarea
          ref={inputRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              handleSubmit(e)
            }
          }}
          placeholder="Message…"
          disabled={streaming}
          rows={1}
          style={{
            flex: 1,
            padding: 12,
            borderRadius: 12,
            border: '1px solid #333',
            background: '#262626',
            color: '#e4e4e4',
            resize: 'none',
            fontSize: 15,
          }}
          aria-label="Message input"
        />
        <button
          type="submit"
          disabled={streaming || !input.trim()}
          style={{
            padding: '12px 20px',
            borderRadius: 12,
            border: 'none',
            background: '#3b82f6',
            color: 'white',
            cursor: streaming ? 'not-allowed' : 'pointer',
          }}
        >
          Send
        </button>
      </div>
    </form>
  )
}
