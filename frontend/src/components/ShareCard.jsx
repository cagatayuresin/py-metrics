import { useState } from 'react'
import { IconPhoto } from '@tabler/icons-react'

async function loadHtml2Canvas() {
  const mod = await import('html2canvas')
  return mod.default
}

export default function ShareCard({ targetRef, filename }) {
  const [busy, setBusy] = useState(false)
  const handle = async () => {
    if (!targetRef?.current) return
    setBusy(true)
    try {
      const html2canvas = await loadHtml2Canvas()
      const canvas = await html2canvas(targetRef.current, {
        backgroundColor: '#0d1117',
        scale: 2,
        useCORS: true,
        logging: false,
      })
      const url = canvas.toDataURL('image/png')
      const a = document.createElement('a')
      a.href = url
      a.download = filename || 'pymetrics-share.png'
      a.click()
    } catch (e) {
      console.error('Share card export failed', e)
      alert('PNG export failed. See console for details.')
    } finally {
      setBusy(false)
    }
  }
  return (
    <button type="button" className={`button is-small is-light ${busy ? 'is-loading' : ''}`} onClick={handle} disabled={busy}>
      <span className="icon"><IconPhoto size={14} /></span>
      <span>Share PNG</span>
    </button>
  )
}
