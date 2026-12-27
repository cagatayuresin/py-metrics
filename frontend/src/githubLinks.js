function githubRepoBase(repoUrl) {
  const match = String(repoUrl || '').trim().match(
    /^https?:\/\/(?:www\.)?github\.com\/([^/]+)\/([^/#?]+)/i,
  )
  if (!match) return null
  const owner = match[1]
  const repo = match[2].replace(/\.git$/i, '')
  if (!owner || !repo) return null
  return `https://github.com/${owner}/${repo}`
}

function encodePath(relativePath) {
  return String(relativePath || '')
    .split('/')
    .filter(Boolean)
    .map((part) => encodeURIComponent(part))
    .join('/')
}

export function githubSnapshotRef(analysis) {
  return analysis?.commit_hash || analysis?.branch || analysis?.tag || ''
}

export function githubSourceUrl(analysis, { path, startLine, endLine } = {}) {
  const base = githubRepoBase(analysis?.repo_url)
  const ref = githubSnapshotRef(analysis)
  if (!base || !ref) return null

  const encodedRef = String(ref)
    .split('/')
    .filter(Boolean)
    .map((part) => encodeURIComponent(part))
    .join('/')
  const encodedPath = encodePath(path)
  const url = encodedPath
    ? `${base}/blob/${encodedRef}/${encodedPath}`
    : `${base}/tree/${encodedRef}`

  const start = Number(startLine)
  const end = Number(endLine)
  if (encodedPath && Number.isInteger(start) && start > 0) {
    const anchor = Number.isInteger(end) && end > start ? `L${start}-L${end}` : `L${start}`
    return `${url}#${anchor}`
  }
  return url
}

export function githubSourceLabel(analysis, path) {
  const branch = analysis?.branch || analysis?.tag || 'snapshot'
  const commit = analysis?.commit_hash ? analysis.commit_hash.slice(0, 12) : ''
  const where = path ? `${path} on ` : ''
  return commit
    ? `Open ${where}GitHub at ${branch} @ ${commit}`
    : `Open ${where}GitHub at ${branch}`
}
