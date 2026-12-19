
import {
  useEffect,
  useState,
  type FormEvent,
  type ReactNode,
  type CSSProperties,
} from 'react'

type Mode = 'login' | 'register' | 'forgot' | 'reset'

const API_BASE = (
  import.meta.env.VITE_API_URL || '/api'
).replace(/\/+$/, '')

const API = `${API_BASE}/auth`

const field: CSSProperties = {
  width: '100%',
  boxSizing: 'border-box',
  border: '1px solid #cbd5e1',
  borderRadius: 9,
  padding: 12,
  fontSize: 15,
}

async function readResponse(response: Response) {
  const text = await response.text()

  let data: any = {}

  if (text.trim()) {
    try {
      data = JSON.parse(text)
    } catch {
      throw new Error(
        `Invalid server response (HTTP ${response.status}).`
      )
    }
  }

  if (!response.ok) {
    throw new Error(
      data.detail ||
      data.message ||
      data.error ||
      `Request failed (HTTP ${response.status}).`
    )
  }

  return data
}

export default function AuthGate({
  children,
}: {
  children: ReactNode
}) {
  const [token, setToken] = useState('')
  const [checking, setChecking] = useState(true)
  const [mustChangePassword, setMustChangePassword] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')

  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [uid, setUid] = useState('')
  const [actionToken, setActionToken] = useState('')

  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showResendVerification, setShowResendVerification] = useState(false)

  // Check whether a previously saved login token is still valid.
  useEffect(() => {
    let active = true

    async function checkSession() {
      const savedToken =
        sessionStorage.getItem('workguard_token') || ''

      if (!savedToken) {
        if (active) {
          setChecking(false)
        }
        return
      }

      try {
        const response = await fetch(
          `${API_BASE}/me/`,
          {
            method: 'GET',
            headers: {
              Authorization: `Token ${savedToken}`,
            },
          }
        )

        if (response.status === 401 || response.status === 403) {
          sessionStorage.removeItem('workguard_token')

          if (active) {
            setToken('')
          }

          return
        }

        if (!response.ok) {
          const data = await response.json().catch(() => ({}))

          throw new Error(
            data.detail ||
            `Session verification failed (HTTP ${response.status}).`
          )
        }

        if (active) {
          setToken(savedToken)
          setMustChangePassword(Boolean((await response.clone().json().catch(() => ({}))).must_change_password))
          setError('')
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to connect to the backend.'
          )
        }
      } finally {
        if (active) {
          setChecking(false)
        }
      }
    }

    checkSession()

    return () => {
      active = false
    }
  }, [])

  // Handle email verification and password reset links.
  useEffect(() => {
    let active = true

    async function handleAuthAction() {
      const params = new URLSearchParams(
        window.location.search
      )

      const action = params.get('auth_action')
      const userId = params.get('uid')
      const verificationToken = params.get('token')

      if (
        action === 'verify' &&
        userId &&
        verificationToken
      ) {
        setBusy(true)

        try {
          const response = await fetch(
            `${API}/verify-email/`,
            {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify({
                uid: userId,
                token: verificationToken,
              }),
            }
          )

          const data = await readResponse(response)

          if (active) {
            setMessage(
              data.message ||
              'Email verified. You can now log in.'
            )
            setError('')
            setMode('login')
          }
        } catch (err) {
          if (active) {
            setError(
              err instanceof Error
                ? err.message
                : 'Email verification failed.'
            )
          }
        } finally {
          if (active) {
            setBusy(false)
          }

          window.history.replaceState(
            {},
            '',
            window.location.pathname
          )
        }
      } else if (
        action === 'reset' &&
        userId &&
        verificationToken
      ) {
        setUid(userId)
        setActionToken(verificationToken)
        setMode('reset')

        window.history.replaceState(
          {},
          '',
          window.location.pathname
        )
      }
    }

    handleAuthAction()

    return () => {
      active = false
    }
  }, [])

  async function resendVerificationEmail() {
    setError('')
    setMessage('')
    setBusy(true)

    try {
      const response = await fetch(`${API}/resend-verification/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim() }),
      })
      const data = await readResponse(response)
      setMessage(data.message || 'If the account needs verification, a new email has been sent.')
      setShowResendVerification(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to resend verification email.')
    } finally {
      setBusy(false)
    }
  }

  async function submit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault()

    setError('')
    setMessage('')

    if (mode === 'reset' && password !== confirm) {
      setError('Passwords do not match.')
      return
    }

    setBusy(true)

    try {
      const endpoint =
        mode === 'login'
          ? 'login'
          : mode === 'register'
            ? 'register'
            : mode === 'forgot'
              ? 'password-reset'
              : 'password-reset-confirm'

      let body: Record<string, string>

      if (mode === 'reset') {
        body = {
          uid,
          token: actionToken,
          password,
        }
      } else if (mode === 'forgot') {
        body = {
          email: email.trim(),
        }
      } else {
        body = {
          email: email.trim(),
          password,
        }
      }

      const response = await fetch(
        `${API}/${endpoint}/`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(body),
        }
      )

      const data = await readResponse(response)

      if (mode === 'login') {
        if (!data.token) {
          throw new Error(
            'Login response did not contain an authentication token.'
          )
        }

        // Save token before loading protected dashboard data.
        sessionStorage.setItem(
          'workguard_token',
          data.token
        )

        setToken(data.token)
        setMustChangePassword(Boolean(data.must_change_password))
        setCurrentPassword(password)
        setError('')
        setMessage('')
        setPassword('')

        return
      }

      setMessage(
        data.message || 'Request completed successfully.'
      )

      if (mode === 'register') {
        setPassword('')
        setMode('login')
      }

      if (mode === 'reset') {
        setPassword('')
        setConfirm('')
        setMode('login')
      }
    } catch (err) {
      const errorMessage = err instanceof Error
        ? err.message
        : 'Something went wrong. Please try again.'
      setError(errorMessage)
      setShowResendVerification(
        mode === 'login' &&
        errorMessage.toLowerCase().includes('verify your email')
      )
    } finally {
      setBusy(false)
    }
  }

  async function logout() {
    const savedToken =
      sessionStorage.getItem('workguard_token') || ''

    try {
      await fetch(`${API}/logout/`, {
        method: 'POST',
        headers: {
          Authorization: `Token ${savedToken}`,
        },
      })
    } catch {
      // Clear local session even if the backend is unavailable.
    }

    sessionStorage.removeItem('workguard_token')

    setToken('')
    setMustChangePassword(false)
    setCurrentPassword('')
    setPassword('')
    setConfirm('')
    setError('')
    setMessage('')
    setMode('login')
  }

  if (checking) {
    return (
      <main
        style={{
          minHeight: '100vh',
          display: 'grid',
          placeItems: 'center',
          fontFamily: 'Inter, system-ui, sans-serif',
          color: '#475569',
        }}
      >
        Checking your WorkGuard AI session...
      </main>
    )
  }

  if (token && mustChangePassword) {
    async function changeTemporaryPassword(event: FormEvent<HTMLFormElement>) {
      event.preventDefault()
      setError('')
      setMessage('')
      if (password !== confirm) { setError('New passwords do not match.'); return }
      setBusy(true)
      try {
        const response = await fetch(`${API}/change-password/`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Authorization: `Token ${token}` },
          body: JSON.stringify({ current_password: currentPassword, new_password: password, confirm_password: confirm }),
        })
        const data = await readResponse(response)
        setMessage(data.message || 'Password changed successfully.')
        setMustChangePassword(false)
        setCurrentPassword('')
        setPassword('')
        setConfirm('')
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to change password.')
      } finally { setBusy(false) }
    }
    return (
      <main style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 20, background: '#f1f5f9', fontFamily: 'Inter, system-ui, sans-serif' }}>
        <section style={{ width: '100%', maxWidth: 440, background: 'white', padding: 32, borderRadius: 18, boxShadow: '0 15px 45px #0f172a18' }}>
          <h1 style={{ margin: '0 0 8px', fontSize: 26 }}>Set your new password</h1>
          <p style={{ color: '#64748b' }}>Your Owner has created this account. Change the temporary password to continue.</p>
          {error && <p role="alert" style={{ color: '#b91c1c', background: '#fef2f2', padding: 10, borderRadius: 8 }}>{error}</p>}
          {message && <p style={{ color: '#047857' }}>{message}</p>}
          <form onSubmit={changeTemporaryPassword} style={{ display: 'grid', gap: 12, marginTop: 18 }}>
            <label>Temporary password<input required type="password" value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} style={field}/></label>
            <label>New password<input required minLength={8} type="password" value={password} onChange={e => setPassword(e.target.value)} style={field}/></label>
            <label>Confirm new password<input required minLength={8} type="password" value={confirm} onChange={e => setConfirm(e.target.value)} style={field}/></label>
            <button disabled={busy} style={{ padding: 12, border: 0, borderRadius: 9, background: '#2563eb', color: 'white', fontWeight: 600 }}>{busy ? 'Saving...' : 'Change password and continue'}</button>
          </form>
          <button onClick={logout} style={{ marginTop: 14, color: '#475569', textDecoration: 'underline' }}>Log out</button>
        </section>
      </main>
    )
  }

  if (token) {
    return (
      <>
        <button
          onClick={logout}
          style={{
            position: 'fixed',
            zIndex: 10000,
            right: 16,
            top: 12,
            padding: '8px 14px',
            border: '1px solid #cbd5e1',
            borderRadius: 8,
            background: '#fff',
            cursor: 'pointer',
          }}
        >
          Log out
        </button>

        {children}
      </>
    )
  }

  const title =
    mode === 'login'
      ? 'Welcome back'
      : mode === 'register'
        ? 'Create your account'
        : mode === 'forgot'
          ? 'Reset password'
          : 'Choose a new password'

  return (
    <main
      style={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        padding: 20,
        background: '#f1f5f9',
        fontFamily: 'Inter, system-ui, sans-serif',
      }}
    >
      <section
        style={{
          width: '100%',
          maxWidth: 420,
          background: 'white',
          padding: 32,
          borderRadius: 18,
          boxShadow: '0 15px 45px #0f172a18',
        }}
      >
        <h1
          style={{
            margin: '0 0 5px',
            fontSize: 27,
          }}
        >
          WorkGuard AI
        </h1>

        <p
          style={{
            color: '#64748b',
            marginBottom: 24,
          }}
        >
          {title}
        </p>

        {message && (
          <p
            style={{
              padding: 10,
              background: '#ecfdf5',
              color: '#047857',
              borderRadius: 8,
            }}
          >
            {message}
          </p>
        )}

        {error && (
          <p
            role="alert"
            style={{
              padding: 10,
              background: '#fef2f2',
              color: '#b91c1c',
              borderRadius: 8,
              overflowWrap: 'anywhere',
            }}
          >
            {error}
          </p>
        )}

        <form
          onSubmit={submit}
          style={{
            display: 'grid',
            gap: 14,
          }}
        >
          {mode !== 'reset' && (
            <label>
              Email address

              <input
                required
                type="email"
                autoComplete="email"
                value={email}
                onChange={event =>
                  setEmail(event.target.value)
                }
                style={field}
              />
            </label>
          )}

          {['login', 'register', 'reset'].includes(mode) && (
            <label>
              {mode === 'reset'
                ? 'New password'
                : 'Password'}

              <input
                required
                minLength={8}
                type="password"
                autoComplete={
                  mode === 'login'
                    ? 'current-password'
                    : 'new-password'
                }
                value={password}
                onChange={event =>
                  setPassword(event.target.value)
                }
                style={field}
              />
            </label>
          )}

          {mode === 'reset' && (
            <label>
              Confirm password

              <input
                required
                minLength={8}
                type="password"
                autoComplete="new-password"
                value={confirm}
                onChange={event =>
                  setConfirm(event.target.value)
                }
                style={field}
              />
            </label>
          )}

          <button
            type="submit"
            disabled={busy}
            style={{
              padding: 13,
              border: 0,
              borderRadius: 9,
              background: '#2563eb',
              color: 'white',
              fontWeight: 700,
              cursor: busy ? 'not-allowed' : 'pointer',
              opacity: busy ? 0.7 : 1,
            }}
          >
            {busy
              ? 'Please wait...'
              : mode === 'login'
                ? 'Log in'
                : mode === 'register'
                  ? 'Create account'
                  : mode === 'forgot'
                    ? 'Send reset link'
                    : 'Update password'}
          </button>
        </form>

        {mode === 'login' && showResendVerification && (
          <button
            type="button"
            disabled={busy || !email.trim()}
            onClick={resendVerificationEmail}
            style={{
              marginTop: 12,
              color: '#2563eb',
              textDecoration: 'underline',
              fontSize: 13,
              cursor: busy ? 'not-allowed' : 'pointer',
              opacity: busy ? 0.6 : 1,
            }}
          >
            {busy ? 'Sending verification email...' : 'Resend verification email'}
          </button>
        )}

        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: 16,
            marginTop: 18,
            fontSize: 13,
          }}
        >
          {mode === 'login' ? (
            <>
              <button
                type="button"
                onClick={() => {
                  setError('')
                  setMessage('')
                  setMode('register')
                }}
              >
                Create account
              </button>

              <button
                type="button"
                onClick={() => {
                  setError('')
                  setMessage('')
                  setMode('forgot')
                }}
              >
                Forgot password?
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => {
                setError('')
                setMessage('')
                setMode('login')
              }}
            >
              Back to login
            </button>
          )}
        </div>

        {(mode === 'register' || mode === 'forgot') && (
          <p
            style={{
              fontSize: 12,
              color: '#64748b',
              marginTop: 16,
            }}
          >
            During local development, open the verification
            or password reset link printed in the Django
            backend terminal.
          </p>
        )}
      </section>
    </main>
  )
}
