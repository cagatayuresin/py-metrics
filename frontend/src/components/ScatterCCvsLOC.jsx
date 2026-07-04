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
        <ScatterChart margin={{ top: 10, right: 10, left: -10, bottom: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
          <XAxis type="number" dataKey="loc" name="LOC" tick={{ fill: '#8b949e', fontSize: 11 }} />
          <YAxis type="number" dataKey="cc" name="CC max" tick={{ fill: '#8b949e', fontSize: 11 }} />
          <ZAxis range={[50, 50]} />
          <Tooltip content={<Tip />} cursor={{ strokeDasharray: '3 3' }} />
          <Scatter data={data} fill="#FFD43B" fillOpacity={0.7} />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  )
}
