import { create } from 'zustand'
import { supabase } from '@/api/supabase'
import type { User } from '@supabase/supabase-js'

interface AuthState {
  user: User | null
  loading: boolean
  setUser: (u: User | null) => void
  setLoading: (b: boolean) => void
  init: () => Promise<void>
  signOut: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  loading: true,
  setUser: (user) => set({ user }),
  setLoading: (loading) => set({ loading }),
  init: async () => {
    const { data: { session } } = await supabase.auth.getSession()
    set({ user: session?.user ?? null, loading: false })
    supabase.auth.onAuthStateChange((_e, session) => {
      set({ user: session?.user ?? null })
    })
  },
  signOut: async () => {
    await supabase.auth.signOut()
    set({ user: null })
  },
}))
