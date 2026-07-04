import { useEffect } from 'react'
import {
  IconBook,
  IconBrain,
  IconCode,
  IconGitCommit,
  IconList,
  IconExternalLink,
  IconShieldCheck,
} from '@tabler/icons-react'
import { METRIC_REFERENCE_GROUPS } from '../data/metricReferences'

const GROUP_ICONS = {
  size: IconList,
  complexity: IconBrain,
  halstead: IconBook,
  ck: IconCode,
  process: IconGitCommit,
  'lint-deps': IconShieldCheck,
}

export default function References() {
  useEffect(() => {
    if (!window.location.hash) return
    const id = window.location.hash.slice(1)
    window.requestAnimationFrame(() => {
      document.getElementById(id)?.scrollIntoView({ block: 'center' })
    })
  }, [])

  return (
    <div className="fade-in">
      <div style={{ marginBottom: '2rem' }}>
        <h1 className="title is-3" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <span className="icon has-text-primary" style={{ color: 'var(--py-blue-dark)' }}>
            <IconBook size={28} />
          </span>
          <span>Software Metrics Reference Dictionary</span>
        </h1>
        <p className="subtitle is-6" style={{ color: 'var(--text-secondary)', maxWidth: '880px', marginTop: '0.5rem' }}>
          Every metric in the dashboard links here. Use these notes to understand what the metric measures,
          where it came from, and how to read it without turning a number into a verdict too quickly.
        </p>
      </div>

      <div style={{ display: 'grid', gap: '1.25rem' }}>
        {METRIC_REFERENCE_GROUPS.map((group) => {
          const Icon = GROUP_ICONS[group.id] || IconBook
          return (
            <section key={group.id} className="reference-section">
              <div className="reference-section-header">
                <span className="reference-section-icon"><Icon size={22} /></span>
                <div>
                  <h2 className="title is-5" style={{ marginBottom: '0.25rem' }}>{group.category}</h2>
                  <p>{group.history}</p>
                </div>
              </div>

              <div className="reference-grid">
                {group.metrics.map((metric) => (
                  <article key={metric.id} id={`metric-${metric.id}`} className="reference-card">
                    <div className="reference-card-title">
                      <h3>{metric.name}</h3>
                      <code>{metric.id}</code>
                    </div>
                    <p className="reference-short">{metric.short}</p>
                    <dl>
                      <dt>What it measures</dt>
                      <dd>{metric.definition}</dd>
                      <dt>How to read it</dt>
                      <dd>{metric.interpretation}</dd>
                    </dl>
                    {metric.useCases?.length > 0 && (
                      <div className="reference-usecases">
                        {metric.useCases.map((useCase) => <span key={useCase}>{useCase}</span>)}
                      </div>
                    )}
                    <div className="reference-links">
                      {metric.references.map((ref) => (
                        <a key={`${metric.id}-${ref.url}`} href={ref.url} target="_blank" rel="noopener noreferrer">
                          {ref.label}
                          <IconExternalLink size={13} />
                        </a>
                      ))}
                    </div>
                  </article>
                ))}
              </div>
            </section>
          )
        })}
      </div>
    </div>
  )
}
