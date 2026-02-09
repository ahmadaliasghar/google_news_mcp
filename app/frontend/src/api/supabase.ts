import { createClient } from '@supabase/supabase-js'
import { VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY } from '@/utils/env'

export const supabase = createClient(VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY)

export async function getSessionToken(): Promise<string | null> {
  const { data: { session } } = await supabase.auth.getSession()
  return session?.access_token ?? null
}
