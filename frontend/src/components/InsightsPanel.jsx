import TrendChart from './TrendChart'
import ScatterCCvsLOC from './ScatterCCvsLOC'
import MetricHeatmap from './MetricHeatmap'
import QualityGate from './QualityGate'
import DistributionChart from './DistributionChart'
import GithubSourceLink from './GithubSourceLink'

function numbers(rows, key) {
  return rows.map((row) => row[key]).filter((value) => typeof value === 'number')
}

function median(values) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  const mid = Math.floor(sorted.length / 2)
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2
}

function formatNumber(value, digits = 1) {
  if (value == null || Number.isNaN(value)) return '—'
  return Number.isInteger(value) ? String(value) : value.toFixed(digits)
}

function rankCounts(rows, key) {
  const order = ['A', 'B', 'C', 'D', 'E', 'F']
  const counts = Object.fromEntries(order.map((rank) => [rank, 0]))
  let missing = 0
  for (const row of rows) {
    const rank = row[key]
    if (counts[rank] == null) missing += 1
    else counts[rank] += 1
  }
  return {
    data: order.map((rank) => ({ name: rank, value: counts[rank] })),
    missing,
  }
}

function bandCounts(rows, key, bands) {
  const data = bands.map((band) => ({ name: band.name, value: 0 }))
  let missing = 0
  for (const row of rows) {
    const value = row[key]
    if (typeof value !== 'number') {
      missing += 1
      continue
    }
    const index = bands.findIndex((band) => value >= band.min && value < band.max)
    if (index >= 0) data[index].value += 1
  }
  return { data, missing }
}

function topRows(rows, key, direction, limit = 8) {
  return [...rows]
    .filter((row) => typeof row[key] === 'number')
    .sort((a, b) => (direction === 'desc' ? b[key] - a[key] : a[key] - b[key]))
    .slice(0, limit)
}

