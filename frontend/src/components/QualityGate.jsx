import { useMemo, useState } from 'react'
import { IconCheck, IconX, IconShieldCheck } from '@tabler/icons-react'
import GithubSourceLink from './GithubSourceLink'

const DEFAULT_RULES = {
  mi_min: 20,
  cc_max_max: 10,
  pylint_min: 7.0,
  ruff_max: 10,
  bandit_high_max: 0,
}

function evaluate(row, rules) {
  const checks = [
    { name: 'MI ≥ ' + rules.mi_min, value: row.mi_score, pass: typeof row.mi_score === 'number' && row.mi_score >= rules.mi_min },
    { name: 'CC max ≤ ' + rules.cc_max_max, value: row.cc_max, pass: typeof row.cc_max === 'number' && row.cc_max <= rules.cc_max_max },
    { name: 'Pylint ≥ ' + rules.pylint_min.toFixed(1), value: row.pylint_score, pass: typeof row.pylint_score === 'number' && row.pylint_score >= rules.pylint_min },
    { name: 'Ruff ≤ ' + rules.ruff_max, value: row.ruff_issues, pass: typeof row.ruff_issues === 'number' && row.ruff_issues <= rules.ruff_max },
    { name: 'Bandit high ≤ ' + rules.bandit_high_max, value: row.bandit_high, pass: typeof row.bandit_high === 'number' && row.bandit_high <= rules.bandit_high_max },
  ]
  const missing = checks.filter(c => typeof c.value !== 'number').length
  const passed = checks.filter(c => c.pass).length
  return { checks, passed, missing, total: checks.length, allPass: passed === checks.length }
}

export default function QualityGate({ rows, analysis }) {
  const [rules, setRules] = useState(DEFAULT_RULES)

  const { verdicts, failRows, passRate } = useMemo(() => {
    const v = (rows || []).map(r => ({ row: r, ...evaluate(r, rules) }))
    const failed = v.filter(x => !x.allPass).sort((a, b) => a.passed - b.passed).slice(0, 15)
    const rate = v.length ? v.filter(x => x.allPass).length / v.length : 0
    return { verdicts: v, failRows: failed, passRate: rate }
  }, [rows, rules])

  return (
    <div className="glass-card" style={{ padding: '1rem' }}>
      <div className="chart-title" style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
        <IconShieldCheck size={16} /> Quality gate
      </div>
      <p className="chart-note">
        A file passes only when every measured check meets the threshold. A missing score does not count as a pass.
        Change the thresholds to see how sensitive the pass rate is. This gate does not change the stored metrics.
      </p>

      <div className="columns is-mobile is-variable is-2" style={{ marginBottom: '0.75rem' }}>
        <div className="column">
          <label className="label is-small">MI ≥</label>
          <input
            className="input is-small"
            type="number"
            step="1"
            value={rules.mi_min}
            onChange={e => setRules(r => ({ ...r, mi_min: Number(e.target.value) }))}
          />
        </div>
        <div className="column">
          <label className="label is-small">CC max ≤</label>
          <input
            className="input is-small"
            type="number"
            step="1"
            value={rules.cc_max_max}
            onChange={e => setRules(r => ({ ...r, cc_max_max: Number(e.target.value) }))}
          />
        </div>
        <div className="column">
          <label className="label is-small">Pylint ≥</label>
          <input
            className="input is-small"
            type="number"
            step="0.1"
            value={rules.pylint_min}
            onChange={e => setRules(r => ({ ...r, pylint_min: Number(e.target.value) }))}
          />
        </div>
        <div className="column">
          <label className="label is-small">Ruff ≤</label>
          <input
            className="input is-small"
            type="number"
            step="1"
            value={rules.ruff_max}
            onChange={e => setRules(r => ({ ...r, ruff_max: Number(e.target.value) }))}
          />
        </div>
        <div className="column">
          <label className="label is-small">Bandit high ≤</label>
          <input
            className="input is-small"
            type="number"
            step="1"
            value={rules.bandit_high_max}
            onChange={e => setRules(r => ({ ...r, bandit_high_max: Number(e.target.value) }))}
          />
        </div>
      </div>

      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', fontSize: '0.85rem', marginBottom: '0.75rem' }}>
        <span>Pass rate: <strong style={{ color: passRate > 0.7 ? 'var(--success)' : passRate > 0.4 ? 'var(--py-yellow)' : 'var(--danger)' }}>{(passRate * 100).toFixed(0)}%</strong></span>
        <span>Files evaluated: <strong>{verdicts.length}</strong></span>
        <span>Failing: <strong>{verdicts.length - Math.round(passRate * verdicts.length)}</strong></span>
      </div>

      {failRows.length > 0 && (
        <div style={{ overflowX: 'auto', maxHeight: 260 }}>
          <table className="table is-fullwidth is-narrow" style={{ fontSize: '0.78rem' }}>
            <thead>
              <tr>
                <th>File</th>
                <th>MI</th>
                <th>CC max</th>
                <th>Pylint</th>
                <th>Ruff</th>
                <th>Bandit H</th>
                <th style={{ textAlign: 'center' }}>Checks</th>
              </tr>
            </thead>
            <tbody>
              {failRows.map(({ row, checks, passed, total }, i) => (
                <tr key={i}>
                  <td style={{ maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={row.relative_path}>
                    <GithubSourceLink analysis={analysis} path={row.relative_path} />
                  </td>
                  <td>{row.mi_score?.toFixed?.(1) ?? '—'}</td>
                  <td>{row.cc_max ?? '—'}</td>
                  <td>{row.pylint_score?.toFixed?.(1) ?? '—'}</td>
                  <td>{row.ruff_issues ?? '—'}</td>
                  <td>{row.bandit_high ?? '—'}</td>
                  <td style={{ textAlign: 'center' }}>
                    {checks.map((c, j) => (
                      <span key={j} title={typeof c.value === 'number' ? c.name : `${c.name} (not measured)`} style={{ color: typeof c.value !== 'number' ? 'var(--text-muted)' : c.pass ? 'var(--success)' : 'var(--danger)', marginRight: 2 }}>
                        {c.pass ? <IconCheck size={12} /> : <IconX size={12} />}
                      </span>
                    ))}
                    <span style={{ color: 'var(--text-muted)', marginLeft: 4 }}>{passed}/{total}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
