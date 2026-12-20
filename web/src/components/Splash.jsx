import { useEffect, useState } from 'react'
import { bootChime } from '../sounds.js'

const CREDIT = 'Powered by Saghir Ahmad • +923119270763 (WhatsApp / Phone) • sgramdkhn@gmail.com'

// S7R-d live radar boot screen
export default function Splash() {
  const [phase, setPhase] = useState(0) // 0 dikh raha, 1 fade, 2 khatam
  useEffect(() => {
    const a = setTimeout(() => setPhase(1), 2800)
    const b = setTimeout(() => setPhase(2), 3300)
    const c = setTimeout(() => { if (!window.pywebview) bootChime() }, 250)
    return () => { clearTimeout(a); clearTimeout(b); clearTimeout(c) }
  }, [])
  if (phase === 2) return null
  const rings = [228, 223, 190, 152, 116, 84, 52]
  return (
    <div className={'s7-splash' + (phase === 1 ? ' out' : '')} onClick={() => setPhase(2)}>
      <svg className="s7-radar" viewBox="-300 -300 600 600" aria-hidden="true">
        <defs>
          <radialGradient id="s7v"><stop offset="0" stopColor="#1d1233" /><stop offset="1" stopColor="#120b1f" stopOpacity="0" /></radialGradient>
          <linearGradient id="s7b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#f3ecff" /><stop offset="1" stopColor="#9b7ef0" /></linearGradient>
          <filter id="s7g" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="7" /></filter>
        </defs>
        <circle r="300" fill="url(#s7v)" />
        <g className="s7-sweep">
          <foreignObject x="-228" y="-228" width="456" height="456"><div className="s7-cone" /></foreignObject>
          <line x1="0" y1="0" x2="-228" y2="0" stroke="#b9a3f5" strokeWidth="1.6" opacity=".9" />
        </g>
        {rings.map((r, i) => <circle key={r} r={r} className="s7-ring" style={{ animationDelay: `${i * 0.18}s` }} strokeWidth={i === 3 || i === 5 ? 2 : 1} />)}
        <circle r="17" className="s7-hub" />
        <g className="s7-orb o1"><circle r="116" pathLength="360" strokeDasharray="55 305" /></g>
        <g className="s7-orb o2"><circle r="178" pathLength="360" strokeDasharray="62 298" /></g>
        <g className="s7-orb o3"><circle r="208" pathLength="360" strokeDasharray="58 302" /></g>
        <g className="s7-orb o4"><circle r="152" pathLength="360" strokeDasharray="30 330" /></g>
        <g className="s7-bolt">
          <path d="M14-120L-24-52H-2L-16-6L26-78H4Z" fill="#7a5cd6" filter="url(#s7g)" opacity=".9" />
          <path d="M14-120L-24-52H-2L-16-6L26-78H4Z" fill="url(#s7b)" />
        </g>
      </svg>
      <div className="s7-text">
        <div className="s7-title">S7R-d</div>
        <div className="s7-tag">BUILT DIFFERENT</div>
      </div>
      <div className="s7-foot">{CREDIT}</div>
    </div>
  )
}
