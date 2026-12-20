import { useEffect, useState } from 'react'
import { useApp } from '../ctx.js'
import { api, get } from '../api.js'
import { CATALOG, CORE } from '../catalog.js'
import { click } from '../sounds.js'

export async function droid(action, body, toast, go) {
  toast({ install: 'Android engine download shuru…', start: 'Android shuru ho raha hai…', playstore: 'Play Store khul raha hai…', launch: 'App khul rahi hai…', addaccount: 'Account screen…' }[action] || '…')
  const r = await api('/api/android/' + action, 'POST', body || {})
  if (!r.ok && r.error === 'NOT_INSTALLED') { toast('Pehle Android engine install karein (Apps > neeche)'); go?.('apps'); return }
  toast(r.ok ? r.data : r.error)
}

export function useLaunch() {
  const { go, open, toast } = useApp()
  return (it) => {
    click()
    if (it.kind === 'tab') go(it.to)
    else if (it.kind === 'page') open(it.to)
    else if (it.kind === 'url') api('/api/open', 'POST', { url: it.url })
    else if (it.kind === 'files') api('/api/open', 'POST', { what: 'files' })
    else if (it.kind === 'droid-store') droid('playstore', {}, toast, go)
    else if (it.kind === 'droid') droid('playstore', { q: it.q }, toast, go)
    else if (it.kind === 'droid-app') droid('launch', { pkg: it.pkg }, toast, go)
  }
}

export const Tile = ({ it, onClick }) => (
  <button className="tile" onClick={onClick}><div className="ic" style={{ background: it.c }}>{it.ic}</div>{it.name}</button>
)

const DCOL = ['#25d366', '#e1306c', '#1877f2', '#ff0050', '#7b1fa2', '#ef6c00', '#00897b', '#3949ab']

export default function Apps() {
  const { ui, toast, go } = useApp()
  const launch = useLaunch()
  const [q, setQ] = useState(''), [ds, setDs] = useState(null), [dapps, setDapps] = useState([])
  const installed = [...CORE, ...(ui.store || [])]
  const items = CATALOG.filter((x) => installed.includes(x.id) && x.name.toLowerCase().includes(q.toLowerCase()))
  const refresh = async () => { const s = await get('/api/android/status'); setDs(s); if (s?.booted) setDapps((await get('/api/android/apps')) || []) }
  useEffect(() => { refresh() }, [])
  return (
    <div className="screen">
      <div className="title">Apps</div>
      <input className="input search" placeholder="🔍 Apps search · Enter = Play Store me dhoondo" value={q} onChange={(e) => setQ(e.target.value)}
        onKeyDown={(e) => { if (e.key === 'Enter' && q && !items.length) { droid('playstore', { q }, toast, go); setQ('') } }} />
      <div className="apps">{items.map((it) => <Tile key={it.id} it={it} onClick={() => launch(it)} />)}</div>
      <div className="hdrtxt" style={{ marginTop: 22 }}>Android apps</div>
      {!ds ? <div className="sub">…</div> : !ds.installed ? (
        <div className="card">
          <b>Android apps + Play Store</b>
          <div className="sub" style={{ margin: '6px 0 10px' }}>Google ka official Android engine (~4 GB). WhatsApp, JazzCash, Easypaisa, TikTok sab chalein.</div>
          <button className="btn" onClick={() => droid('install', {}, toast)}>⬇ Android engine install</button>
        </div>
      ) : !ds.booted ? (
        <button className="btn sec" onClick={async () => { await droid('start', {}, toast); setTimeout(refresh, 60000) }}>{ds.running ? 'Android boot ho raha hai…' : '▶ Android shuru karein'}</button>
      ) : (
        <div className="apps">{dapps.length ? dapps.map((a, i) => <Tile key={a.pkg} it={{ name: a.name, ic: a.name[0], c: DCOL[i % DCOL.length] }} onClick={() => launch({ kind: 'droid-app', pkg: a.pkg })} />) : <span className="sub">Play Store se apps install karein</span>}</div>
      )}
      <button className="btn sec" style={{ marginTop: 18 }} onClick={() => go('store')}>🛍 S7R-d Store se aur apps</button>
    </div>
  )
}
