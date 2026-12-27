import { useEffect, useRef } from 'react'
import { getActiveProgress, getAnalysis } from '../api'
import { useToast } from '../context/ToastContext'

export default function ProcessWatcher() {
  const { push } = useToast()
  const previousIds = useRef(new Set())
  const primed = useRef(false)

  useEffect(() => {
    let cancelled = false

    const poll = async () => {
      try {
        const data = await getActiveProgress(100)
        if (cancelled) return
        const currentIds = new Set((data.analyses || []).map((item) => item.id))

        if (primed.current) {
          for (const id of previousIds.current) {
            if (currentIds.has(id)) continue
            try {
              const analysis = await getAnalysis(id)
              if (analysis.status === 'done') {
                push({
                  tone: 'success',
                  title: `${analysis.repo_name} finished`,
                  message: 'Open History or the analysis dashboard to inspect the metrics.',
                })
              } else if (analysis.status === 'failed') {
                push({
                  tone: 'error',
                  title: `${analysis.repo_name} failed`,
                  message: analysis.error_message || 'The analysis did not complete.',
                })
              }
            } catch {
              // Deleted analyses should not raise a toast.
            }
          }
        }

        previousIds.current = currentIds
        primed.current = true
      } catch (err) {
        console.error('Process watcher failed:', err)
      }
    }

    void poll()
    const interval = setInterval(() => { void poll() }, 5000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [push])

  return null
}
