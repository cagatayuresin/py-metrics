import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { IconLoader2, IconAlertCircle, IconCheck, IconExternalLink } from '@tabler/icons-react'
import { getActiveProgress } from '../api'

export default function GlobalProgress() {
  const [activeAnalyses, setActiveAnalyses] = useState([])
  const [totalActive, setTotalActive] = useState(0)

  // Poll a single aggregate endpoint instead of opening many EventSource
  // connections, which can starve normal page requests during large batches.
  useEffect(() => {
    let cancelled = false

    const fetchActive = async () => {
      try {
        const data = await getActiveProgress(5)
        if (cancelled) return
        setActiveAnalyses(data.analyses || [])
        setTotalActive(data.total_active || 0)
      } catch (err) {
        console.error("Global progress fetch failed:", err)
      }
    }

    fetchActive()
    const interval = setInterval(fetchActive, 5000)
    return () => {
      cancelled = true
      clearInterval(interval)
    }
  }, [])

  if (totalActive === 0) return null

  return (
    <div className="floating-progress fade-in">
      <div className="floating-progress-header">
        <span style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <IconLoader2 className="is-spinning" size={18} style={{ color: 'var(--py-blue-slate)' }} />
          <span>
            Background Processes ({activeAnalyses.length < totalActive ? `${activeAnalyses.length} of ${totalActive}` : totalActive})
          </span>
        </span>
      </div>
      
      <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
        {activeAnalyses.map(analysis => {
          const id = analysis.id
          const progress = analysis.progress || 0
          
          return (
            <div key={id} style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem' }}>
                <strong style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: '200px' }}>
                  {analysis.repo_name}
                </strong>
                <span style={{ color: 'var(--text-secondary)' }}>{Math.round(progress * 100)}%</span>
              </div>
              <progress 
                className={`progress is-small ${analysis.status === 'failed' ? 'is-danger' : 'is-primary'}`} 
                value={progress * 100} 
                max="100"
                style={{ margin: '4px 0', height: '6px' }}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                <span style={{ whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', flex: 1, marginRight: '10px' }}>
                  {analysis.status === 'failed' ? <IconAlertCircle size={12} style={{ color: 'var(--danger)', verticalAlign: 'middle', marginRight: '4px' }}/> : null}
                  {analysis.status === 'done' ? <IconCheck size={12} style={{ color: 'var(--success)', verticalAlign: 'middle', marginRight: '4px' }}/> : null}
                  {analysis.message}
                </span>
                
                {analysis.status === 'done' && (
                  <Link to={`/analysis/${id}`} style={{ fontWeight: 'bold', display: 'flex', alignItems: 'center', gap: '4px' }}>Details <IconExternalLink size={12} /></Link>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
