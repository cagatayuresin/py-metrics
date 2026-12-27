import { useEffect, useState } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import {
  IconHome,
  IconHistory,
  IconGitCompare,
  IconBook,
  IconActivity,
  IconMenu2,
  IconX,
  IconLogout,
  IconUser,
  IconSun,
  IconMoon,
} from '@tabler/icons-react'
import Logo from './Logo'
import ProcessWatcher from './ProcessWatcher'
import { useAuth } from '../context/AuthContext'
import { getActiveProgress } from '../api'

const navItems = [
  { to: '/', icon: IconHome, label: 'New Analysis' },
  { to: '/processes', icon: IconActivity, label: 'Processes' },
  { to: '/history', icon: IconHistory, label: 'History' },
  { to: '/compare', icon: IconGitCompare, label: 'Compare' },
  { to: '/references', icon: IconBook, label: 'References' },
]

function readInitialTheme() {
  const stored = localStorage.getItem('theme')
  if (stored === 'dark' || stored === 'light') return stored
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [theme, setTheme] = useState(readInitialTheme)
  const [activeCount, setActiveCount] = useState(0)
  const { user, authEnabled, logout } = useAuth()
  const navigate = useNavigate()
  const darkMode = theme === 'dark'

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    let cancelled = false
    const poll = async () => {
      try {
        const data = await getActiveProgress(1)
        if (!cancelled) setActiveCount(data.total_active || 0)
      } catch {
        if (!cancelled) setActiveCount(0)
      }
    }
    void poll()
    const interval = setInterval(() => { void poll() }, 5000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [])

  const toggleDarkMode = () => {
    setTheme((current) => (current === 'dark' ? 'light' : 'dark'))
  }

  const closeSidebar = () => setSidebarOpen(false)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="app-layout">
      <button
        className="mobile-menu-btn"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        aria-label="Toggle navigation menu"
      >
        {sidebarOpen ? <IconX size={20} /> : <IconMenu2 size={20} />}
      </button>

      <button
        type="button"
        className={`sidebar-overlay ${sidebarOpen ? 'is-active' : ''}`}
        onClick={closeSidebar}
        aria-label="Close navigation menu"
      />

      <aside className={`app-sidebar ${sidebarOpen ? 'is-open' : ''}`}>
        <div className="sidebar-logo">
          <Logo size={40} className="logo-mark" />
          <div>
            <h1>PyMetrics</h1>
            <p className="sidebar-kicker">Software metrics</p>
          </div>
        </div>

        <nav className="menu">
          <ul className="menu-list">
            {navItems.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) => isActive ? 'is-active' : ''}
                  onClick={closeSidebar}
                >
                  <span className="icon-text">
                    <span className="icon">
                      <item.icon size={20} stroke={2} />
                    </span>
                    <span>{item.label}</span>
                    {item.to === '/processes' && activeCount > 0 && (
                      <span className="nav-badge">{activeCount}</span>
                    )}
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div className="sidebar-footer">
          <button
            className="button is-small is-light is-fullwidth"
            onClick={toggleDarkMode}
          >
            <span className="icon">{darkMode ? <IconSun size={14} /> : <IconMoon size={14} />}</span>
            <span>{darkMode ? 'Light Mode' : 'Dark Mode'}</span>
          </button>
          {authEnabled && user && (
            <div className="sidebar-user">
              <div className="sidebar-user-name">
                <IconUser size={16} />
                <span>{user.full_name || user.email}</span>
              </div>
              <button
                className="button is-small is-light is-fullwidth"
                onClick={handleLogout}
              >
                <span className="icon"><IconLogout size={14} /></span>
                <span>Logout</span>
              </button>
            </div>
          )}
          <p className="sidebar-version">PyMetrics Platform v1.1</p>
        </div>
      </aside>

      <main className="app-main">
        <Outlet />
      </main>

      <ProcessWatcher />
    </div>
  )
}
