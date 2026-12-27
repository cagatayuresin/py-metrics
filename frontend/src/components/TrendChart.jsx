import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts'

function bucketize(rows) {
  const buckets = [
    { name: 'CC 0–5', min: 0, max: 6, files: 0 },
    { name: 'CC 6–10', min: 6, max: 11, files: 0 },
    { name: 'CC 11–20', min: 11, max: 21, files: 0 },
    { name: 'CC 21–50', min: 21, max: 51, files: 0 },
    { name: 'CC 50+', min: 51, max: Infinity, files: 0 },
  ]
  for (const row of rows || []) {
    if (typeof row.cc_max !== 'number') continue
    const bucket = buckets.find((item) => row.cc_max >= item.min && row.cc_max < item.max)
    if (bucket) bucket.files += 1
  }
  return buckets
}

const Tip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--glass-border)', borderRadius: 6, padding: '8px 12px', fontSize: '0.78rem' }}>
      <p style={{ color: 'var(--text-primary)', fontWeight: 600 }}>{label}</p>
      <p style={{ color: 'var(--text-secondary)' }}>Files: {payload[0].value}</p>
    </div>
  )
}

export default function TrendChart({ rows, height = 240 }) {
  const data = bucketize(rows)
  const measured = data.some((item) => item.files > 0)

  if (!measured) {
    return (
      <div className="chart-container">
        <div className="chart-title">Files by max complexity</div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
          No complexity values available for this analysis.
        </p>
      </div>
    )
  }

  return (
    <div className="chart-container">
      <div className="chart-title">Files by max complexity</div>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={data} margin={{ top: 10, right: 10, left: 8, bottom: 18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis dataKey="name" tick={{ fill: '#8b949e', fontSize: 11 }} label={{ value: 'Max complexity in the file', position: 'insideBottom', offset: -8, fill: '#8b949e', fontSize: 11 }} />
          <YAxis allowDecimals={false} tick={{ fill: '#8b949e', fontSize: 11 }} label={{ value: 'Files', angle: -90, position: 'insideLeft', fill: '#8b949e', fontSize: 11 }} />
          <Tooltip content={<Tip />} />
          <Bar dataKey="files" fill="#87CEB4" name="Files" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
      <p className="chart-note">Each bar counts files by their hardest function. The right-hand bars are the ones that need more test cases.</p>
    </div>
  )
}
