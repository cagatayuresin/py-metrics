import { IconInfoCircle } from '@tabler/icons-react'
import { getMetricReference, metricReferenceHref } from '../data/metricReferences'

export default function MetricCard({ icon: Icon, label, value }) {
  const info = getMetricReference(label)

  return (
    <div className="metric-card" style={{ position: 'relative' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div style={{ minWidth: 0, flex: 1 }}>
          <div className="metric-value">{value ?? '\u2014'}</div>
          
          <div className="metric-label" style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
            {label}
            {info && (
              <a
                href={metricReferenceHref(info)}
                target="_blank"
                rel="noopener noreferrer"
                title={info.short}
                className="metric-info-link"
              >
                <IconInfoCircle size={14} />
              </a>
            )}
          </div>
        </div>
        
        {Icon && (
          <div className="metric-icon">
            <Icon size={20} stroke={1.5} />
          </div>
        )}
      </div>
    </div>
  )
}
