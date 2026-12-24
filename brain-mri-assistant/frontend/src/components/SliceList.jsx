import { useState } from 'react'
import { TIERS } from './badges.js'
const FILTERS = { All: null, Flagged: 'priority', Uncertain: 'uncertain' }
export default function SliceList({ slices, selected, onSelect }) {
  const [filter, setFilter] = useState('All')
  const shown = slices.filter((s) => !FILTERS[filter] || s.tier === FILTERS[filter])
  return (
    <aside className="flex min-h-0 flex-col border-r border-slate-800">
      <div className="flex gap-1 p-2">
        {Object.keys(FILTERS).map((f) => (
          <button key={f} onClick={() => setFilter(f)} className={`flex-1 rounded py-1 text-sm ${f === filter ? 'bg-sky-700' : 'bg-slate-800'}`}>{f}</button>
        ))}
      </div>
      <ul className="flex-1 overflow-y-auto">
        {shown.map((s) => (
          <li key={s.slice}>
            <button onClick={() => onSelect(s.slice)} className={`flex w-full gap-2 p-2 text-left ${s.slice === selected ? 'bg-slate-800' : 'hover:bg-slate-900'}`}>
              <img src={s.image} alt="" className="h-14 w-14 bg-black object-contain" />
              <span className="min-w-0 text-xs">
                <span className="block truncate">Slice {s.slice}: {s.name}</span>
                <span className={`mt-1 inline-block rounded px-1 ${TIERS[s.tier].cls}`}>{TIERS[s.tier].label}</span>
              </span>
            </button>
          </li>
        ))}
        {!shown.length && <li className="p-3 text-sm text-slate-400">No slices to show.</li>}
      </ul>
    </aside>
  )
}
