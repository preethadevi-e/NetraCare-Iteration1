import { useState } from 'react'
import './App.css'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'

function App() {
  const [session, setSession] = useState(() => {
    return JSON.parse(localStorage.getItem('netracare_session') || 'null')
  })

  const login = (nextSession) => {
    localStorage.setItem('netracare_session', JSON.stringify(nextSession))
    setSession(nextSession)
  }

  const logout = () => {
    localStorage.removeItem('netracare_session')
    setSession(null)
  }

  return session ? (
    <Dashboard session={session} onLogout={logout} />
  ) : (
    <Login onLogin={login} />
  )
}

export default App
