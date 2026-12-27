import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ZAxis,
} from 'recharts'

const Tip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const p = payload[0].payload
  return (
    <div style={{ background: 'var(--bg-secondary)', border: '1px solid var(--glass-border)', borderRadius: 6, padding: '8px 12px', fontSize: '0.78rem' }}>
      <p style={{ color: 'var(--text-primary)', fontWeight: 600, marginBottom: 4 }}>{p.name}</p>
      <p style={{ color: 'var(--text-secondary)' }}>LOC: {p.loc}</p>
      <p style={{ color: 'var(--text-secondary)' }}>CC max: {p.cc}</p>
      <p style={{ color: 'var(--text-secondary)' }}>MI: {p.mi?.toFixed?.(1) ?? '—'}</p>
    </div>
  )
}

export default function ScatterCCvsLOC({ rows, height = 280 }) {
  const data = (rows || [])
    .filter(r => typeof r.loc === 'number' && typeof r.cc_max === 'number')
    .map(r => ({
      name: r.relative_path,
      loc: r.loc,
      cc: r.cc_max,
      mi: r.mi_score,
    }))

  return (
    <div className="chart-container">
      <div className="chart-title">Cyclomatic complexity vs LOC</div>
      <ResponsiveContainer width="100%" height={height}>
        <ScatterChart margin={{ top: 10, right: 16, left: 8, bottom: 18 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis type="number" dataKey="loc" name="LOC" tick={{ fill: '#8b949e', fontSize: 11 }} label={{ value: 'Lines of code', position: 'insideBottom', offset: -8, fill: '#8b949e', fontSize: 11 }} />
          <YAxis type="number" dataKey="cc" name="CC max" tick={{ fill: '#8b949e', fontSize: 11 }} label={{ value: 'CC max', angle: -90, position: 'insideLeft', fill: '#8b949e', fontSize: 11 }} />
          <ZAxis range={[50, 50]} />
          <Tooltip content={<Tip />} cursor={{ strokeDasharray: '3 3' }} />
          <Scatter data={data} fill="#87CEB4" fillOpacity={0.75} />
        </ScatterChart>
      </ResponsiveContainer>
      <p className="chart-note">Each dot is a file. Right means larger, up means more complex. The upper-right corner is large and hard to follow; a high point on the left is a small file with a dense branch.</p>
    </div>
  )
}
