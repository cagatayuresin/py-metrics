import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { IconAlertCircle, IconCheck, IconInfoCircle, IconX } from '@tabler/icons-react'

const ToastContext = createContext(null)

let toastSeq = 0

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const dismiss = useCallback((id) => {
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }, [])

  const push = useCallback((toast) => {
    const id = ++toastSeq
    const next = {
      id,
      tone: toast.tone || 'info',
      title: toast.title,
      message: toast.message,
    }
    setToasts((current) => [...current.slice(-3), next])
    window.setTimeout(() => dismiss(id), toast.duration ?? 4200)
    return id
  }, [dismiss])

  const value = useMemo(() => ({ push, dismiss }), [push, dismiss])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-stack" aria-live="polite" aria-relevant="additions">
        {toasts.map((toast) => (
          <div key={toast.id} className={`toast toast-${toast.tone}`} role="status">
            <span className="toast-icon">
              {toast.tone === 'success' && <IconCheck size={16} />}
              {toast.tone === 'error' && <IconAlertCircle size={16} />}
              {toast.tone === 'info' && <IconInfoCircle size={16} />}
            </span>
            <div className="toast-body">
              {toast.title && <strong>{toast.title}</strong>}
              {toast.message && <p>{toast.message}</p>}
            </div>
            <button className="toast-close" onClick={() => dismiss(toast.id)} aria-label="Dismiss notification">
              <IconX size={14} />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) {
    throw new Error('useToast must be used within ToastProvider')
  }
  return ctx
}
