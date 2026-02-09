import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { supabase } from '@/api/supabase'

export default function Signup() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { error: err } = await supabase.auth.signUp({ email, password })
      if (err) {
        setError(err.message)
        return
      }
      navigate('/chat', { replace: true })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 16 }}>
      <form
        onSubmit={handleSubmit}
        style={{
          width: '100%',
          maxWidth: 360,
          display: 'flex',
          flexDirection: 'column',
          gap: 16,
        }}
        aria-label="Sign up form"
      >
        <h1 style={{ margin: 0, fontSize: 24 }}>Create account</h1>
        {error && (
          <div style={{ color: '#f87171', fontSize: 14 }} role="alert">
            {error}
          </div>
        )}
        <label style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <span style={{ fontSize: 14 }}>Email</span>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            autoComplete="email"
            style={{
              padding: 10,
              borderRadius: 8,
              border: '1px solid #333',
              background: '#1a1a1a',
              color: '#e4e4e4',
            }}
            aria-label="Email"
          />
        </label>
        <label style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <span style={{ fontSize: 14 }}>Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            autoComplete="new-password"
            minLength={6}
            style={{
              padding: 10,
              borderRadius: 8,
              border: '1px solid #333',
              background: '#1a1a1a',
              color: '#e4e4e4',
            }}
            aria-label="Password"
          />
        </label>
        <button
          type="submit"
          disabled={loading}
          style={{
            padding: 12,
            borderRadius: 8,
            border: 'none',
            background: '#3b82f6',
            color: 'white',
            fontWeight: 600,
            cursor: loading ? 'not-allowed' : 'pointer',
          }}
        >
          {loading ? 'Creating account…' : 'Sign up'}
        </button>
        <p style={{ fontSize: 14, margin: 0 }}>
          Already have an account? <Link to="/login" style={{ color: '#3b82f6' }}>Sign in</Link>
        </p>
      </form>
    </div>
  )
}
