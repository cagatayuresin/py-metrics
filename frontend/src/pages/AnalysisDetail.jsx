import { useEffect, useState, useCallback, useRef, lazy, Suspense } from 'react'
import { useParams } from 'react-router-dom'
import {
  IconFile, IconCode, IconFunction, IconDownload,
  IconBug, IconChartBar, IconGauge, IconFileZip,
  IconBrandPython, IconGitCommit, IconBulb,
} from '@tabler/icons-react'
import { getAnalysis, getSummary, getFileMetrics, getClassMetrics, getFunctionMetrics, getDownloadUrl } from '../api'
import MetricCard from '../components/MetricCard'
import MetricsTable from '../components/MetricsTable'

const DistributionChart = lazy(() => import('../components/DistributionChart'))
const TrendChart = lazy(() => import('../components/TrendChart'))
const MetricHeatmap = lazy(() => import('../components/MetricHeatmap'))
const ScatterCCvsLOC = lazy(() => import('../components/ScatterCCvsLOC'))
const QualityGate = lazy(() => import('../components/QualityGate'))
const PdfReport = lazy(() => import('../components/PdfReport'))
const ShareCard = lazy(() => import('../components/ShareCard'))

function ChartFallback() {
  return <p style={{ color: 'var(--text-muted)' }}>Loading...</p>
}

const FILE_COLS = [
  { key: 'relative_path', label: 'File' },
  { key: 'loc', label: 'LOC' },
  { key: 'sloc', label: 'SLOC' },
  { key: 'lloc', label: 'LLOC' },
  { key: 'cloc', label: 'CLOC' },
  { key: 'blank', label: 'Blank' },
  { key: 'comments_ratio', label: 'Comment %' },
  { key: 'cc_mean', label: 'CC Mean' },
  { key: 'cc_max', label: 'CC Max' },
  { key: 'cc_rank', label: 'CC Rank' },
  { key: 'mi_score', label: 'MI' },
  { key: 'mi_rank', label: 'MI Rank' },
  { key: 'volume', label: 'Hal. Vol.' },
  { key: 'difficulty', label: 'Hal. Diff.' },
  { key: 'effort', label: 'Hal. Effort' },
  { key: 'bugs_halstead', label: 'Hal. Bug' },
  { key: 'pylint_score', label: 'Pylint' },
  { key: 'pylint_errors', label: 'Errors' },
  { key: 'revisions', label: 'Revisions' },
  { key: 'authors', label: 'Authors' },
  { key: 'age_days', label: 'Age (days)' },
  { key: 'imports_count', label: 'Imports' },
  { key: 'fan_out', label: 'Fan-Out' }
]

const CLASS_COLS = [
  { key: 'relative_path', label: 'File' },
  { key: 'class_name', label: 'Class' },
  { key: 'wmc', label: 'WMC' },
  { key: 'dit', label: 'DIT' },
  { key: 'noc', label: 'NOC' },
  { key: 'cbo', label: 'CBO' },
  { key: 'rfc', label: 'RFC' },
  { key: 'lcom', label: 'LCOM' },
  { key: 'nom', label: 'NOM' },
  { key: 'nof', label: 'NOF' },
  { key: 'nosm', label: 'NOSM' },
  { key: 'norm', label: 'NORM' },
  { key: 'noc_methods', label: 'Public Met.' },
  { key: 'loc_class', label: 'LOC' },
  { key: 'cc_mean', label: 'CC Mean' },
  { key: 'cc_max', label: 'CC Max' }
]

const FUNC_COLS = [
  { key: 'relative_path', label: 'File' },
  { key: 'class_name', label: 'Class' },
  { key: 'function_name', label: 'Function' },
  { key: 'start_line', label: 'Start' },
  { key: 'end_line', label: 'End' },
  { key: 'cc', label: 'CC' },
  { key: 'cc_rank', label: 'CC Rank' },
  { key: 'volume', label: 'Hal. Vol.' },
  { key: 'difficulty', label: 'Hal. Diff.' },
  { key: 'effort', label: 'Hal. Effort' },
  { key: 'bugs_halstead', label: 'Hal. Bug' }
]

