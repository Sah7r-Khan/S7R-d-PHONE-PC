import { useState } from 'react'
import { useApp, initials } from '../ctx.js'
import { api } from '../api.js'
import { FChat, FPhone } from '../icons.jsx'

export default function Contacts() {
  const { contacts, setContacts, dial, open, toast, cfg } = useApp()
  const [q, setQ] = useState(''), [busy, setBusy] = useState(false)
  const list = contacts.filter((c) => c.name.toLowerCase().includes(q.toLowerCase()) || c.numbers.join().includes(q))
  const sync = async () => { setBusy(true); const r = await api('/api/contacts'); setBusy(false); if (r.ok) { setContacts(r.data); toast(r.data.length + ' contacts') } else toast(r.error) }
  const imp = async (f) => { if (!f) return; const r = await fetch('/api/contacts/import', { method: 'POST', body: await f.text(), headers: { 'Content-Type': 'text/plain' } }).then((r) => r.json()); if (r.ok) { setContacts(r.data); toast(r.data.length + ' contacts') } else toast(r.error) }
  const letters = {}; list.forEach((c) => { const L = (c.name[0] || '#').toUpperCase(); (letters[L] ||= []).push(c) })
  return (
    <div className="screen">
      <div className="title" style={{ justifyContent: 'space-between' }}>Contacts <button className="mini acc" onClick={() => open('contact', { c: null })}>＋ Naya</button></div>
      <input className="input search" placeholder={`Search ${contacts.length} contacts`} value={q} onChange={(e) => setQ(e.target.value)} />
      {Object.entries(letters).map(([L, cs]) => (
        <div key={L}><div className="hdrtxt">{L}</div><div className="list">
          {cs.slice(0, 300).map((c) => (
            <div key={c.name} className="row" onClick={() => open('contact', { c })}>
              <div className="av">{initials(c.name)}</div>
              <div className="main">{c.name}<div className="sub">{c.numbers.join(', ')}</div></div>
              <button className="mini" onClick={(e) => { e.stopPropagation(); open('chat', { num: c.numbers[0] }) }} title="Message"><FChat width="16" height="16" /></button>
              <button className="mini" onClick={(e) => { e.stopPropagation(); dial(c.numbers[0]) }} title="Call"><FPhone width="16" height="16" /></button>
            </div>))}
        </div></div>))}
      {!list.length && <div className="card sub">Koi contact nahi. Phone se sync karein ya naya banayein.</div>}
      <button className="btn sec" onClick={sync} disabled={busy}>{busy ? 'Sync ho raha hai…' : 'Phone/SIM se sync'}</button>
      <div style={{ display: 'flex', gap: 8 }}>
        <button className="btn sec" onClick={() => (location.href = '/api/contacts/export')}>⬇ Backup .vcf</button>
        <label className="btn sec" style={{ textAlign: 'center' }}>⬆ Import .vcf<input type="file" accept=".vcf" hidden onChange={(e) => imp(e.target.files[0])} /></label>
      </div>
    </div>
  )
}

export function ContactEdit({ c }) {
  const { setContacts, back, toast, dial, cfg } = useApp()
  const [name, setName] = useState(c?.name || ''), [nums, setNums] = useState((c?.numbers || ['']).join(', ')), [sim, setSim] = useState(false)
  const save = async () => {
    const numbers = nums.split(',').map((x) => x.trim()).filter(Boolean)
    if (!name.trim() || !numbers.length) return toast('Naam aur number likhein')
    const r = await api('/api/contacts/local', 'POST', { name, numbers, old_name: c?.name, sim })
    if (r.ok) { setContacts(r.data); toast('Saved'); back() } else toast(r.error)
  }
  const del = async () => { const r = await api('/api/contacts/local', 'DELETE', { name: c.name }); if (r.ok) { setContacts(r.data); back() } }
  return (
    <div>
      {c && <div style={{ textAlign: 'center', margin: '6px 0 16px' }}><div className="av" style={{ width: 90, height: 90, fontSize: 34, margin: '0 auto 8px' }}>{initials(c.name)}</div><div style={{ fontSize: 24, fontWeight: 600 }}>{c.name}</div></div>}
      <input className="input" placeholder="Naam" value={name} onChange={(e) => setName(e.target.value)} />
      <input className="input" placeholder="Number(s), comma se alag" value={nums} onChange={(e) => setNums(e.target.value)} />
      {cfg.windows && <div className="list" style={{ marginTop: 8 }}><div className="row"><div className="main">SIM card me bhi save</div><label className="toggle"><input type="checkbox" checked={sim} onChange={(e) => setSim(e.target.checked)} /><span /></label></div></div>}
      <button className="btn" onClick={save}>Save</button>
      {c && <>
        <button className="btn sec" onClick={() => dial(c.numbers[0])}>📞 Call</button>
        <button className="btn sec" onClick={async () => { await api('/api/blocklist', 'POST', { add: c.numbers[0] }); toast('⛔ Blocked') }}>⛔ Block</button>
        <button className="btn danger" onClick={del}>🗑 Delete</button>
      </>}
    </div>
  )
}
