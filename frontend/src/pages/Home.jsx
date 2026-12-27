import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { IconBrandGithub, IconGitBranch, IconTag, IconRocket, IconListDetails, IconFileCode, IconBolt } from '@tabler/icons-react'
import { createAnalysis, createBatchAnalyses } from '../api'
import ProgressLog from '../components/ProgressLog'

const PRESET_REPOS = [
  { name: 'Flask', url: 'https://github.com/pallets/flask' },
  { name: 'Requests', url: 'https://github.com/psf/requests' },
  { name: 'FastAPI', url: 'https://github.com/tiangolo/fastapi' },
  { name: 'Typer', url: 'https://github.com/tiangolo/typer' },
  { name: 'Rich', url: 'https://github.com/Textualize/rich' },
]

export default function Home() {
  const navigate = useNavigate()
  const [tab, setTab] = useState('single') // single or batch
  const [repoUrl, setRepoUrl] = useState('')
  const [batchUrls, setBatchUrls] = useState('')
  const [branch, setBranch] = useState('main')
  const [tag, setTag] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [analysisId, setAnalysisId] = useState(null)

  const handleSingleSubmit = async (e) => {
    e.preventDefault()
    setError(''); setSuccess('')

    if (!repoUrl.trim()) {
      setError('Please enter a GitHub repository URL')
      return
    }
    if (!repoUrl.match(/^https?:\/\/(www\.)?github\.com\/.+\/.+/)) {
      setError('Please enter a valid GitHub URL (e.g., https://github.com/user/repo)')
      return
    }

    setLoading(true)
    try {
      const result = await createAnalysis({
        repo_url: repoUrl.trim(),
        branch: branch.trim() || 'main',
        tag: tag.trim() || null,
      })
      setAnalysisId(result.id)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to start analysis')
    } finally {
      setLoading(false)
    }
  }

  const handleBatchSubmit = async (e) => {
    e.preventDefault()
    setError(''); setSuccess('')
    
    const urls = batchUrls.split('\n').map(u => u.trim()).filter(u => u.length > 0)
    if (urls.length === 0) {
      setError('Please enter at least one repository URL')
      return
    }

    setLoading(true)
    try {
      const result = await createBatchAnalyses({
        repo_urls: urls,
        branch: 'main',
        tag: 'Batch',
      })

      if (result.accepted > 0) {
        setSuccess(`${result.accepted} repositories successfully added to the background queue. Follow them on the Processes page.`)
        setBatchUrls('')
      }
      if (result.rejected > 0) {
        setError(`${result.rejected} repositories were skipped because they were invalid or duplicated.`)
      }
    } catch (err) {
      const detail = err.response?.data?.detail
      setError(
        typeof detail === 'string'
          ? detail
          : detail?.message || err.message || 'Failed to submit batch analysis'
      )
    } finally {
      setLoading(false)
    }
  }

  const handleComplete = (status) => {
    if (status === 'done') {
      setTimeout(() => navigate(`/analysis/${analysisId}`), 2000)
    }
  }

  return (
    <div className="fade-in">
      {/* Hero */}
      <div className="hero-section">
        <div style={{ position: 'relative', zIndex: 1 }}>
          <h1 className="title is-3" style={{ marginBottom: '0.5rem' }}>
            Python Software Metrics Platform
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '1rem', maxWidth: '550px' }}>
            Analyze GitHub repositories, extract 50+ software-metric columns, and generate ML-ready CSV datasets.
          </p>
        </div>
      </div>

      <div className="tabs is-toggle is-fullwidth" style={{ maxWidth: '650px', marginBottom: '1rem' }}>
        <ul>
          <li className={tab === 'single' ? 'is-active' : ''}>
            <button type="button" onClick={() => { setTab('single'); setAnalysisId(null); setError(''); setSuccess('')}}>
              <span className="icon"><IconFileCode size={16} /></span>
              <span>Single Target</span>
            </button>
          </li>
          <li className={tab === 'batch' ? 'is-active' : ''}>
            <button type="button" onClick={() => { setTab('batch'); setAnalysisId(null); setError(''); setSuccess('') }}>
              <span className="icon"><IconListDetails size={16} /></span>
              <span>Batch Queue</span>
            </button>
          </li>
        </ul>
      </div>

      {/* Analysis Form */}
      <div className="glass-card" style={{ maxWidth: '650px' }}>
        <h2 className="title is-5" style={{ marginBottom: '1.25rem' }}>
          <span className="icon-text">
            <span className="icon" style={{ color: 'var(--py-yellow)' }}><IconRocket size={20} /></span>
            <span>{tab === 'single' ? 'Start New Analysis' : 'Start Batch Analysis'}</span>
          </span>
        </h2>

        {tab === 'single' ? (
          <form onSubmit={handleSingleSubmit}>
            <div className="field">
              <label className="label">
                <span className="icon-text">
                  <span className="icon"><IconBrandGithub size={14} /></span>
                  <span>GitHub Repository URL</span>
                </span>
              </label>
              <div className="control">
                <input
                  id="repo-url-input"
                  className="input"
                  type="url"
                  placeholder="https://github.com/user/repo"
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                  disabled={loading || analysisId}
                />
              </div>
              <div style={{ marginTop: '0.5rem', display: 'flex', flexWrap: 'wrap', gap: '0.4rem', alignItems: 'center' }}>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                  <IconBolt size={12} /> Try a preset:
                </span>
                {PRESET_REPOS.map((p) => (
                  <button
                    key={p.url}
                    type="button"
                    className="button is-small is-light"
                    onClick={() => setRepoUrl(p.url)}
                    disabled={loading || analysisId}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>

            <div className="columns is-mobile">
              <div className="column">
                <div className="field">
                  <label className="label">
                    <span className="icon-text">
                      <span className="icon"><IconGitBranch size={14} /></span>
                      <span>Branch</span>
                    </span>
                  </label>
                  <div className="control">
                    <input
                      id="branch-input"
                      className="input"
                      type="text"
                      placeholder="main"
                      value={branch}
                      onChange={(e) => setBranch(e.target.value)}
                      disabled={loading || analysisId}
                    />
                  </div>
                </div>
              </div>
              <div className="column">
                <div className="field">
                  <label className="label">
                    <span className="icon-text">
                      <span className="icon"><IconTag size={14} /></span>
                      <span>Analysis Tag (Optional)</span>
                    </span>
                  </label>
                  <div className="control">
                    <input
                      id="tag-input"
                      className="input"
                      type="text"
                      placeholder="v1.0"
                      value={tag}
                      onChange={(e) => setTag(e.target.value)}
                      disabled={loading || analysisId}
                    />
                  </div>
                </div>
              </div>
            </div>

            {error && <div className="notification" style={{ background: 'rgba(248,81,73,0.1)', border: '1px solid rgba(248,81,73,0.3)', color: 'var(--danger)' }}>{error}</div>}

            {!analysisId && (
              <button id="analyze-button" type="submit" className={`button is-primary ${loading ? 'is-loading' : ''}`} disabled={loading} style={{ width: '100%' }}>
                <span className="icon"><IconRocket size={18} /></span>
                <span>Start Analysis</span>
              </button>
            )}
          </form>
        ) : (
          <form onSubmit={handleBatchSubmit}>
            <div className="field">
              <label className="label">
                <span className="icon-text">
                  <span className="icon"><IconBrandGithub size={14} /></span>
                  <span>Multiple Repository URLs (Line by Line)</span>
                </span>
              </label>
              <div className="control">
                <textarea
                  className="textarea"
                  placeholder="https://github.com/pallets/flask&#10;https://github.com/psf/requests&#10;https://github.com/theskumar/python-dotenv"
                  rows={6}
                  value={batchUrls}
                  onChange={(e) => setBatchUrls(e.target.value)}
                  disabled={loading}
                />
              </div>
              <p className="help">Default branch 'main' will be used for all.</p>
            </div>

            {error && <div className="notification" style={{ background: 'rgba(248,81,73,0.1)', border: '1px solid rgba(248,81,73,0.3)', color: 'var(--danger)' }}>{error}</div>}
            {success && <div className="notification" style={{ background: 'rgba(46,160,67,0.1)', border: '1px solid rgba(46,160,67,0.3)', color: 'var(--success)' }}>{success}</div>}

            <button type="submit" className={`button is-primary ${loading ? 'is-loading' : ''}`} disabled={loading} style={{ width: '100%' }}>
              <span className="icon"><IconListDetails size={18} /></span>
              <span>Submit Batch Queue</span>
            </button>
          </form>
        )}
      </div>

      {analysisId && (
        <ProgressLog analysisId={analysisId} onComplete={handleComplete} />
      )}
    </div>
  )
}
