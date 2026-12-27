import { githubSourceLabel, githubSourceUrl } from '../githubLinks'

export default function GithubSourceLink({ analysis, path, startLine, endLine, children }) {
  const href = githubSourceUrl(analysis, { path, startLine, endLine })
  const label = children ?? path ?? analysis?.repo_name ?? 'GitHub'
  if (!href) return label

  return (
    <a
      className="source-link"
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      title={githubSourceLabel(analysis, path)}
      onClick={(event) => event.stopPropagation()}
    >
      {label}
    </a>
  )
}
