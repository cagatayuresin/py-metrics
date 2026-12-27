import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import { isChunkLoadError, reloadOnceForStaleChunk } from './lazyWithRetry'
import 'bulma/css/bulma.min.css'
import './index.css'

window.addEventListener('vite:preloadError', (event) => {
  event.preventDefault()
  reloadOnceForStaleChunk()
})

window.addEventListener('unhandledrejection', (event) => {
  if (isChunkLoadError(event.reason)) {
    event.preventDefault()
    reloadOnceForStaleChunk()
  }
})

const storedTheme = localStorage.getItem('theme')
const initialTheme = storedTheme === 'dark' || storedTheme === 'light'
  ? storedTheme
  : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
document.documentElement.setAttribute('data-theme', initialTheme)

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
