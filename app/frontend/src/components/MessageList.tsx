import ReactMarkdown from 'react-markdown'
import { useChatStore } from '@/state/chat'
import type { Message } from '@/types'
import { useRef, useEffect } from 'react'

export default function MessageList() {
  const { messages, toolActivity } = useChatStore()
  const bottomRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div style={{ flex: 1, overflow: 'auto', padding: 24 }} role="log" aria-live="polite" aria-label="Chat messages">
      {messages.length === 0 && <p style={{ textAlign: 'center', color: '#737373', marginTop: 48 }}>Send a message to start.</p>}
      {messages.map((m) => (
        <MessageBubble key={m.id} message={m} />
      ))}
      {toolActivity && <div style={{ padding: '8px 16px', fontSize: 13, color: '#a3a3a3' }} aria-live="polite">{toolActivity}</div>}
      <div ref={bottomRef} />
    </div>
  )
}

function MessageBubble({ message }: { message: Message }) {
  const isUser = message.role === 'user'
  return (
    <div style={{ display: 'flex', justifyContent: isUser ? 'flex-end' : 'flex-start', marginBottom: 16 }}>
      <div style={{ maxWidth: '80%', padding: '12px 16px', borderRadius: 12, background: isUser ? '#3b82f6' : '#262626', color: isUser ? 'white' : '#e4e4e4' }}>
        {message.role === 'assistant' ? (
          <div style={{ fontSize: 15, lineHeight: 1.6 }}><ReactMarkdown>{message.content || ''}</ReactMarkdown></div>
        ) : (
          <p style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{message.content}</p>
        )}
      </div>
    </div>
  )
}
