import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { IconTrash, IconRefresh, IconExternalLink, IconHistory } from '@tabler/icons-react'
import { getAnalyses, deleteAnalysis, rerunAnalysis } from '../api'
import { SkeletonTable } from '../components/Skeleton'

const PAGE_SIZE = 50

export default function History() {
  const navigate = useNavigate()
  const [analyses, setAnalyses] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  const fetchData = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getAnalyses((page - 1) * PAGE_SIZE, PAGE_SIZE)
      setAnalyses(data.analyses)
      setTotal(data.total)
    } catch (err) {
      console.error("Failed to load history:", err)
    } finally {
      setLoading(false)
    }
  }, [page])

  useEffect(() => { fetchData() }, [fetchData])

  useEffect(() => {
    const hasActiveAnalyses = analyses.some((a) => a.status !== 'done' && a.status !== 'failed')
    if (!hasActiveAnalyses) return undefined

    const interval = setInterval(fetchData, 10000)
    return () => clearInterval(interval)
  }, [analyses, fetchData])

  const handleDelete = async (id, e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!window.confirm('Are you sure you want to delete this analysis?')) return
    
    try {
      await deleteAnalysis(id)
      await fetchData()
    } catch (err) {
      console.error("Delete failed:", err)
      alert("Delete failed. There might be a database lock in the background. Please refresh the page.")
    }
  }

  const handleRerun = async (id, e) => {
    e.preventDefault()
    e.stopPropagation()
    try {
      await rerunAnalysis(id)
      navigate('/')
    } catch (err) {
      console.error(err)
      alert("Relaunch failed.")
    }
  }

  const formatDate = (dateStr) => {
    if (!dateStr) return '\u2014'
    return new Date(dateStr).toLocaleString('en-US', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    })
  }

  const formatDuration = (sec) => {
    if (!sec) return '\u2014'
    if (sec < 60) return `${sec.toFixed(0)}s`
    return `${Math.floor(sec / 60)}m ${Math.round(sec % 60)}s`
  }

  return (
    <div className="fade-in">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <h1 className="title is-4" style={{ marginBottom: 0 }}>
          <span className="icon-text">
            <span className="icon" style={{ color: 'var(--py-blue-dark)' }}><IconHistory size={24} /></span>
            <span>Analysis History</span>
          </span>
        </h1>
        <span className="tag is-light">
          {total} analysis
        </span>
      </div>

      <div className="box" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ overflowX: 'auto' }}>
          <table className="table is-fullwidth is-hoverable">
            <thead>
              <tr>
                <th>Repo</th>
                <th>Branch</th>
                <th>Status</th>
                <th>Date</th>
                <th>Duration</th>
                <th>Files</th>
                <th>Classes</th>
                <th>Functions</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <SkeletonTable rows={5} columns={9} />
              ) : analyses.length === 0 ? (
                <tr>
                  <td colSpan="9" style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
                    No analyses performed yet. Start a new analysis!
                  </td>
                </tr>
              ) : (
                analyses.map((a) => (
                  <tr
                    key={a.id}
                    style={{ cursor: a.status === 'done' ? 'pointer' : 'default' }}
                    onClick={() => a.status === 'done' && navigate(`/analysis/${a.id}`)}
                  >
                    <td>
                      <div>
                        <strong style={{ fontSize: '0.9rem', color: 'var(--py-blue-dark)' }}>{a.repo_name}</strong>
                        {a.tag && (
                          <span className="tag is-small" style={{ marginLeft: '6px', background: 'var(--py-yellow)', color: '#FFFFFF', fontSize: '0.65rem' }}>
                            {a.tag}
                          </span>
                        )}
                      </div>
                    </td>
                    <td style={{ fontSize: '0.85rem' }}>{a.branch}</td>
                    <td>
                      <span className={`status-badge ${a.status}`}>
                        {a.status === 'done' ? '\u2713' : a.status === 'failed' ? '\u2717' : '\u25CF'}
                        {' '}{a.status.toUpperCase()}
                      </span>
                    </td>
                    <td style={{ fontSize: '0.85rem', whiteSpace: 'nowrap' }}>{formatDate(a.created_at)}</td>
                    <td style={{ fontSize: '0.85rem' }}>{formatDuration(a.analysis_duration_sec)}</td>
                    <td style={{ fontSize: '0.85rem' }}>{a.total_files || '\u2014'}</td>
                    <td style={{ fontSize: '0.85rem' }}>{a.total_classes || '\u2014'}</td>
                    <td style={{ fontSize: '0.85rem' }}>{a.total_functions || '\u2014'}</td>
                    <td>
                      <div className="buttons are-small" style={{ flexWrap: 'nowrap' }}>
                        {a.status === 'done' && (
                          <button className="button is-small is-info" onClick={(e) => { e.preventDefault(); e.stopPropagation(); navigate(`/analysis/${a.id}`) }} title="Details">
                            <IconExternalLink size={14} />
                          </button>
                        )}
                        <button className="button is-small is-light" onClick={(e) => handleRerun(a.id, e)} title="Rerun">
                          <IconRefresh size={14} />
                        </button>
                        <button className="button is-small is-danger" onClick={(e) => handleDelete(a.id, e)} title="Delete">
                          <IconTrash size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {totalPages > 1 && (
        <nav className="pagination is-small" style={{ marginTop: '1rem' }}>
          <button
            className="pagination-previous"
            disabled={page <= 1 || loading}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            Previous
          </button>
          <button
            className="pagination-next"
            disabled={page >= totalPages || loading}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
          >
            Next
          </button>
          <ul className="pagination-list">
            <li>
              <span className="pagination-link is-current">
                Page {page} / {totalPages}
              </span>
            </li>
          </ul>
        </nav>
      )}
    </div>
  )
}
