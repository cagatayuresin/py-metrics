import { useState, useMemo } from 'react'
import { IconSortAscending, IconSortDescending, IconSearch, IconEye, IconInfoCircle } from '@tabler/icons-react'
import { getMetricReference, metricReferenceHref } from '../data/metricReferences'

export default function MetricsTable({ data, columns, loading, page, totalPages, onPageChange, onSort, sortBy, sortDir, onSearch }) {
  const [searchText, setSearchText] = useState('')
  const [hiddenCols, setHiddenCols] = useState(new Set())
  const [showColMenu, setShowColMenu] = useState(false)

  const visibleColumns = useMemo(
    () => columns.filter((c) => !hiddenCols.has(c.key)),
    [columns, hiddenCols]
  )

  const toggleColumn = (key) => {
    setHiddenCols((prev) => {
      const next = new Set(prev)
      if (next.has(key)) {
        next.delete(key)
      } else {
        next.add(key)
      }
      return next
    })
  }

  const handleSearch = (e) => {
    e.preventDefault()
    onSearch?.(searchText)
  }

  return (
    <div>
      {/* Toolbar */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1rem', flexWrap: 'wrap' }}>
        <form onSubmit={handleSearch} style={{ flex: 1, minWidth: '200px' }}>
          <div className="field has-addons">
            <div className="control has-icons-left is-expanded">
              <input
                className="input is-small"
                type="text"
                placeholder="Search files or classes..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
              />
              <span className="icon is-left">
                <IconSearch size={16} />
              </span>
            </div>
            <div className="control">
              <button type="submit" className="button is-small is-primary">Search</button>
            </div>
          </div>
        </form>

        <div style={{ position: 'relative' }}>
          <button
            className="button is-small is-light"
            onClick={() => setShowColMenu(!showColMenu)}
          >
            <span className="icon"><IconEye size={16} /></span>
            <span>Columns</span>
          </button>

          {showColMenu && (
            <div className="col-toggle-menu">
              {columns.map((col) => (
                <label
                  key={col.key}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.5rem',
                    padding: '4px 0',
                    fontSize: '0.8rem',
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                  }}
                >
                  <input
                    type="checkbox"
                    checked={!hiddenCols.has(col.key)}
                    onChange={() => toggleColumn(col.key)}
                  />
                  {col.label}
                </label>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Table */}
      <div style={{ overflowX: 'auto' }}>
        <table className="table is-fullwidth is-hoverable is-narrow">
          <thead>
            <tr>
              {visibleColumns.map((col) => (
                <th
                  key={col.key}
                  style={{ whiteSpace: 'nowrap', userSelect: 'none' }}
                >
                  <span className="metric-table-heading">
                    <button type="button" className="table-sort-button" onClick={() => onSort?.(col.key)}>
                      <span>{col.label}</span>
                      {sortBy === col.key && (
                        sortDir === 'asc'
                          ? <IconSortAscending size={14} />
                          : <IconSortDescending size={14} />
                      )}
                    </button>
                    {(() => {
                      const info = getMetricReference(col.key) || getMetricReference(col.label)
                      return info ? (
                        <a
                          href={metricReferenceHref(info)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="metric-info-link metric-info-popover"
                          data-tooltip={info.short}
                          aria-label={`Open ${info.name} reference`}
                        >
                          <IconInfoCircle size={14} />
                        </a>
                      ) : null
                    })()}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={visibleColumns.length} style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
                  Loading...
                </td>
              </tr>
            ) : data.length === 0 ? (
              <tr>
                <td colSpan={visibleColumns.length} style={{ textAlign: 'center', padding: '3rem', color: 'var(--text-muted)' }}>
                  No data found
                </td>
              </tr>
            ) : (
              data.map((row, idx) => (
                <tr key={row.id || idx}>
                  {visibleColumns.map((col) => (
                    <td key={col.key} style={{ whiteSpace: 'nowrap', fontSize: '0.85rem' }}>
                      {col.render ? col.render(row[col.key], row) : formatValue(row[col.key])}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <nav className="pagination is-small" style={{ marginTop: '1rem' }}>
          <button
            className="pagination-previous"
            disabled={page <= 1}
            onClick={() => onPageChange?.(page - 1)}
          >
            Previous
          </button>
          <button
            className="pagination-next"
            disabled={page >= totalPages}
            onClick={() => onPageChange?.(page + 1)}
          >
            Next
          </button>
          <ul className="pagination-list">
            {[...Array(Math.min(totalPages, 7))].map((_, i) => {
              let pageNum
              if (totalPages <= 7) {
                pageNum = i + 1
              } else if (page <= 4) {
                pageNum = i + 1
              } else if (page > totalPages - 4) {
                pageNum = totalPages - 6 + i
              } else {
                pageNum = page - 3 + i
              }
              return (
                <li key={pageNum}>
                  <button
                    className={`pagination-link ${page === pageNum ? 'is-current' : ''}`}
                    onClick={() => onPageChange?.(pageNum)}
                  >
                    {pageNum}
                  </button>
                </li>
              )
            })}
          </ul>
        </nav>
      )}
    </div>
  )
}

function formatValue(val) {
  if (val === null || val === undefined || val === '') return '—'
  if (typeof val === 'number') {
    if (Number.isInteger(val)) return val.toLocaleString('en-US')
    return val.toFixed(2)
  }
  return String(val)
}
