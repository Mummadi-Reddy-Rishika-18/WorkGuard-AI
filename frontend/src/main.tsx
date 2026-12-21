import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import AuthGate from './AuthGate'
import LanguageSwitcher from './LanguageSwitcher'
const originalFetch = window.fetch.bind(window)
window.fetch = (input: RequestInfo | URL, init: RequestInit = {}) => {
 const url = typeof input === 'string' ? input : input instanceof URL ? input.toString() : input.url
 const headers = new Headers(init.headers || (input instanceof Request ? input.headers : undefined))
 const token = sessionStorage.getItem('workguard_token')
 if (url.startsWith('/api/') && token && !url.startsWith('/api/auth/')) headers.set('Authorization', `Token ${token}`)
 return originalFetch(input, { ...init, headers })
}
createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <>
      <div style={{ position: 'fixed', top: 16, left: 16, zIndex: 20000 }}>
        <LanguageSwitcher />
      </div>
      <AuthGate><App /></AuthGate>
    </>
  </StrictMode>
)
