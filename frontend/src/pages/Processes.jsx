import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { IconActivity, IconLoader2 } from '@tabler/icons-react'
import { getActiveProgress } from '../api'

export default function Processes() {
  const [analyses, setAnalyses] = useState([])
  const [totalActive, setTotalActive] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false

    const fetchActive = async () => {
      try {
        const data = await getActiveProgress(100)
        if (cancelled) return
        setAnalyses(data.analyses || [])
        setTotalActive(data.total_active || 0)
      } catch (err) {
        console.error('Failed to load processes:', err)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    void fetchActive()
    const interval = setInterval(() => { void fetchActive() }, 4000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [])

  return (
    <div className="fade-in">
      <div className="page-header">
        <h1 className="title is-4" style={{ marginBottom: 0 }}>
          <span className="icon-text">
            <span className="icon"><IconActivity size={24} /></span>
            <span>Processes</span>
          </span>
        </h1>
        <span className="tag is-light">{totalActive} active</span>
      </div>

      {loading ? (
        <div className="box" style={{ color: 'var(--text-muted)' }}>Loading active analyses…</div>
      ) : analyses.length === 0 ? (
        <div className="box empty-state">
          No analyses are running. Start one from New Analysis, then follow progress here.
        </div>
      ) : (
        <div className="process-list">
          {analyses.map((analysis) => {
            const progress = analysis.progress || 0
            return (
              <article key={analysis.id} className="box process-card">
                <div className="process-card-top">
                  <div>
                    <strong>{analysis.repo_name}</strong>
                    <p>{analysis.branch || 'main'} · #{analysis.id}</p>
                  </div>
                  <span className={`status-badge ${analysis.status}`}>
                    {analysis.status === 'pending' ? null : <IconLoader2 className="is-spinning" size={12} />}
                    {analysis.status}
                  </span>
                </div>
                <div className="process-card-meta">
                  <span>{Math.round(progress * 100)}%</span>
                  <span>{analysis.message || 'Waiting in queue'}</span>
                </div>
                <progress
                  className="progress is-small is-primary"
                  value={progress * 100}
                  max="100"
                />
                {analysis.current_file && (
                  <p className="process-file">{analysis.current_file}</p>
                )}
                <Link to="/history" className="process-link">View in History</Link>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
