import { create } from 'zustand'
import type { Conversation, Message } from '@/types'

interface ChatState {
  conversations: Conversation[]
  currentConversationId: string | null
  messages: Message[]
  loading: boolean
  streaming: boolean
  toolActivity: string | null
  setConversations: (c: Conversation[]) => void
  setCurrentConversationId: (id: string | null) => void
  setMessages: (m: Message[]) => void
  setLoading: (b: boolean) => void
  setStreaming: (b: boolean) => void
  setToolActivity: (s: string | null) => void
  appendMessage: (m: Message) => void
  appendStreamingContent: (content: string) => void
  finishStreamingMessage: () => void
  addConversation: (c: Conversation) => void
  updateConversationTitle: (id: string, title: string) => void
  removeConversation: (id: string) => void
}

export const useChatStore = create<ChatState>((set) => ({
  conversations: [],
  currentConversationId: null,
  messages: [],
  loading: false,
  streaming: false,
  toolActivity: null,
  setConversations: (conversations) => set({ conversations }),
  setCurrentConversationId: (currentConversationId) => set({ currentConversationId }),
  setMessages: (messages) => set({ messages }),
  setLoading: (loading) => set({ loading }),
  setStreaming: (streaming) => set({ streaming }),
  setToolActivity: (toolActivity) => set({ toolActivity }),
  appendMessage: (m) => set((s) => ({ messages: [...s.messages, m] })),
  appendStreamingContent: (content) => set((s) => {
    const ms = [...s.messages]
    const last = ms[ms.length - 1]
    if (last?.role === 'assistant') {
      ms[ms.length - 1] = { ...last, content: last.content + content }
      return { messages: ms }
    }
    ms.push({
      id: `stream-${Date.now()}`,
      conversation_id: s.currentConversationId ?? '',
      user_id: '',
      role: 'assistant',
      content,
      created_at: new Date().toISOString(),
    })
    return { messages: ms }
  }),
  finishStreamingMessage: () => set({ streaming: false, toolActivity: null }),
  addConversation: (c) => set((s) => ({ conversations: [c, ...s.conversations] })),
  updateConversationTitle: (id, title) => set((s) => ({
    conversations: s.conversations.map((c) => (c.id === id ? { ...c, title } : c)),
  })),
  removeConversation: (id) => set((s) => ({
    conversations: s.conversations.filter((c) => c.id !== id),
    currentConversationId: s.currentConversationId === id ? null : s.currentConversationId,
  })),
}))
