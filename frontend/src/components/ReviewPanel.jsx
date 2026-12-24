import { useEffect, useState } from 'react'
import { saveReview } from '../api.js'

function getPrecautions(score) {
  if (score >= 0.7) {
    return {
      tier: 'Priority Flagged',
      badgeStyle: 'border-amber-500/40 bg-amber-500/15 text-amber-300',
      cardStyle: 'border-amber-500/40 bg-amber-950/25',
      headingStyle: 'text-amber-200',
      steps: [
        'Prioritize for senior radiologist review',
        'Compare with adjacent 3D/DICOM slices & patient clinical history',
        'Measure lesion manually; Grad-CAM heatmap is coarse attention, not a boundary',
      ],
      note: 'Confirm via clinical correlation and standard diagnostic imaging before any medical decision.',
    }
  }
  if (score >= 0.4) {
    return {
      tier: 'Uncertain',
      badgeStyle: 'border-yellow-500/40 bg-yellow-500/15 text-yellow-300',
      cardStyle: 'border-yellow-500/40 bg-yellow-950/20',
      headingStyle: 'text-yellow-200',
      steps: [
        'Inspect carefully with zoom and Grad-CAM opacity slider',
        'Compare with neighboring slices in the scan series',
        'Use Flag for Senior Review if pattern remains unclear',
      ],
      note: 'Moderate model confidence — manual review is required before drawing any conclusion.',
    }
  }
  return {
    tier: 'Not Flagged',
    badgeStyle: 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300',
    cardStyle: 'border-slate-700 bg-slate-900/60',
    headingStyle: 'text-slate-200',
    steps: [
      'Complete routine manual review of this slice',
      'Verify no subtle abnormalities outside the 3 trained tumour patterns',
    ],
    note: 'Not flagged does not rule out abnormality (FN = 3 on unseen test set).',
  }
}

export default function ReviewPanel({ result }) {
  const [text, setText] = useState(result?.summary.text ?? '')
  const [editing, setEditing] = useState(false)
  const [status, setStatus] = useState('Draft, not yet reviewed')

  useEffect(() => {
    setText(result?.summary.text ?? '')
    setEditing(false)
    setStatus('Draft, not yet reviewed')
  }, [result])

  const act = async (action) => {
    try {
      await saveReview({ action, summary: text, slices: result.slices.map((s) => s.name) })
      setStatus(action)
      setEditing(false)
    } catch {
      setStatus('Save failed. Check that the backend is running.')
    }
  }

  // Pick the highest-risk slice from the uploaded batch for the context pills & precautions
  const topSlice = result?.slices?.length
    ? [...result.slices].sort((a, b) => (b.abnormal_prob ?? 0) - (a.abnormal_prob ?? 0))[0]
    : null
  const topScore = topSlice?.abnormal_prob ?? 0
  const info = getPrecautions(topScore)
  const scorePct = `${(topScore * 100).toFixed(1)}%`

  const btn = 'rounded-lg px-3.5 py-2 text-sm font-medium text-white transition hover:opacity-90'

  return (
    <aside className="flex min-h-0 flex-col gap-3 overflow-y-auto border-l border-slate-800 p-3">
      {/* Warning Banner */}
      <div className="rounded-lg border border-amber-500/50 bg-amber-950/30 px-3 py-2 text-center text-xs font-semibold tracking-wide text-amber-300">
        ⚠ HUMAN REVIEW REQUIRED — AI ASSISTS ONLY
      </div>

      {result && (
        <>
          {/* AI Draft Summary Card */}
          <section className="rounded-xl border border-slate-700/80 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-sm font-semibold text-slate-100">✦ AI draft summary</h2>
                <span className="rounded-full border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 text-[11px] font-medium text-sky-300">
                  Structured JSON only
                </span>
              </div>
              <p className="text-xs text-slate-400">
                {result.summary.source}. {status}
              </p>
            </div>

            {/* Quick Context Pills */}
            {topSlice && (
              <div className="mt-2.5 flex flex-wrap gap-2 text-xs">
                <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-slate-200">
                  Slice #{topSlice.slice ?? 1}
                </span>
                <span className={`rounded-full border px-2.5 py-0.5 ${info.badgeStyle}`}>
                  Score: {scorePct}
                </span>
                <span className={`rounded-full border px-2.5 py-0.5 ${info.badgeStyle}`}>
                  Tier: {info.tier}
                </span>
              </div>
            )}

            {/* Summary Text / Editor */}
            <div className="mt-3">
              {editing ? (
                <textarea
                  aria-label="Summary"
                  value={text}
                  onChange={(e) => setText(e.target.value)}
                  rows={8}
                  className="w-full rounded-lg border border-slate-700 bg-slate-800 p-2.5 text-sm text-slate-100 focus:border-sky-500 focus:outline-none"
                />
              ) : (
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{text}</p>
              )}
            </div>
          </section>

          {/* Suggested Next Steps & Precautions Card */}
          <section className={`rounded-xl border p-4 ${info.cardStyle}`}>
            <h3 className={`flex items-center gap-2 text-sm font-semibold ${info.headingStyle}`}>
              ⚠ Suggested Next Steps & Precautions
            </h3>
            <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-200">
              {info.steps.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ul>
            <p className="mt-3 text-xs leading-relaxed text-slate-400">{info.note}</p>
          </section>

          {/* Action Buttons */}
          <div className="flex flex-wrap gap-2">
            <button className={`${btn} bg-emerald-600`} onClick={() => act('Approved')}>
              ✓ Approve
            </button>
            <button
              className={`${btn} bg-blue-600`}
              onClick={() => (editing ? act('Edited') : setEditing(true))}
            >
              {editing ? 'Save edit' : '✎ Edit Summary'}
            </button>
            <button
              className={`${btn} bg-amber-600`}
              onClick={() => act('Flagged for senior review')}
            >
              ⚑ Flag for Senior Review
            </button>
          </div>
        </>
      )}

      {/* Limitations */}
      <section className="mt-1 text-xs text-slate-400">
        <h2 className="mb-1.5 font-semibold text-slate-200">What this tool cannot do</h2>
        <ul className="list-disc space-y-1 pl-4">
          <li>Diagnose, grade, measure or locate a lesion.</li>
          <li>Detect anything outside glioma, meningioma and pituitary tumour patterns, such as stroke or bleeding.</li>
          <li>Read DICOM or a 3D series. Each image is judged on its own.</li>
          <li>Be relied on for other scanners or patient groups. It is not clinically validated.</li>
        </ul>
      </section>
    </aside>
  )
}