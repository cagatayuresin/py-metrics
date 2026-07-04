/**
 * Reusable skeleton loading components.
 */

export function SkeletonLine({ width = '100%', height = '1rem' }) {
  return (
    <div
      className="skeleton-pulse"
      style={{ width, height, borderRadius: '4px' }}
    />
  )
}

export function SkeletonCard() {
  return (
    <div className="glass-card" style={{ padding: '1.5rem' }}>
      <SkeletonLine width="60%" height="1.2rem" />
      <div style={{ marginTop: '1rem', display: 'flex', gap: '1rem' }}>
        <SkeletonLine width="30%" />
        <SkeletonLine width="20%" />
        <SkeletonLine width="25%" />
      </div>
      <div style={{ marginTop: '0.75rem' }}>
        <SkeletonLine width="80%" />
      </div>
    </div>
  )
}

export function SkeletonTableRow({ columns = 9 }) {
  return (
    <tr>
      {Array.from({ length: columns }).map((_, i) => (
        <td key={i} style={{ padding: '0.75rem' }}>
          <SkeletonLine width={i === 0 ? '80%' : '60%'} />
        </td>
      ))}
    </tr>
  )
}

export function SkeletonTable({ rows = 5, columns = 9 }) {
  return (
    <>
      {Array.from({ length: rows }).map((_, i) => (
        <SkeletonTableRow key={i} columns={columns} />
      ))}
    </>
  )
}
