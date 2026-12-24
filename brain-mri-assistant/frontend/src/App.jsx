import { useEffect, useState } from 'react'
import { analyze, getMetrics } from './api.js'
import SliceList from './components/SliceList.jsx'
import Viewer from './components/Viewer.jsx'
import ReviewPanel from './components/ReviewPanel.jsx'
import MetricsBar from './components/MetricsBar.jsx'

export default function App() {
  const [result, setResult] = useState(null)
  const [selected, setSelected] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [metrics, setMetrics] = useState(null)
  const [run, setRun] = useState(0)
  const [activeTab, setActiveTab] = useState('workspace')

  useEffect(() => { getMetrics().then(setMetrics).catch(() => {}) }, [])

  const upload = async (e) => {
    const files = [...e.target.files]
    e.target.value = ''
    if (!files.length) return
    setBusy(true); setError(''); setResult(null); setActiveTab('workspace')
    try {
      const data = await analyze(files)
      setResult(data); setRun((n) => n + 1)
      setSelected([...data.slices].sort((a, b) => b.abnormal_prob - a.abnormal_prob)[0].slice)
    } catch (err) {
      setError(err.response?.data?.detail ?? 'Cannot reach the backend on port 8000.')
    } finally { setBusy(false) }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#070B14] text-slate-100 lg:h-screen">
      {/* Top Clinical Workstation Header */}
      <header className="flex flex-wrap items-center gap-3 border-b border-slate-800/80 bg-[#0B1120]/90 px-4 py-2.5 backdrop-blur">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
            <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M12 2a7 7 0 0 0-7 7c0 2.5 1.3 4.7 3.2 6l.8 4h6l.8-4A7 7 0 0 0 12 2Z" />
              <path d="M9 22h6" />
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-white">Brain MRI Review Assistant</h1>
            <p className="text-[11px] text-slate-400">AI-assisted triage workstation</p>
          </div>
        </div>

        {/* Workspace / Evaluation Switch */}
        <nav className="ml-2 flex items-center rounded-lg border border-slate-800 bg-slate-900/80 p-0.5 text-xs">
          <button
            onClick={() => setActiveTab('workspace')}
            className={`rounded-md px-3 py-1 font-medium transition ${
              activeTab === 'workspace'
                ? 'bg-cyan-500/20 text-cyan-300 shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Workspace
          </button>
          <button
            onClick={() => setActiveTab('evaluation')}
            className={`rounded-md px-3 py-1 font-medium transition ${
              activeTab === 'evaluation'
                ? 'bg-cyan-500/20 text-cyan-300 shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Model Evaluation
          </button>
        </nav>

        <label
          className={`ml-1 cursor-pointer rounded-lg px-4 py-1.5 text-xs font-semibold transition focus-within:ring-2 focus-within:ring-cyan-400 ${
            busy
              ? 'bg-slate-700 text-slate-300'
              : 'bg-cyan-500 text-slate-950 shadow-sm shadow-cyan-500/25 hover:bg-cyan-400'
          }`}
        >
          {busy ? 'Analyzing slices…' : '+ Upload slices'}
          <input type="file" accept="image/*" multiple disabled={busy} onChange={upload} className="sr-only" />
        </label>

        {error && (
          <span role="alert" className="rounded-md border border-red-500/30 bg-red-500/10 px-2.5 py-1 text-xs text-red-300">
            {error}
          </span>
        )}

        <span className="ml-auto rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 text-[11px] font-medium text-amber-300">
          Research prototype · Not a medical device · No real patient data
        </span>
      </header>

      {/* Main Content */}
      {activeTab === 'workspace' ? (
        <div className="grid min-h-0 flex-1 lg:grid-cols-[280px_1fr_360px]">
          <SliceList slices={result?.slices ?? []} selected={selected} onSelect={setSelected} />
          <Viewer slice={result?.slices.find((s) => s.slice === selected)} />
          <ReviewPanel key={run + (result ? 'r' : 'e')} result={result} />
        </div>
      ) : (
        <div className="flex min-h-0 flex-1 flex-col overflow-auto bg-[#070B14] p-6">
          <div className="mx-auto w-full max-w-5xl rounded-2xl border border-slate-800 bg-[#0B1120] p-4 shadow-xl">
            <h2 className="mb-3 text-base font-semibold text-white">Model Evaluation & Failure Analysis</h2>
            <MetricsBar m={metrics} />
          </div>
        </div>
      )}

      {/* Compact Footer Metrics Strip */}
      {activeTab === 'workspace' && <MetricsBar m={metrics} />}
    </div>
  )
}