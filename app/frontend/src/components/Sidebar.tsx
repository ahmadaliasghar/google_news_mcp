import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '@/state/auth'
import { useChatStore } from '@/state/chat'
import type { Conversation } from '@/types'
import { listConversations, createConversation, deleteConversation, listMessages, ApiAuthError } from '@/api/backend'

function redirectIfUnauthorized(
  err: unknown,
  signOut: () => Promise<void>,
  navigate: (to: string, options?: { replace?: boolean }) => void
) {
  if (err instanceof ApiAuthError && (err.status === 401 || err.status === 403)) {
    signOut().then(() => navigate('/login', { replace: true }))
  }
}

export default function Sidebar() {
  const { user, signOut } = useAuthStore()
  const store = useChatStore()
  const navigate = useNavigate()

  useEffect(() => {
    listConversations()
      .then((r) => store.setConversations(r.conversations ?? []))
      .catch((err) => {
        redirectIfUnauthorized(err, signOut, (to) => navigate(to, { replace: true }))
        if (!(err instanceof ApiAuthError)) store.setConversations([])
      })
  }, [store.setConversations, signOut, navigate])

  async function handleNewChat() {
    navigate('/chat', { replace: true })
    store.setCurrentConversationId(null)
    store.setMessages([])
    try {
      const c = await createConversation()
      store.addConversation(c)
      store.setCurrentConversationId(c.id)
    } catch (err) {
      redirectIfUnauthorized(err, signOut, navigate)
    }
  }

  function handleSelect(c: Conversation) {
    navigate(`/chat?c=${encodeURIComponent(c.id)}`, { replace: true })
    store.setCurrentConversationId(c.id)
    store.setMessages([])
    listMessages(c.id)
      .then((r) => store.setMessages(r.messages ?? []))
      .catch((err) => {
        redirectIfUnauthorized(err, signOut, navigate)
        if (!(err instanceof ApiAuthError)) store.setMessages([])
      })
  }

  async function handleDelete(e: React.MouseEvent, id: string) {
    e.stopPropagation()
    try {
      await deleteConversation(id)
      store.removeConversation(id)
    } catch (err) {
      redirectIfUnauthorized(err, signOut, navigate)
    }
  }

  return (
    <aside style={{ width: 260, minWidth: 260, borderRight: '1px solid #262626', display: 'flex', flexDirection: 'column', background: '#171717' }} aria-label="Conversations">
      <div style={{ padding: 12, borderBottom: '1px solid #262626' }}>
        <button type="button" onClick={handleNewChat} style={{ width: '100%', padding: 10, borderRadius: 8, border: '1px solid #333', background: 'transparent', color: '#e4e4e4', cursor: 'pointer', textAlign: 'left' }}>+ New chat</button>
      </div>
      <nav style={{ flex: 1, overflow: 'auto', padding: 8 }} aria-label="Conversation list">
        {store.conversations.map((c) => (
          <div
            key={c.id}
            role="button"
            tabIndex={0}
            onClick={() => handleSelect(c)}
            onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && handleSelect(c)}
            style={{ padding: '10px 12px', borderRadius: 8, marginBottom: 4, background: store.currentConversationId === c.id ? '#262626' : 'transparent', cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
            aria-label={`Conversation: ${c.title}`}
          >
            <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', fontSize: 14 }}>{c.title || 'New chat'}</span>
            <button type="button" onClick={(e) => handleDelete(e, c.id)} aria-label={`Delete ${c.title}`} style={{ padding: 4, background: 'none', border: 'none', color: '#737373', cursor: 'pointer' }}>×</button>
          </div>
        ))}
      </nav>
      <div style={{ padding: 12, borderTop: '1px solid #262626' }}>
        <span style={{ fontSize: 12, color: '#737373' }}>{user?.email}</span>
        <button type="button" onClick={() => signOut().then(() => navigate('/login'))} style={{ display: 'block', marginTop: 8, padding: 6, fontSize: 12, background: 'none', border: 'none', color: '#3b82f6', cursor: 'pointer' }}>Sign out</button>
      </div>
    </aside>
  )
}
