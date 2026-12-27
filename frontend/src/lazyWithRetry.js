import { lazy } from 'react'

const RELOAD_KEY = 'pymetrics-chunk-reload'

export function isChunkLoadError(error) {
  const message = String(error?.message || error || '')
  return (
    error?.name === 'ChunkLoadError'
    || message.includes('Failed to fetch dynamically imported module')
    || message.includes('error loading dynamically imported module')
    || message.includes('Importing a module script failed')
  )
}

export function reloadOnceForStaleChunk() {
  if (sessionStorage.getItem(RELOAD_KEY) === '1') return false
  sessionStorage.setItem(RELOAD_KEY, '1')
  window.location.reload()
  return true
}

export function clearChunkReloadFlag() {
  sessionStorage.removeItem(RELOAD_KEY)
}

export default function lazyWithRetry(importer) {
  return lazy(async () => {
    try {
      const module = await importer()
      clearChunkReloadFlag()
      return module
    } catch (error) {
      if (isChunkLoadError(error) && reloadOnceForStaleChunk()) {
        return { default: () => null }
      }
      throw error
    }
  })
}
