import { useEffect, useState } from 'react'
import { useApp, isCode, fmtDur } from '../ctx.js'
import { api, get } from '../api.js'
import { dtmf } from '../sounds.js'
import { IPhone, FDel } from '../icons.jsx'

const KEYS = [['1', ''], ['2', 'ABC'], ['3', 'DEF'], ['4', 'GHI'], ['5', 'JKL'], ['6', 'MNO'], ['7', 'PQRS'], ['8', 'TUV'], ['9', 'WXYZ'], ['*', ''], ['0', '+'], ['#', '']]

export function Dialer() {
  const { dial, runCode, contacts, fluent } = useApp()
  const [num, setNum] = useState('')
  const add = (k) => { dtmf(k); setNum((n) => { const v = n + k; if (v === '*#06#') { runCode(v); return '' } return v }) }
  useEffect(() => {
    const f = (e) => {
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) return
      if (document.querySelector('.ov.dlg,.ov.callov')) return
      if (/^[0-9*#+]$/.test(e.key)) add(e.key)
      else if (e.key === 'Backspace') setNum((n) => n.slice(0, -1))
      else if (e.key === 'Enter') setNum((n) => { if (n) dial(n); return n })
    }
    window.addEventListener('keydown', f); return () => window.removeEventListener('keydown', f)
  }, [dial])
  const d = num.replace(/\D/g, '')
  const match = d.length >= 3 ? contacts.find((c) => c.numbers.some((x) => x.replace(/\D/g, '').includes(d)) || c.name.toLowerCase().includes(num.toLowerCase())) : null
  return (
    <div>
      <input className="numdisp" value={num} onChange={(e) => setNum(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && dial(num)} />
      <div className="sub" style={{ textAlign: 'center', minHeight: 18, marginBottom: 8, cursor: 'pointer' }} onClick={() => match && setNum(match.numbers[0])}>
        {isCode(num) ? 'Code: Call dabayein (USSD / secret code)' : match ? `${match.name} · ${match.numbers[0]}` : ''}
      </div>
      <div className="pad">{KEYS.map(([k, l]) => <button key={k} className="key" onClick={() => add(k)}>{k}<small>{l}</small></button>)}</div>
      <div className="callrow">
        <div style={{ width: 76 }} />
        <button className="callbtn" onClick={() => dial(num)} title="Call"><IPhone />{fluent && <span>Call</span>}</button>
        <button className="key" style={{ background: 'none', border: 0, boxShadow: 'none', fontSize: 24 }} onClick={() => setNum((n) => n.slice(0, -1))} title="Backspace">{fluent ? <FDel width="20" height="20" /> : '⌫'}</button>
      </div>
    </div>
  )
}

export function Recents() {
  const { histTick, nameOf, dial, toast } = useApp()
  const [h, setH] = useState(null)
  const [filter, setFilter] = useState('all')
  useEffect(() => { get('/api/history').then((d) => setH(d || [])) }, [histTick])
  const list = (h || []).filter((c) => filter === 'all' || c.type === filter)
  const block = async (n) => { await api('/api/blocklist', 'POST', { add: n }); toast('⛔ ' + n + ' block') }
  return (
    <div>
      <div className="chips">{[['all', 'All'], ['missed', 'Missed'], ['incoming', 'Incoming'], ['outgoing', 'Outgoing'], ['blocked', 'Blocked']].map(([k, l]) => <button key={k} className={`chip ${filter === k ? 'on' : ''}`} onClick={() => setFilter(k)}>{l}</button>)}</div>
      <div className="list">
        {h === null ? <div className="row sub">Loading…</div> : list.length ? list.map((c, i) => (
          <div key={i} className="row" onClick={() => dial(c.number)} onContextMenu={(e) => { e.preventDefault(); block(c.number) }} title="Right-click = block">
            <div style={{ fontSize: 18 }}>{{ missed: '↙️', incoming: '↙', outgoing: '↗', blocked: '⛔' }[c.type]}</div>
            <div className="main" style={{ color: c.type === 'missed' ? '#ff3b30' : undefined, opacity: c.type === 'blocked' ? .5 : 1 }}>{nameOf(c.number)}
              <div className="sub">{c.type}{c.duration ? ' · ' + fmtDur(c.duration) : ''}</div></div>
            <div className="sub">{new Date(c.time * 1000).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}</div>
          </div>
        )) : <div className="row sub">Koi call nahi</div>}
      </div>
      {!!h?.length && <button className="btn sec" onClick={async () => { await api('/api/history', 'DELETE'); setH([]) }}>Clear history</button>}
    </div>
  )
}

export default function Phone() {
  const { desktop } = useApp()
  const [seg, setSeg] = useState('keypad')
  if (desktop) return <div className="screen"><div className="title">Recents</div><Recents /></div>
  return (
    <div className="screen">
      <div className="seg" style={{ marginTop: 6 }}>
        <button className={seg === 'keypad' ? 'on' : ''} onClick={() => setSeg('keypad')}>Keypad</button>
        <button className={seg === 'recents' ? 'on' : ''} onClick={() => setSeg('recents')}>Recents</button>
      </div>
      {seg === 'keypad' ? <Dialer /> : <Recents />}
    </div>
  )
}
