import { useEffect, useRef, useState } from 'react'
import { IconChartBar } from '@tabler/icons-react'
import { createProgressStream } from '../api'

const STEPS = [
  { key: 'cloning', label: 'Cloning' },
  { key: 'analyzing', label: 'Metric Analysis' },
  { key: 'git_analysis', label: 'Git History' },
  { key: 'generating_csv', label: 'CSV Generation' },
]

export default function ProgressLog({ analysisId, onComplete }) {
  const [logs, setLogs] = useState([])
  const [currentStep, setCurrentStep] = useState('')
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('running')
  const [stats, setStats] = useState({ files_processed: 0, total_files: 0 })
  const logRef = useRef(null)
  const retryCount = useRef(0)
  const reconnectTimer = useRef(null)

  useEffect(() => {
    if (!analysisId) return

    const es = createProgressStream(analysisId)

    es.addEventListener('progress', (e) => {
      try {
        const data = JSON.parse(e.data)
        setCurrentStep(data.step || '')
        setProgress(data.progress || 0)
        setStats({
          files_processed: data.files_processed || 0,
          total_files: data.total_files || 0,
        })

        if (data.message) {
          const type = data.message.startsWith('WARNING') ? 'warning'
            : data.step === 'error' ? 'error'
            : data.step === 'done' ? 'success'
            : 'info'

          setLogs((prev) => [
            ...prev,
            {
              time: new Date().toLocaleTimeString('en-US'),
              message: data.message,
              type,
            },
          ])
        }
      } catch {}
    })

    es.addEventListener('complete', (e) => {
      try {
        const data = JSON.parse(e.data)
        setStatus(data.status)
        setProgress(1)
        if (data.status === 'done') {
          setLogs((prev) => [
            ...prev,
            { time: new Date().toLocaleTimeString('en-US'), message: 'Analysis completed successfully!', type: 'success' },
          ])
        } else {
          setLogs((prev) => [
            ...prev,
            { time: new Date().toLocaleTimeString('en-US'), message: `Error: ${data.message}`, type: 'error' },
          ])
        }
        onComplete?.(data.status)
      } catch {}
      es.close()
    })

    es.onerror = () => {
      es.close()
      // Reconnect with exponential backoff (max 5 retries)
      if (retryCount.current < 5) {
        const delay = 2000 * Math.pow(2, retryCount.current)
        retryCount.current += 1
        setLogs((prev) => [
          ...prev,
          { time: new Date().toLocaleTimeString('en-US'), message: `Connection lost. Reconnecting in ${delay / 1000}s...`, type: 'warning' },
        ])
        reconnectTimer.current = setTimeout(() => {
          // Re-trigger effect by toggling a dummy state
          setStatus('reconnecting')
        }, delay)
      } else {
        setLogs((prev) => [
          ...prev,
          { time: new Date().toLocaleTimeString('en-US'), message: 'Connection failed after 5 attempts. Please refresh the page.', type: 'error' },
        ])
        setStatus('disconnected')
      }
    }
    return () => {
      es.close()
      if (reconnectTimer.current) clearTimeout(reconnectTimer.current)
    }
  }, [analysisId, status === 'reconnecting'])

  useEffect(() => {
    if (logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight
    }
  }, [logs])

  const getStepIndex = () => STEPS.findIndex((s) => s.key === currentStep)

  return (
    <div className="glass-card slide-up" style={{ marginTop: '2rem' }}>
      <h3 className="title is-5" style={{ marginBottom: '1.5rem' }}>
        <span className="icon-text">
          <span className="icon" style={{ color: 'var(--py-yellow)' }}><IconChartBar size={20} /></span>
          <span>Analysis Progress</span>
        </span>
      </h3>

      {/* Step Indicators */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.5rem' }}>
        {STEPS.map((step, idx) => {
          const stepIdx = getStepIndex()
          const isCompleted = stepIdx > idx || status === 'done'
          const isActive = stepIdx === idx && status === 'running'

          return (
            <div key={step.key} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flex: 1 }}>
              <div style={{ textAlign: 'center', flex: '0 0 auto' }}>
                <div className={`step-dot ${isCompleted ? 'completed' : isActive ? 'active' : ''}`} />
                <div style={{ fontSize: '0.6rem', color: 'var(--text-muted)', marginTop: '4px', whiteSpace: 'nowrap' }}>
                  {step.label}
                </div>
              </div>
              {idx < STEPS.length - 1 && (
                <div className={`step-line ${isCompleted ? 'completed' : ''}`} />
              )}
            </div>
          )
        })}
      </div>

      {/* Progress Bar */}
      <div style={{ marginBottom: '1rem' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            {stats.total_files > 0
              ? `${stats.files_processed} / ${stats.total_files} files`
              : 'Preparing...'}
          </span>
          <span style={{ fontSize: '0.78rem', color: 'var(--text-secondary)' }}>
            {Math.round(progress * 100)}%
          </span>
        </div>
        <progress
          className={`progress is-small ${status === 'failed' ? 'is-danger' : 'is-primary'}`}
          value={progress * 100}
          max="100"
        />
      </div>

      {/* Log Stream */}
      <div className="progress-log" ref={logRef}>
        {logs.map((log, i) => (
          <div key={i} className={`log-entry ${log.type}`}>
            <span className="timestamp">{log.time}</span>
            {log.message}
          </div>
        ))}
        {logs.length === 0 && (
          <div className="log-entry" style={{ color: 'var(--text-muted)' }}>Waiting...</div>
        )}
      </div>
    </div>
  )
}