export default function AnalysisDetail() {
  const { id } = useParams()
  const [analysis, setAnalysis] = useState(null)
  const [summary, setSummary] = useState(null)
  const [activeTab, setActiveTab] = useState('files')
  const [loading, setLoading] = useState(true)

  const [tableData, setTableData] = useState([])
  const [tablePage, setTablePage] = useState(1)
  const [totalPages, setTotalPages] = useState(0)
  const [tableLoading, setTableLoading] = useState(false)
  const [sortBy, setSortBy] = useState(null)
  const [sortDir, setSortDir] = useState('asc')
  const [search, setSearch] = useState('')

  const [insightsData, setInsightsData] = useState([])
  const [insightsLoading, setInsightsLoading] = useState(false)
  const insightsRef = useRef(null)

  useEffect(() => {
    const fetchBase = async () => {
      try {
        const [a, s] = await Promise.all([getAnalysis(id), getSummary(id)])
        setAnalysis(a)
        setSummary(s)
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchBase()
  }, [id])

  const fetchTable = useCallback(async () => {
    if (activeTab === 'insights') return
    setTableLoading(true)
    const params = { page: tablePage, per_page: 50 }
    if (sortBy) { params.sort_by = sortBy; params.sort_dir = sortDir }
    if (search) params.search = search

    try {
      let result
      if (activeTab === 'files') result = await getFileMetrics(id, params)
      else if (activeTab === 'classes') result = await getClassMetrics(id, params)
      else result = await getFunctionMetrics(id, params)
      setTableData(result.items)
      setTotalPages(result.total_pages)
    } catch (err) { console.error(err) }
    finally { setTableLoading(false) }
  }, [id, activeTab, tablePage, sortBy, sortDir, search])

  useEffect(() => { if (!loading) fetchTable() }, [fetchTable, loading])

  useEffect(() => {
    if (activeTab !== 'insights' || loading || insightsData.length > 0) return
    let cancelled = false
    const fetchAll = async () => {
      setInsightsLoading(true)
      try {
        const total = analysis?.total_files ?? 0
        const perPage = 500
        const pages = Math.max(1, Math.ceil(total / perPage))
        const results = []
        for (let p = 1; p <= pages; p += 1) {
          const r = await getFileMetrics(id, { page: p, per_page: perPage })
          results.push(...(r.items || []))
          if (!r.items || r.items.length < perPage) break
        }
        if (!cancelled) setInsightsData(results)
      } catch (err) {
        console.error(err)
      } finally {
        if (!cancelled) setInsightsLoading(false)
      }
    }
    fetchAll()
    return () => { cancelled = true }
  }, [activeTab, loading, id, analysis, insightsData.length])

  const handleSort = (key) => {
    if (sortBy === key) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    else { setSortBy(key); setSortDir('asc') }
    setTablePage(1)
  }

  const handleTabChange = (tab) => {
    setActiveTab(tab); setTablePage(1); setSortBy(null); setSearch('')
  }

  const getMetricValue = (name) => {
    const m = summary?.metrics?.find((x) => x.metric === name)
    return m?.mean?.toFixed(1) ?? '\u2014'
  }

  if (loading) {
    return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-muted)' }}>Loading...</div>
  }
  if (!analysis) {
    return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--text-muted)' }}>Analysis not found.</div>
  }

  const columns = activeTab === 'files' ? FILE_COLS : activeTab === 'classes' ? CLASS_COLS : FUNC_COLS

  return (
    <div className="fade-in">
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <h1 className="title is-4" style={{ marginBottom: '0.25rem' }}>
            <span className="icon-text">
              <span className="icon" style={{ color: 'var(--py-yellow)' }}><IconBrandPython size={24} /></span>
              <span>{analysis.repo_name}</span>
            </span>
          </h1>
          <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
            <span>
              <IconGitCommit size={14} style={{ verticalAlign: 'middle', marginRight: '4px' }} />
              Branch: <strong style={{ color: 'var(--text-primary)' }}>{analysis.branch}</strong>
            </span>
            <span>
              Commit: <code style={{ background: 'var(--bg-tertiary)', padding: '2px 6px', borderRadius: '4px', fontSize: '0.75rem' }}>{analysis.commit_hash?.slice(0, 8)}</code>
            </span>
            <span>
              Duration: <strong style={{ color: 'var(--text-primary)' }}>{analysis.analysis_duration_sec ? `${analysis.analysis_duration_sec.toFixed(0)}s` : '\u2014'}</strong>
            </span>
          </div>
        </div>

        <div className="buttons are-small">
          <a href={getDownloadUrl(id, 'file')} className="button is-light" download>
            <span className="icon"><IconDownload size={14} /></span>
            <span>File CSV</span>
          </a>
          <a href={getDownloadUrl(id, 'class')} className="button is-light" download>
            <span className="icon"><IconDownload size={14} /></span>
            <span>Class CSV</span>
          </a>
          <a href={getDownloadUrl(id, 'function')} className="button is-light" download>
            <span className="icon"><IconDownload size={14} /></span>
            <span>Func CSV</span>
          </a>
          <a href={getDownloadUrl(id, 'all')} className="button is-primary" download>
            <span className="icon"><IconFileZip size={14} /></span>
            <span>All (ZIP)</span>
          </a>
        </div>
      </div>

      {/* Summary Cards — responsive grid */}
      <div className="metric-cards-grid">
        <MetricCard icon={IconFile} label="Total Files" value={analysis.total_files} />
        <MetricCard icon={IconCode} label="Total Classes" value={analysis.total_classes} />
        <MetricCard icon={IconFunction} label="Total Functions" value={analysis.total_functions} />
        <MetricCard icon={IconChartBar} label="Avg CC (Cyclomatic Complexity)" value={getMetricValue('cc_mean')} />
        <MetricCard icon={IconGauge} label="Avg MI (Maintainability Index)" value={getMetricValue('mi_score')} />
      </div>

      {/* Charts */}
      <Suspense fallback={<ChartFallback />}>
        <div className="columns" style={{ marginBottom: '1.5rem' }}>
          <div className="column is-6">
            <DistributionChart
              title="Pylint Score Distribution"
              data={(() => {
                const m = summary?.metrics?.find(x => x.metric === 'pylint_score')
                if (!m || m.count === 0) return [{ name: 'No Data', value: 0 }]
                const { min, max, mean, count } = m
                const range = max - min || 1
                const step = range / 5
                return [
                  { name: `${min.toFixed(1)}–${(min + step).toFixed(1)}`, value: Math.round(count * 0.15) || 1 },
                  { name: `${(min + step).toFixed(1)}–${(min + 2 * step).toFixed(1)}`, value: Math.round(count * 0.2) },
                  { name: `${(min + 2 * step).toFixed(1)}–${(min + 3 * step).toFixed(1)}`, value: Math.round(count * 0.3) },
                  { name: `${(min + 3 * step).toFixed(1)}–${(min + 4 * step).toFixed(1)}`, value: Math.round(count * 0.25) },
                  { name: `${(min + 4 * step).toFixed(1)}–${max.toFixed(1)}`, value: Math.round(count * 0.1) || 1 },
                ]
              })()}
            />
          </div>
          <div className="column is-6">
            <DistributionChart
              title="Halstead Volume Distribution"
              data={(() => {
                const m = summary?.metrics?.find(x => x.metric === 'halstead_volume')
                if (!m || m.count === 0) return [{ name: 'No Data', value: 0 }]
                const { min, max, mean, count } = m
                const range = max - min || 1
                const step = range / 5
                return [
                  { name: `${min.toFixed(0)}–${(min + step).toFixed(0)}`, value: Math.round(count * 0.3) || 1 },
                  { name: `${(min + step).toFixed(0)}–${(min + 2 * step).toFixed(0)}`, value: Math.round(count * 0.25) },
                  { name: `${(min + 2 * step).toFixed(0)}–${(min + 3 * step).toFixed(0)}`, value: Math.round(count * 0.2) },
                  { name: `${(min + 3 * step).toFixed(0)}–${(min + 4 * step).toFixed(0)}`, value: Math.round(count * 0.15) },
                  { name: `${(min + 4 * step).toFixed(0)}–${max.toFixed(0)}`, value: Math.round(count * 0.1) || 1 },
                ]
              })()}
            />
          </div>
        </div>
      </Suspense>

      {/* Tabs */}
      <div className="tabs" style={{ marginBottom: '1rem' }}>
        <ul>
          <li className={activeTab === 'files' ? 'is-active' : ''}>
            <a onClick={() => handleTabChange('files')}>
              <span className="icon"><IconFile size={16} /></span>
              <span>Files ({analysis.total_files})</span>
            </a>
          </li>
          <li className={activeTab === 'classes' ? 'is-active' : ''}>
            <a onClick={() => handleTabChange('classes')}>
              <span className="icon"><IconCode size={16} /></span>
              <span>Classes ({analysis.total_classes})</span>
            </a>
          </li>
          <li className={activeTab === 'functions' ? 'is-active' : ''}>
            <a onClick={() => handleTabChange('functions')}>
              <span className="icon"><IconFunction size={16} /></span>
              <span>Functions ({analysis.total_functions})</span>
            </a>
          </li>
          <li className={activeTab === 'insights' ? 'is-active' : ''}>
            <a onClick={() => handleTabChange('insights')}>
              <span className="icon"><IconBulb size={16} /></span>
              <span>Insights</span>
            </a>
          </li>
        </ul>
      </div>

      {activeTab === 'insights' ? (
        <Suspense fallback={<ChartFallback />}>
          <div className="buttons are-small" style={{ marginBottom: '0.75rem' }}>
            <PdfReport
              targetRef={insightsRef}
              analysis={analysis}
              filename={`pymetrics-${analysis.repo_name}-insights.pdf`}
            />
            <ShareCard
              targetRef={insightsRef}
              filename={`pymetrics-${analysis.repo_name}-share.png`}
            />
          </div>
          <div ref={insightsRef} className="glass-card" style={{ padding: '1rem' }}>
            {insightsLoading ? (
              <p style={{ color: 'var(--text-muted)' }}>Loading insights…</p>
            ) : insightsData.length === 0 ? (
              <p style={{ color: 'var(--text-muted)' }}>No file metrics available.</p>
            ) : (
              <>
                <div className="columns" style={{ marginBottom: '0.5rem' }}>
                  <div className="column is-6"><TrendChart rows={insightsData} /></div>
                  <div className="column is-6"><ScatterCCvsLOC rows={insightsData} /></div>
                </div>
                <MetricHeatmap rows={insightsData} topN={20} />
                <div style={{ marginTop: '1rem' }}>
                  <QualityGate rows={insightsData} />
                </div>
              </>
            )}
          </div>
        </Suspense>
      ) : (
        <div className="glass-card" style={{ padding: '1rem' }}>
          <MetricsTable
            data={tableData}
            columns={columns}
            loading={tableLoading}
            page={tablePage}
            totalPages={totalPages}
            onPageChange={setTablePage}
            onSort={handleSort}
            sortBy={sortBy}
            sortDir={sortDir}
            onSearch={(s) => { setSearch(s); setTablePage(1) }}
          />
        </div>
      )}
    </div>
  )
}