function RankTable({ title, note, rows, columns, analysis }) {
  return (
    <div className="chart-container">
      <div className="chart-title">{title}</div>
      <p className="chart-note">{note}</p>
      {rows.length === 0 ? (
        <p className="chart-note">No measured values for this list.</p>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table className="table is-fullwidth is-narrow insights-table">
            <thead>
              <tr>
                <th>File</th>
                {columns.map((column) => <th key={column.key}>{column.label}</th>)}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.relative_path}>
                  <td title={row.relative_path}>
                    <GithubSourceLink analysis={analysis} path={row.relative_path} />
                  </td>
                  {columns.map((column) => (
                    <td key={column.key}>{column.render ? column.render(row) : formatNumber(row[column.key], column.digits ?? 1)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

export default function InsightsPanel({ rows, analysis }) {
  const cc = numbers(rows, 'cc_max')
  const mi = numbers(rows, 'mi_score')
  const pylint = numbers(rows, 'pylint_score')
  const comments = numbers(rows, 'comments_ratio')
  const highComplexity = cc.filter((value) => value > 10).length
  const lowMi = mi.filter((value) => value < 20).length
  const banditFiles = rows.filter((row) => (row.bandit_high || 0) > 0)
  const ruffTotal = rows.reduce((sum, row) => sum + (row.ruff_issues || 0), 0)
  const ccRanks = rankCounts(rows, 'cc_rank')
  const miBands = bandCounts(rows, 'mi_score', [
    { name: '0–19', min: 0, max: 20 },
    { name: '20–49', min: 20, max: 50 },
    { name: '50–84', min: 50, max: 85 },
    { name: '85–100', min: 85, max: 101 },
  ])
  const pylintBands = bandCounts(rows, 'pylint_score', [
    { name: '0–4.9', min: 0, max: 5 },
    { name: '5–6.9', min: 5, max: 7 },
    { name: '7–8.9', min: 7, max: 9 },
    { name: '9–10', min: 9, max: 10.01 },
  ])

  const cards = [
    { label: 'Files measured', value: rows.length, hint: 'Each point and row below is one analyzed file.' },
    { label: 'Median CC max', value: formatNumber(median(cc), 0), hint: 'Typical worst function in a file. Higher means more branches.' },
    { label: 'Files with CC max > 10', value: highComplexity, hint: 'A common review threshold. Not a failure by itself.' },
    { label: 'Median MI', value: formatNumber(median(mi)), hint: 'Higher is better. Read it with size and complexity.' },
    { label: 'Files with MI < 20', value: lowMi, hint: 'Below the project A-band used by the quality gate.' },
    { label: 'Median Pylint', value: formatNumber(median(pylint)), hint: `${pylint.length} of ${rows.length} files have a score. Higher is better.` },
    { label: 'Median comment ratio', value: comments.length ? `${(median(comments) * 100).toFixed(1)}%` : '—', hint: 'Comment lines divided by all lines. Density, not quality.' },
    { label: 'Bandit high files', value: banditFiles.length, hint: 'Any high finding is worth a security look.' },
  ]

  return (
    <div className="insights-panel">
      <section className="insights-guide">
        <h2>How to read this page</h2>
        <p>
          These charts compare files inside this one analysis. They point to where a review should start.
          A high or low number is a signal, not a verdict that the code is bad.
        </p>
        <ul>
          <li><strong>Cyclomatic complexity</strong> counts independent paths. Rank A is the lowest band. Look at <code>cc_max</code> before the file average, because one hard function can hide inside a calm mean.</li>
          <li><strong>Maintainability Index</strong> is higher-is-better. A low score is a prompt to inspect complexity, volume, size, and comments together.</li>
          <li><strong>Pylint</strong> runs from 0 to 10. A blank score means the tool did not return a rating for that file.</li>
          <li><strong>Comment ratio</strong> is the share of lines that are comments. Sparse comments matter more when complexity is already high.</li>
          <li><strong>Fan-in</strong> is how many analyzed files import this module. A change in a high fan-in file can spread.</li>
          <li><strong>Bandit high</strong> counts high-severity security findings. Ruff counts lint findings. A blank count means that scanner did not return a result.</li>
        </ul>
      </section>

      <div className="insights-kpis">
        {cards.map((card) => (
          <article key={card.label} className="insights-kpi">
            <div className="insights-kpi-value">{card.value}</div>
            <div className="insights-kpi-label">{card.label}</div>
            <p>{card.hint}</p>
          </article>
        ))}
      </div>

      <p className="chart-note">
        Ruff findings across these files: <strong>{ruffTotal}</strong>.
        Pylint scores missing: <strong>{rows.length - pylint.length}</strong>.
        Maintainability scores missing: <strong>{rows.length - mi.length}</strong>.
      </p>

      <div className="columns">
        <div className="column is-6">
          <TrendChart rows={rows} />
        </div>
        <div className="column is-6">
          <ScatterCCvsLOC rows={rows} />
        </div>
      </div>

      <div className="columns">
        <div className="column is-4">
          <DistributionChart title="CC rank" data={ccRanks.data} />
          <p className="chart-note">A is simplest, F is most branched. {ccRanks.missing} files have no rank.</p>
        </div>
        <div className="column is-4">
          <DistributionChart title="Maintainability Index" data={miBands.data} />
          <p className="chart-note">Higher bands are easier to maintain. This project treats 20 and above as rank A. {miBands.missing} files have no MI.</p>
        </div>
        <div className="column is-4">
          <DistributionChart title="Pylint score" data={pylintBands.data} />
          <p className="chart-note">7 and above is the quality-gate default. {pylintBands.missing} files have no Pylint score.</p>
        </div>
      </div>

      <MetricHeatmap rows={rows} topN={20} analysis={analysis} />

      <div className="columns" style={{ marginTop: '1rem' }}>
        <div className="column is-6">
          <RankTable
            title="Highest complexity"
            note="Sorted by the most complex function in the file. Start here when estimating test effort."
            rows={topRows(rows, 'cc_max', 'desc')}
            analysis={analysis}
            columns={[
              { key: 'cc_max', label: 'CC max', digits: 0 },
              { key: 'cc_mean', label: 'CC mean' },
              { key: 'loc', label: 'LOC', digits: 0 },
              { key: 'mi_score', label: 'MI' },
            ]}
          />
        </div>
        <div className="column is-6">
          <RankTable
            title="Lowest maintainability"
            note="Lowest MI first. Check whether the score comes from complexity, size, or sparse comments."
            rows={topRows(rows, 'mi_score', 'asc')}
            analysis={analysis}
            columns={[
              { key: 'mi_score', label: 'MI' },
              { key: 'cc_max', label: 'CC max', digits: 0 },
              { key: 'volume', label: 'Hal. vol.', digits: 0 },
              { key: 'comments_ratio', label: 'Comments', render: (row) => `${((row.comments_ratio || 0) * 100).toFixed(1)}%` },
            ]}
          />
        </div>
      </div>

      <div className="columns">
        <div className="column is-6">
          <RankTable
            title="Widest change impact"
            note="Highest fan-in first. These modules are imported by the most analyzed files."
            rows={topRows(rows, 'fan_in', 'desc')}
            analysis={analysis}
            columns={[
              { key: 'fan_in', label: 'Fan-in', digits: 0 },
              { key: 'fan_out', label: 'Fan-out', digits: 0 },
              { key: 'cc_max', label: 'CC max', digits: 0 },
              { key: 'pylint_score', label: 'Pylint' },
            ]}
          />
        </div>
        <div className="column is-6">
          <RankTable
            title="Security and lint outliers"
            note="Files with the most Bandit findings, then Ruff findings. Open the file table for the exact counts."
            analysis={analysis}
            rows={[...rows]
              .filter((row) => (row.bandit_issues || 0) > 0 || (row.ruff_issues || 0) > 0)
              .sort((a, b) => (b.bandit_high || 0) - (a.bandit_high || 0) || (b.bandit_issues || 0) - (a.bandit_issues || 0) || (b.ruff_issues || 0) - (a.ruff_issues || 0))
              .slice(0, 8)}
            columns={[
              { key: 'bandit_high', label: 'Bandit H', digits: 0 },
              { key: 'bandit_issues', label: 'Bandit', digits: 0 },
              { key: 'ruff_issues', label: 'Ruff', digits: 0 },
              { key: 'pylint_errors', label: 'Pylint err.', digits: 0 },
            ]}
          />
        </div>
      </div>

      <QualityGate rows={rows} analysis={analysis} />
    </div>
  )
}
