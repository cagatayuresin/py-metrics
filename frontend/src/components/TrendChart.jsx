import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend,
} from 'recharts'

// File rows carry `age_days` + `revisions` + `avg_loc_added|deleted` only when
// the analysis was run with CLONE_SHALLOW=false. We surface a simple "churn by
// age bucket" view — files grouped by how long they've existed.
function bucketize(rows) {
  const buckets = [
    { name: '< 30d', min: 0, max: 30, added: 0, deleted: 0, files: 0 },
    { name: '30–180d', min: 30, max: 180, added: 0, deleted: 0, files: 0 },
    { name: '180–365d', min: 180, max: 365, added: 0, deleted: 0, files: 0 },
    { name: '1–3y', min: 365, max: 365 * 3, added: 0, deleted: 0, files: 0 },
    { name: '> 3y', min: 365 * 3, max: Infinity, added: 0, deleted: 0, files: 0 },
  ]
  for (const r of rows || []) {
    if (r.age_days == null) continue
    const b = buckets.find(b => r.age_days >= b.min && r.age_days < b.max)
    if (!b) continue
    b.files += 1
    b.added += (r.avg_loc_added || 0) * (r.revisions || 1)
    b.deleted += (r.avg_loc_deleted || 0) * (r.revisions || 1)
  }
  return buckets.map(b => ({
    name: b.name,
    files: b.files,
    added: Math.round(b.added),
    deleted: Math.round(b.deleted),
  }))
}

const Tip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--glass-border)', borderRadius: 6, padding: '8px 12px', fontSize: '0.78rem' }}>
      <p style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{label}</p>
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }}>{p.name}: {p.value}</p>
      ))}
    </div>
  )
}

export default function TrendChart({ rows, height = 240 }) {
  const hasHistory = (rows || []).some(r => r.age_days != null && r.age_days > 0)
  const data = bucketize(rows)

  if (!hasHistory) {
    return (
      <div className="chart-container">
        <div className="chart-title">Churn by file age</div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          No git history available. Set <code>CLONE_SHALLOW=false</code> in the backend
          to enable age / revisions / churn metrics.
        </p>
      </div>
    )
  }

  return (
    <div className="chart-container">
      <div className="chart-title">Churn by file age</div>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis dataKey="name" tick={{ fill: '#8b949e', fontSize: 11 }} />
          <YAxis tick={{ fill: '#8b949e', fontSize: 11 }} />
          <Tooltip content={<Tip />} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line type="monotone" dataKey="added" stroke="#3fb950" strokeWidth={2} dot={false} name="Lines added" />
          <Line type="monotone" dataKey="deleted" stroke="#f85149" strokeWidth={2} dot={false} name="Lines deleted" />
          <Line type="monotone" dataKey="files" stroke="#58a6ff" strokeWidth={2} dot={false} name="Files" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
