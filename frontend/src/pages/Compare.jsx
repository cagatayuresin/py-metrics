import { useEffect, useState } from 'react'
import { IconGitCompare } from '@tabler/icons-react'
import { getAnalyses, getSummary } from '../api'
import MetricCard from '../components/MetricCard'

export default function Compare() {
  const [analyses, setAnalyses] = useState([])
  const [leftId, setLeftId] = useState('')
  const [rightId, setRightId] = useState('')
  const [leftSummary, setLeftSummary] = useState(null)
  const [rightSummary, setRightSummary] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let cancelled = false

    const loadCompletedAnalyses = async () => {
      setLoading(true)
      try {
        const pageSize = 200
        let skip = 0
        let total = pageSize
        const completed = []

        while (skip < total) {
          const data = await getAnalyses(skip, pageSize, { status: 'done' })
          completed.push(...data.analyses)
          total = data.total
          skip += pageSize
        }

        if (!cancelled) setAnalyses(completed)
      } catch (err) {
        console.error("Failed to load completed analyses:", err)
        if (!cancelled) setAnalyses([])
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    loadCompletedAnalyses()
    return () => { cancelled = true }
  }, [])

  useEffect(() => {
    if (leftId) getSummary(leftId).then(setLeftSummary).catch(() => {})
    else setLeftSummary(null)
  }, [leftId])

  useEffect(() => {
    if (rightId) getSummary(rightId).then(setRightSummary).catch(() => {})
    else setRightSummary(null)
  }, [rightId])

  const getVal = (summary, metric) => {
    const m = summary?.metrics?.find((x) => x.metric === metric)
    return m?.mean ?? null
  }

  const compareRows = [
    { label: 'Total Files', key: 'total_files', fromSummary: false },
    { label: 'Total Classes', key: 'total_classes', fromSummary: false },
    { label: 'Total Functions', key: 'total_functions', fromSummary: false },
    { label: 'Avg LOC', key: 'loc', fromSummary: true },
    { label: 'Avg CC', key: 'cc_mean', fromSummary: true },
    { label: 'Avg MI', key: 'mi_score', fromSummary: true },
    { label: 'Avg Halstead Volume', key: 'halstead_volume', fromSummary: true },
    { label: 'Avg Pylint Score', key: 'pylint_score', fromSummary: true },
    { label: 'Avg WMC', key: 'wmc', fromSummary: true },
    { label: 'Avg CBO', key: 'cbo', fromSummary: true },
    { label: 'Avg RFC', key: 'rfc', fromSummary: true },
    { label: 'Avg LCOM', key: 'lcom', fromSummary: true },
    { label: 'Avg Revisions', key: 'revisions', fromSummary: true },
  ]

  const getCompareValue = (summary, row) => {
    if (!summary) return '—'
    if (row.fromSummary) {
      const val = getVal(summary, row.key)
      if (val === null) return '—'
      if (row.format) return row.format(val)
      return typeof val === 'number' ? val.toFixed(2) : val
    }
    const val = summary[row.key]
    if (val === null || val === undefined) return '—'
    if (row.format) return row.format(val)
    return typeof val === 'number' ? (Number.isInteger(val) ? val : val.toFixed(2)) : val
  }

  return (
    <div className="fade-in">
      <h1 className="title is-3" style={{ marginBottom: '1.5rem' }}>
        <span className="icon-text">
          <span className="icon"><IconGitCompare size={28} /></span>
          <span>Analysis Comparison</span>
        </span>
      </h1>

      <div className="columns" style={{ marginBottom: '2rem' }}>
        <div className="column is-6">
          <div className="field">
            <label className="label">Left Analysis</label>
            <div className="control">
              <div className="select is-fullwidth">
                <select
                  value={leftId}
                  onChange={(e) => setLeftId(e.target.value)}
                  style={{ background: 'var(--bg-tertiary)', color: 'var(--text-primary)', border: '1px solid var(--glass-border)' }}
                >
                  <option value="">{loading ? 'Loading completed analyses...' : 'Select analysis...'}</option>
                  {analyses.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.repo_name} ({a.branch}) — {new Date(a.created_at).toLocaleDateString('en-US')}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        </div>
        <div className="column is-6">
          <div className="field">
            <label className="label">Right Analysis</label>
            <div className="control">
              <div className="select is-fullwidth">
                <select
                  value={rightId}
                  onChange={(e) => setRightId(e.target.value)}
                  style={{ background: 'var(--bg-tertiary)', color: 'var(--text-primary)', border: '1px solid var(--glass-border)' }}
                >
                  <option value="">{loading ? 'Loading completed analyses...' : 'Select analysis...'}</option>
                  {analyses.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.repo_name} ({a.branch}) — {new Date(a.created_at).toLocaleDateString('en-US')}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>
        </div>
      </div>

      {(leftSummary || rightSummary) && (
        <div className="glass-card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table is-fullwidth">
            <thead>
              <tr>
                <th>Metric</th>
                <th style={{ textAlign: 'center' }}>{leftSummary?.repo_name || 'Left'}</th>
                <th style={{ textAlign: 'center' }}>{rightSummary?.repo_name || 'Right'}</th>
                <th style={{ textAlign: 'center' }}>Diff</th>
              </tr>
            </thead>
            <tbody>
              {compareRows.map((row) => {
                const lVal = leftSummary ? getCompareValue(leftSummary, row) : '—'
                const rVal = rightSummary ? getCompareValue(rightSummary, row) : '—'
                const lNum = parseFloat(lVal)
                const rNum = parseFloat(rVal)
                const diff = !isNaN(lNum) && !isNaN(rNum) ? (rNum - lNum).toFixed(2) : '—'

                return (
                  <tr key={row.key}>
                    <td><strong>{row.label}</strong></td>
                    <td style={{ textAlign: 'center' }}>{lVal}</td>
                    <td style={{ textAlign: 'center' }}>{rVal}</td>
                    <td style={{
                      textAlign: 'center',
                      color: diff === '—' ? 'var(--text-muted)' : parseFloat(diff) > 0 ? 'var(--warning)' : parseFloat(diff) < 0 ? 'var(--success)' : 'var(--text-secondary)',
                    }}>
                      {diff !== '—' && parseFloat(diff) > 0 ? '+' : ''}{diff}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {!leftSummary && !rightSummary && (
        <div className="glass-card" style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
          {loading ? 'Loading completed analyses...' : analyses.length === 0 ? 'No completed analyses available yet' : 'Select two analyses to compare'}
        </div>
      )}
    </div>
  )
}
