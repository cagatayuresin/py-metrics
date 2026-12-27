import { Component } from 'react'
import { IconAlertTriangle, IconRefresh } from '@tabler/icons-react'
import { isChunkLoadError, reloadOnceForStaleChunk } from '../lazyWithRetry'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
    if (isChunkLoadError(error)) reloadOnceForStaleChunk()
  }

  handleReset = () => {
    if (isChunkLoadError(this.state.error)) {
      window.location.reload()
      return
    }
    this.setState({ hasError: false, error: null })
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary">
          <IconAlertTriangle size={48} style={{ color: 'var(--danger)', marginBottom: '1rem' }} />
          <h2 className="title is-4">Something went wrong</h2>
          <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem', maxWidth: '400px' }}>
            An unexpected error occurred. Please try again or refresh the page.
          </p>
          <div className="buttons is-centered">
            <button className="button is-primary" onClick={this.handleReset}>
              <span className="icon"><IconRefresh size={16} /></span>
              <span>Try Again</span>
            </button>
            <button className="button is-light" onClick={() => window.location.reload()}>
              Reload Page
            </button>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
