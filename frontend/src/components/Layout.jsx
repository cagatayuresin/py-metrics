import { useState } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import {
  IconHome,
  IconHistory,
  IconGitCompare,
  IconBook,
  IconBrandPython,
  IconMenu2,
  IconX,
  IconLogout,
  IconUser,
  IconSun,
  IconMoon,
} from '@tabler/icons-react'
import GlobalProgress from './GlobalProgress'
import { useAuth } from '../context/AuthContext'

const navItems = [
  { to: '/', icon: IconHome, label: 'New Analysis' },
  { to: '/history', icon: IconHistory, label: 'History' },
  { to: '/compare', icon: IconGitCompare, label: 'Compare' },
  { to: '/references', icon: IconBook, label: 'References' },
]

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem('theme') === 'dark'
  })
  const { user, authEnabled, logout } = useAuth()
  const navigate = useNavigate()

  const toggleDarkMode = () => {
    const next = !darkMode
    setDarkMode(next)
    document.documentElement.setAttribute('data-theme', next ? 'dark' : 'light')
    localStorage.setItem('theme', next ? 'dark' : 'light')
  }

  // Apply theme on mount
  useState(() => {
    if (darkMode) {
      document.documentElement.setAttribute('data-theme', 'dark')
    }
  })

  const closeSidebar = () => setSidebarOpen(false)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="app-layout">
      {/* Mobile menu button */}
      <button
        className="mobile-menu-btn"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        aria-label="Toggle navigation menu"
      >
        {sidebarOpen ? <IconX size={20} /> : <IconMenu2 size={20} />}
      </button>

      {/* Overlay for mobile */}
      <div
        className={`sidebar-overlay ${sidebarOpen ? 'is-active' : ''}`}
        onClick={closeSidebar}
      />

      <aside className={`app-sidebar ${sidebarOpen ? 'is-open' : ''}`}>
        <div className="sidebar-logo">
          <div className="logo-icon">
            <IconBrandPython size={24} stroke={2} />
          </div>
          <h1>PyMetrics</h1>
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
                  </span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>

        <div style={{ marginTop: 'auto', paddingTop: '1rem', borderTop: '1px solid var(--border-color)' }}>
          <button
            className="button is-small is-light is-fullwidth"
            onClick={toggleDarkMode}
            style={{ marginBottom: '0.75rem' }}
          >
            <span className="icon">{darkMode ? <IconSun size={14} /> : <IconMoon size={14} />}</span>
            <span>{darkMode ? 'Light Mode' : 'Dark Mode'}</span>
          </button>
          {authEnabled && user && (
            <div style={{ marginBottom: '0.75rem' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
                <IconUser size={16} />
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                  {user.full_name || user.email}
                </span>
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
          <p style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            PyMetrics Platform v1.0
          </p>
        </div>
      </aside>

      <main className="app-main">
        <Outlet />
      </main>

      <GlobalProgress />
    </div>
  )
}
