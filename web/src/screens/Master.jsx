import { useEffect, useState } from 'react'
import { useApp } from '../ctx.js'
import { api, get } from '../api.js'

function Ring({ v, label, sub, color }) {
  const p = Math.max(0, Math.min(100, v ?? 0)), r = 42, c = 2 * Math.PI * r
  const col = color || (p > 85 ? '#ef4444' : p > 65 ? '#f59e0b' : 'var(--accent)')
  return (
    <div className="card gauge">
      <div className="ring"><svg viewBox="0 0 100 100" width="96" height="96" style={{ transform: 'rotate(-90deg)', fill: 'none' }}>
        <circle cx="50" cy="50" r={r} stroke="currentColor" strokeOpacity=".12" strokeWidth="10" />
        <circle cx="50" cy="50" r={r} stroke={col} strokeWidth="10" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - p / 100)} style={{ transition: 'stroke-dashoffset .6s' }} />
      </svg><b>{v == null ? '–' : Math.round(v) + '%'}</b></div>
      <div style={{ fontWeight: 600 }}>{label}</div><div className="sub">{sub}</div>
    </div>
  )
}

export default function Master() {
  const { st, ui, saveUi, open, toast, cfg } = useApp()
  const [m, setM] = useState(null), [fast, setFast] = useState(null), [bl, setBl] = useState(null), [cleaning, setCleaning] = useState(false)
  const load = async () => { setM(await get('/api/master')); setFast(await get('/api/fast4g')); setBl(await get('/api/blocklist')) }
  useEffect(() => { load(); const t = setInterval(load, 4000); return () => clearInterval(t) }, [])
  const net = st.network || {}
  const connected = !!st.modems?.length
  const score = m ? Math.round(100 - ((m.ram?.percent || 0) * 0.25 + (m.storage?.percent || 0) * 0.25 + (connected ? 0 : 30) + Math.min(20, (m.junk_mb || 0) / 50))) : null
  const clean = async () => { setCleaning(true); const r = await api('/api/master/clean', 'POST', {}); setCleaning(false); toast(r.ok ? `🧹 ${r.data.freed_mb} MB saaf (${r.data.files} files)` : r.error); load() }
  const T = ({ on, ic, label, onClick }) => <button className={on ? 'on' : ''} onClick={onClick}><span>{ic}</span>{label}</button>
  return (
    <div className="screen">
      <div className="title">Phone Master</div>
      <div className="banner" style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
        <div style={{ fontSize: 54, fontWeight: 800 }}>{score ?? '…'}</div>
        <div><div style={{ fontWeight: 700, fontSize: 18 }}>{score == null ? 'Check ho raha hai' : score >= 80 ? 'Sab behtareen ✓' : score >= 60 ? 'Theek hai' : 'Dhyan chahiye'}</div>
          <div style={{ opacity: .9, fontSize: 14 }}>{connected ? `📱 ${st.modems[0].name} · ${net.operator || ''}` : 'Phone connected nahi'}</div></div>
        <button className="mini" style={{ marginLeft: 'auto', background: '#fff3', color: '#fff' }} onClick={() => open('doctor')}>🩺 Auto-fix</button>
      </div>

      <div className="hdrtxt">Phone (SIM jacket)</div>
      <div className="gauges">
        <Ring v={net.strength} label="Signal" sub={net.operator || '—'} color="#22c55e" />
        <Ring v={st.battery} label="Phone battery" sub={connected ? 'Bluetooth se' : '—'} color="#16a34a" />
        <Ring v={m?.usage?.percent} label="Data package" sub={m ? `${m.usage.month_mb} MB is mahine` : ''} />
      </div>

      <div className="hdrtxt">Laptop</div>
      <div className="gauges">
        <Ring v={m?.laptop_battery?.percent} label="Laptop battery" sub={m?.laptop_battery ? (m.laptop_battery.plugged ? '🔌 Charging' : `${m.laptop_battery.mins_left ?? '?'} min`) : 'Desktop'} />
        <Ring v={m?.ram?.percent} label="RAM" sub={m?.ram ? `${m.ram.used_gb}/${m.ram.total_gb} GB` : ''} />
        <Ring v={m?.cpu?.percent} label="CPU" sub={m?.cpu ? `${m.cpu.cores} cores` : ''} />
        <Ring v={m?.storage?.percent} label="Storage" sub={m ? `${m.storage.free_gb} GB free` : ''} />
      </div>

      <div className="hdrtxt">Quick toggles</div>
      <div className="qt">
        <T on={fast?.enabled} ic="⚡" label="Fast 4G" onClick={async () => { const r = await api('/api/fast4g/' + (fast?.enabled ? 'off' : 'on'), 'POST', {}); toast(r.ok ? r.data : r.error); load() }} />
        <T on={false} ic="📡" label="Hotspot" onClick={async () => { const r = await api('/api/hotspot/on', 'POST', {}); toast(r.ok ? 'Hotspot ON' : r.error) }} />
        <T on={ui.dnd} ic="🌙" label="Do not disturb" onClick={() => saveUi({ dnd: !ui.dnd })} />
        <T on={bl?.block_hidden} ic="🕵" label="Hidden block" onClick={async () => { await api('/api/blocklist', 'POST', { block_hidden: !bl?.block_hidden }); load() }} />
        <T on={bl?.otp_copy} ic="🔑" label="OTP copy" onClick={async () => { await api('/api/blocklist', 'POST', { otp_copy: !bl?.otp_copy }); load() }} />
        <T on={false} ic="💳" label="Balance" onClick={() => open('sim')} />
      </div>

      <div className="hdrtxt">Cleaner</div>
      <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        <div style={{ fontSize: 34 }}>🧹</div>
        <div style={{ flex: 1 }}><b>{m ? m.junk_mb + ' MB' : '…'} junk files</b><div className="sub">Temp folder ki 24 ghante purani files (safe)</div></div>
        <button className="mini acc" disabled={cleaning} onClick={clean}>{cleaning ? '…' : 'Clean'}</button>
      </div>

      <div className="hdrtxt">Data usage (14 din)</div>
      <div className="card">
        <div className="bars">{m && Object.entries(m.usage.days).map(([d, v]) => { const mx = Math.max(1, ...Object.values(m.usage.days)); return <div key={d} title={`${d}: ${v} MB`} style={{ height: `${Math.max(2, v / mx * 100)}%` }} /> })}</div>
        <div className="sub" style={{ marginTop: 8 }}>Aaj {m?.usage.today_mb ?? 0} MB · Mahina {m?.usage.month_mb ?? 0} MB {m?.usage.limit_mb ? `/ ${m.usage.limit_mb} MB` : ''}</div>
        <button className="mini" style={{ marginTop: 8 }} onClick={() => open('usage')}>Limit set karein</button>
      </div>

      <div className="hdrtxt">Security</div>
      <div className="list">
        <div className="row" onClick={() => open('block')}><div className="ico" style={{ background: '#8e8e93' }}>⛔</div><div className="main">Blocked numbers<div className="sub">{m?.blocked_count ?? 0} numbers/prefixes</div></div>›</div>
        <div className="row" onClick={() => open('remote')}><div className="ico" style={{ background: '#0a84ff' }}>📲</div><div className="main">Remote access<div className="sub">PIN se mehfooz</div></div>›</div>
      </div>
      <p className="sub" style={{ marginTop: 14 }}>{m ? `${m.os} · uptime ${m.uptime_h ?? '?'} h` : ''}</p>
    </div>
  )
}
