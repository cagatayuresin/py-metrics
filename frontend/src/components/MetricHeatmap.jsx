const COLS = [
  { key: 'cc_max', label: 'CC max', invert: false, max: 25 },
  { key: 'mi_score', label: 'MI', invert: true, max: 100 },
  { key: 'pylint_score', label: 'Pylint', invert: true, max: 10 },
  { key: 'volume', label: 'Hal. Vol', invert: false, max: 5000 },
  { key: 'difficulty', label: 'Hal. Diff', invert: false, max: 40 },
  { key: 'comments_ratio', label: 'Comment %', invert: true, max: 100 },
]

// Green → yellow → red, optionally inverted (higher = better).
function cell(value, col) {
  if (value == null) return { bg: 'transparent', fg: 'var(--text-muted)', label: '—' }
  const ratio = Math.max(0, Math.min(1, value / col.max))
  const severity = col.invert ? 1 - ratio : ratio
  const hue = 120 - severity * 120 // 120=green, 0=red
  return {
    bg: `hsla(${hue}, 70%, 45%, ${0.18 + severity * 0.35})`,
    fg: 'var(--text-primary)',
    label: typeof value === 'number' ? value.toFixed(value < 10 ? 2 : 0) : value,
  }
}

export default function MetricHeatmap({ rows, topN = 20 }) {
  const ranked = [...(rows || [])]
    .filter(r => r.relative_path)
    .sort((a, b) => (b.cc_max || 0) - (a.cc_max || 0))
    .slice(0, topN)

  if (ranked.length === 0) {
    return (
      <div className="chart-container">
        <div className="chart-title">Metric heatmap — top {topN} by CC max</div>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>No data yet.</p>
      </div>
    )
  }

  return (
    <div className="chart-container">
      <div className="chart-title">Metric heatmap — top {topN} files by CC max</div>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ borderCollapse: 'separate', borderSpacing: 2, fontSize: '0.78rem', minWidth: '640px' }}>
          <thead>
            <tr>
              <th style={{ textAlign: 'left', padding: '4px 8px', color: 'var(--text-muted)', fontWeight: 500 }}>File</th>
              {COLS.map(c => (
                <th key={c.key} style={{ textAlign: 'center', padding: '4px 8px', color: 'var(--text-muted)', fontWeight: 500 }}>
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ranked.map((r, i) => (
              <tr key={i}>
                <td style={{ padding: '4px 8px', color: 'var(--text-secondary)', whiteSpace: 'nowrap', maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis' }} title={r.relative_path}>
                  {r.relative_path}
                </td>
                {COLS.map(c => {
                  const s = cell(r[c.key], c)
                  return (
                    <td key={c.key} style={{ padding: '4px 8px', textAlign: 'center', background: s.bg, color: s.fg, borderRadius: 4 }}>
                      {s.label}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
