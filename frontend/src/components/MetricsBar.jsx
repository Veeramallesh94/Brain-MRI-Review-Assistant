import { useState } from 'react'

export default function MetricsBar({ m }) {
  const [open, setOpen] = useState(false)

  if (!m) {
    return (
      <footer className="border-t border-slate-800 bg-[#0B1120] px-4 py-2.5 text-xs text-slate-400">
        No test results yet. Run <code className="text-cyan-300">eval/evaluate_flags.py</code>, then reload.
      </footer>
    )
  }

  const b = m.binary

  const renderEvaluationContent = () => (
    <div className="space-y-6">
      {/* KPI Summary Cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-slate-400">Test Slices</div>
          <div className="mt-1 font-mono text-lg font-bold text-white">{m.test_slices}</div>
        </div>
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-emerald-300">TP</div>
          <div className="mt-1 font-mono text-lg font-bold text-emerald-200">{b.tp}</div>
        </div>
        <div className="rounded-xl border border-amber-500/20 bg-amber-500/10 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-amber-300">FP</div>
          <div className="mt-1 font-mono text-lg font-bold text-amber-200">{b.fp}</div>
        </div>
        <div className="rounded-xl border border-rose-500/20 bg-rose-500/10 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-rose-300">FN</div>
          <div className="mt-1 font-mono text-lg font-bold text-rose-200">{b.fn}</div>
        </div>
        <div className="rounded-xl border border-slate-700 bg-slate-800/60 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-slate-300">TN</div>
          <div className="mt-1 font-mono text-lg font-bold text-white">{b.tn}</div>
        </div>
        <div className="rounded-xl border border-cyan-500/20 bg-cyan-500/10 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-cyan-300">Precision</div>
          <div className="mt-1 font-mono text-lg font-bold text-cyan-200">{(b.precision * 100).toFixed(1)}%</div>
        </div>
        <div className="rounded-xl border border-cyan-500/20 bg-cyan-500/10 p-3 text-center">
          <div className="text-[11px] uppercase tracking-wider text-cyan-300">Recall</div>
          <div className="mt-1 font-mono text-lg font-bold text-cyan-200">{(b.recall * 100).toFixed(1)}%</div>
        </div>
      </div>

      {/* Color-coded Confusion Matrix */}
      <div>
        <h3 className="mb-2.5 text-sm font-semibold text-white">Confusion Matrix (Unseen Test Set)</h3>
        <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/50">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-800 bg-slate-900 text-xs uppercase tracking-wide text-slate-400">
                <th className="px-4 py-3 text-left font-medium">True \ Predicted</th>
                {m.classes.map((c) => (
                  <th key={c} className="px-4 py-3 text-center font-medium">{c}</th>
                ))}
                <th className="px-4 py-3 text-center font-medium text-cyan-300">Recall</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {m.classes.map((c, i) => (
                <tr key={c} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3 text-left font-medium text-slate-200">{c}</td>
                  {m.confusion_matrix[i].map((n, j) => {
                    const isDiag = i === j
                    const isErr = !isDiag && n > 0
                    return (
                      <td
                        key={j}
                        className={`px-4 py-3 text-center font-mono font-semibold ${
                          isDiag
                            ? 'bg-emerald-500/15 text-emerald-300'
                            : isErr
                            ? 'bg-rose-500/15 text-rose-300'
                            : 'text-slate-500'
                        }`}
                      >
                        {n}
                      </td>
                    )
                  })}
                  <td className="px-4 py-3 text-center font-mono font-semibold text-cyan-300">
                    {(m.per_class[c].recall * 100).toFixed(1)}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Failure Cases Cards */}
      <div>
        <h3 className="mb-2.5 text-sm font-semibold text-white">Failure Cases</h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {m.failures.map((f) => (
            <figure
              key={f.kind}
              className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/70 shadow-lg"
            >
              <div className="flex items-center justify-between border-b border-slate-800 bg-slate-900 px-3 py-2 text-xs">
                <span className="font-semibold text-rose-300">{f.kind}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-slate-200">
                  Score {(f.abnormal_prob * 100).toFixed(1)}%
                </span>
              </div>
              <div className="flex h-52 items-center justify-center bg-black p-2">
                <img src={f.image} alt={f.kind} className="max-h-full max-w-full rounded object-contain" />
              </div>
              <figcaption className="space-y-1 p-3 text-xs text-slate-300">
                <p>
                  Labelled: <span className="font-semibold text-white">{f.label}</span>
                </p>
                <p className="text-[11px] text-slate-400">
                  This is why every slice needs human review.
                </p>
              </figcaption>
            </figure>
          ))}
          {!m.failures.length && (
            <p className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
              No errors in this test run. That can signal leakage or dataset shortcuts, so check before trusting it.
            </p>
          )}
        </div>
      </div>
    </div>
  )

  return (
    <>
      {/* Full-Screen Modal Popup */}
      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          onClick={() => setOpen(false)}
        >
          <div
            className="flex max-h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-2xl border border-slate-700 bg-[#0B1120] shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-800 px-5 py-3.5">
              <div>
                <h2 className="text-base font-semibold text-white">Model Evaluation & Failure Analysis</h2>
                <p className="text-xs text-slate-400">Unseen test results ({m.test_slices} MRI slices)</p>
              </div>
              <button
                onClick={() => setOpen(false)}
                className="rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700"
              >
                Close ✕
              </button>
            </div>
            <div className="overflow-y-auto p-5">{renderEvaluationContent()}</div>
          </div>
        </div>
      )}

      {/* Compact Footer Strip */}
      <footer className="flex flex-wrap items-center gap-3 border-t border-slate-800/80 bg-[#0B1120]/90 px-4 py-2 text-xs text-slate-300">
        <span className="font-medium text-white">Unseen test: {m.test_slices} slices</span>
        <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-mono text-emerald-300">TP {b.tp}</span>
        <span className="rounded bg-amber-500/15 px-2 py-0.5 font-mono text-amber-300">FP {b.fp}</span>
        <span className="rounded bg-rose-500/15 px-2 py-0.5 font-mono text-rose-300">FN {b.fn}</span>
        <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-slate-300">TN {b.tn}</span>
        <span className="text-cyan-300">
          Precision <strong className="font-mono">{(b.precision * 100).toFixed(1)}%</strong>
        </span>
        <span className="text-cyan-300">
          Recall <strong className="font-mono">{(b.recall * 100).toFixed(1)}%</strong>
        </span>
        <button
          onClick={() => setOpen(true)}
          className="ml-auto rounded-lg border border-cyan-500/30 bg-cyan-500/15 px-3 py-1 font-medium text-cyan-300 transition hover:bg-cyan-500/25"
        >
          View Evaluation & Failure Cases →
        </button>
      </footer>
    </>
  )
}