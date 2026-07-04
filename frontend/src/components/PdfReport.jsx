import { useState } from 'react'
import { IconFileExport, IconLoader } from '@tabler/icons-react'

// Lazy-loads jspdf + html2canvas so they don't bloat the critical bundle.
async function loadLibs() {
  const [{ default: jsPDF }, { default: html2canvas }] = await Promise.all([
    import('jspdf'),
    import('html2canvas'),
  ])
  return { jsPDF, html2canvas }
}

export default function PdfReport({ targetRef, analysis, filename }) {
  const [busy, setBusy] = useState(false)

  const handle = async () => {
    if (!targetRef?.current) return
    setBusy(true)
    try {
      const { jsPDF, html2canvas } = await loadLibs()
      const canvas = await html2canvas(targetRef.current, {
        backgroundColor: '#0d1117',
        scale: 2,
        useCORS: true,
        logging: false,
      })
      const img = canvas.toDataURL('image/png')
      const pdf = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' })
      const pageW = pdf.internal.pageSize.getWidth()
      const pageH = pdf.internal.pageSize.getHeight()

      // Cover
      pdf.setFillColor(13, 17, 23)
      pdf.rect(0, 0, pageW, pageH, 'F')
      pdf.setTextColor(255, 212, 59)
      pdf.setFontSize(22)
      pdf.text('PyMetrics Report', 20, 40)
      pdf.setTextColor(230, 237, 243)
      pdf.setFontSize(14)
      pdf.text(analysis?.repo_name ?? '—', 20, 52)
      pdf.setFontSize(10)
      pdf.setTextColor(139, 148, 158)
      pdf.text(`Branch: ${analysis?.branch ?? '—'}   Commit: ${(analysis?.commit_hash ?? '').slice(0, 8)}`, 20, 62)
      pdf.text(`Files: ${analysis?.total_files ?? 0}   Classes: ${analysis?.total_classes ?? 0}   Functions: ${analysis?.total_functions ?? 0}`, 20, 70)
      pdf.text(`Generated: ${new Date().toISOString()}`, 20, 78)

      // Insights capture on page 2
      pdf.addPage()
      const imgW = pageW - 20
      const imgH = (canvas.height * imgW) / canvas.width
      let y = 10
      if (imgH <= pageH - 20) {
        pdf.addImage(img, 'PNG', 10, y, imgW, imgH)
      } else {
        // Slice the canvas across multiple pages.
        const pageSliceH = ((pageH - 20) * canvas.width) / imgW
        let sy = 0
        while (sy < canvas.height) {
          const sliceCanvas = document.createElement('canvas')
          sliceCanvas.width = canvas.width
          sliceCanvas.height = Math.min(pageSliceH, canvas.height - sy)
          sliceCanvas.getContext('2d').drawImage(canvas, 0, sy, canvas.width, sliceCanvas.height, 0, 0, canvas.width, sliceCanvas.height)
          const sImg = sliceCanvas.toDataURL('image/png')
          const sH = (sliceCanvas.height * imgW) / canvas.width
          pdf.addImage(sImg, 'PNG', 10, 10, imgW, sH)
          sy += pageSliceH
          if (sy < canvas.height) pdf.addPage()
        }
      }

      pdf.save(filename || `pymetrics-${analysis?.repo_name || 'report'}.pdf`)
    } catch (e) {
      console.error('PDF export failed', e)
      alert('PDF export failed. See console for details.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <button type="button" className={`button is-small is-light ${busy ? 'is-loading' : ''}`} onClick={handle} disabled={busy}>
      <span className="icon">{busy ? <IconLoader size={14} /> : <IconFileExport size={14} />}</span>
      <span>Export PDF</span>
    </button>
  )
}
