import { useEffect } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import Sidebar from '@/components/Sidebar'
import MessageList from '@/components/MessageList'
import ChatInput from '@/components/ChatInput'
import { useChatStore } from '@/state/chat'
import { listMessages, ApiAuthError } from '@/api/backend'
import { useAuthStore } from '@/state/auth'
import { useNavigate } from 'react-router-dom'

export default function Chat() {
  const [searchParams, setSearchParams] = useSearchParams()
  const navigate = useNavigate()
  const signOut = useAuthStore((s) => s.signOut)
  const {
    currentConversationId,
    setCurrentConversationId,
    setMessages,
    setLoading,
  } = useChatStore()

  // Restore conversation from URL on load (reconnect safety: refresh during streaming)
  useEffect(() => {
    const c = searchParams.get('c')
    if (!c) {
      if (currentConversationId) setCurrentConversationId(null)
      setMessages([])
      return
    }
    if (c === currentConversationId) return
    setCurrentConversationId(c)
    setMessages([])
    setLoading(true)
    listMessages(c)
      .then((r) => setMessages(r.messages ?? []))
      .catch((err) => {
        if (err instanceof ApiAuthError && (err.status === 401 || err.status === 403)) {
          signOut().then(() => navigate('/login', { replace: true }))
          return
        }
        setMessages([])
      })
      .finally(() => setLoading(false))
  }, []) // eslint-disable-line react-hooks/exhaustive-deps -- run once on mount to restore from URL

  // Sync current conversation to URL so refresh keeps conversation intact
  useEffect(() => {
    const c = searchParams.get('c')
    if (currentConversationId === c) return
    if (currentConversationId) {
      setSearchParams({ c: currentConversationId }, { replace: true })
    } else {
      setSearchParams({}, { replace: true })
    }
  }, [currentConversationId, searchParams, setSearchParams])

  return (
    <ErrorBoundary>
      <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
        <Sidebar />
        <main style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }} aria-label="Chat">
          <MessageList />
          <ChatInput />
        </main>
      </div>
    </ErrorBoundary>
  )
}
