import { useState } from 'react'
import { TIERS } from './badges.js'

export default function Viewer({ slice }) {
  const [heat, setHeat] = useState(true)
  const [opacity, setOpacity] = useState(65)
  const [zoom, setZoom] = useState(1)

  if (!slice) {
    return (
      <main className="grid place-items-center bg-[#05080F] p-8 text-slate-400">
        <div className="flex max-w-md flex-col items-center gap-4 rounded-2xl border border-dashed border-cyan-500/30 bg-[#0B1120]/80 px-10 py-12 text-center shadow-2xl">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-cyan-500/30 bg-cyan-500/10 text-cyan-400">
            <svg className="h-8 w-8" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75">
              <rect x="3" y="3" width="18" height="18" rx="3" />
              <circle cx="12" cy="12" r="4" />
            </svg>
          </div>
          <p className="text-lg font-semibold text-white">No MRI slice selected</p>
          <p className="text-sm text-slate-400">
            Click <strong className="text-cyan-300">+ Upload slices</strong> in the top bar to start AI-assisted review.
          </p>
        </div>
      </main>
    )
  }

  const scorePct = (slice.abnormal_prob * 100).toFixed(1)
  const barColor =
    slice.abnormal_prob >= 0.7
      ? 'bg-amber-400'
      : slice.abnormal_prob >= 0.4
      ? 'bg-cyan-400'
      : 'bg-emerald-400'

  return (
    <main className="flex min-h-0 flex-col bg-[#05080F] p-4">
      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-2xl border border-slate-800 bg-[#0B1120]/80 shadow-2xl">
        {/* Top Controls Bar */}
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800 bg-[#0F172A]/90 px-5 py-3 text-sm">
          <span className={`rounded-lg px-3 py-1.5 text-sm font-semibold ${TIERS[slice.tier].cls}`}>
            {TIERS[slice.tier].label}
          </span>

          {/* Abnormal Score Progress Bar */}
          <div className="flex items-center gap-3">
            <span className="text-slate-300">Abnormal score</span>
            <div className="h-2.5 w-28 overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full rounded-full transition-all duration-300 ${barColor}`}
                style={{ width: `${Math.min(100, Math.max(0, slice.abnormal_prob * 100))}%` }}
              />
            </div>
            <span className="font-mono text-sm font-bold text-white">{scorePct}%</span>
          </div>

          {/* Zoom + Grad-CAM Controls */}
          <div className="flex items-center gap-3">
            <div className="flex items-center overflow-hidden rounded-lg border border-slate-700 bg-slate-900">
              <button
                onClick={() => setZoom((z) => Math.max(0.8, +(z - 0.2).toFixed(1)))}
                className="px-2.5 py-1 text-slate-300 hover:bg-slate-800"
                title="Zoom out"
              >
                −
              </button>
              <span className="px-2 font-mono text-xs text-slate-300">{Math.round(zoom * 100)}%</span>
              <button
                onClick={() => setZoom((z) => Math.min(2, +(z + 0.2).toFixed(1)))}
                className="px-2.5 py-1 text-slate-300 hover:bg-slate-800"
                title="Zoom in"
              >
                +
              </button>
            </div>

            <button
              disabled={!slice.heatmap}
              onClick={() => setHeat(!heat)}
              className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition disabled:opacity-40 ${
                heat && slice.heatmap
                  ? 'border-cyan-500/50 bg-cyan-500/20 text-cyan-200'
                  : 'border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              Grad-CAM {slice.heatmap ? (heat ? 'ON' : 'OFF') : 'N/A'}
            </button>

            {slice.heatmap && (
              <label className="flex items-center gap-2 text-xs text-slate-300">
                <span>Opacity</span>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={heat ? opacity : 0}
                  onChange={(e) => {
                    const val = Number(e.target.value)
                    setOpacity(val)
                    if (val > 0 && !heat) setHeat(true)
                  }}
                  className="h-1.5 w-24 cursor-pointer accent-cyan-400"
                />
                <span className="w-9 text-right font-mono text-slate-200">{heat ? opacity : 0}%</span>
              </label>
            )}
          </div>
        </div>

        {/* Full-Scale MRI Viewport with Scanner Corner Frame */}
        <div className="relative flex min-h-0 flex-1 items-center justify-center overflow-auto bg-[radial-gradient(circle_at_center,_#0f172a_0%,_#020617_75%)] p-6">
          <div className="relative h-[58vh] w-full max-w-[58vh] rounded-xl border border-slate-800/80 bg-black p-2 shadow-[0_0_50px_rgba(34,211,238,0.08)]">
            {/* Corner Reticles */}
            <span className="pointer-events-none absolute left-2 top-2 h-4 w-4 border-l-2 border-t-2 border-cyan-400/70" />
            <span className="pointer-events-none absolute right-2 top-2 h-4 w-4 border-r-2 border-t-2 border-cyan-400/70" />
            <span className="pointer-events-none absolute bottom-2 left-2 h-4 w-4 border-b-2 border-l-2 border-cyan-400/70" />
            <span className="pointer-events-none absolute bottom-2 right-2 h-4 w-4 border-b-2 border-r-2 border-cyan-400/70" />

            {/* Live Overlay Badge */}
            <div className="pointer-events-none absolute left-4 top-4 z-10 rounded-md bg-black/70 px-2.5 py-1 font-mono text-xs text-cyan-300 backdrop-blur">
              SLICE #{slice.slice} · {slice.pattern ? slice.pattern.toUpperCase() : 'CLEAR'}
            </div>

            {/* Scaled MRI + Heatmap */}
            <div className="flex h-full w-full items-center justify-center overflow-hidden rounded-lg">
              <div
                className="relative h-full w-full transition-transform duration-150"
                style={{ transform: `scale(${zoom})` }}
              >
                <img
                  src={slice.image}
                  alt={`Slice ${slice.slice}`}
                  className="h-full w-full object-contain"
                />
                {slice.heatmap && heat && (
                  <img
                    src={slice.heatmap}
                    alt={`Grad-CAM overlay for slice ${slice.slice}`}
                    className="pointer-events-none absolute inset-0 h-full w-full object-contain transition-opacity duration-150"
                    style={{ opacity: opacity / 100 }}
                  />
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Bottom Caption */}
        <div className="border-t border-slate-800 bg-[#0F172A]/80 px-5 py-3 text-sm text-slate-300">
          {slice.pattern
            ? `Model attention resembles ${slice.pattern} class pattern — not a clinical diagnosis.`
            : 'Not flagged. This does not rule out abnormality.'}{' '}
          <span className="text-slate-400">The heatmap is coarse and is not a tumour outline.</span>
        </div>
      </div>
    </main>
  )
}