import { useState } from 'react'
import { useApp } from '../ctx.js'
import { CATALOG, CORE, THEME_PACKS } from '../catalog.js'
import { RINGTONES, SMSTONES, ringPreview, smsTone, setSound, getSound } from '../sounds.js'
import { useLaunch } from './Apps.jsx'

const CATS = [['all', 'Featured'], ['apps', 'S7R-d Apps'], ['web', 'Web apps'], ['android', 'Android (Play Store)'], ['themes', 'Themes'], ['sounds', 'Ringtones']]

export default function Store() {
  const { ui, saveUi, toast } = useApp()
  const launch = useLaunch()
  const [cat, setCat] = useState('all'), [q, setQ] = useState(''), [snd, setSnd] = useState(getSound())
  const inst = ui.store || []
  const isIn = (id) => CORE.includes(id) || inst.includes(id)
  const toggle = (it) => {
    if (CORE.includes(it.id)) return launch(it)
    const next = inst.includes(it.id) ? inst.filter((x) => x !== it.id) : [...inst, it.id]
    saveUi({ store: next }); toast(inst.includes(it.id) ? `${it.name} hata diya` : `${it.name} Apps me add ✓`)
  }
  const apps = CATALOG.filter((x) => (cat === 'all' ? !CORE.includes(x.id) : x.cat === cat) && x.name.toLowerCase().includes(q.toLowerCase()))
  const Card = ({ it }) => (
    <div className="card storecard">
      <div className="ic" style={{ background: it.c }}>{it.ic}</div>
      <div style={{ flex: 1, minWidth: 0 }}><b>{it.name}</b><div className="sub">{it.desc || { apps: 'S7R-d mini app', web: 'Web app (browser me)', android: 'Android app · Play Store' }[it.cat]}</div></div>
      {it.cat === 'android' ? <button className="mini acc" onClick={() => { launch(it); if (!inst.includes(it.id)) saveUi({ store: [...inst, it.id] }) }}>Get</button>
        : <button className={`mini ${isIn(it.id) ? '' : 'acc'}`} onClick={() => toggle(it)}>{CORE.includes(it.id) ? 'Open' : isIn(it.id) ? 'Remove' : 'Install'}</button>}
    </div>
  )
  return (
    <div className="screen">
      <div className="title">S7R-d Store</div>
      <input className="input search" placeholder="🔍 Apps, themes, ringtones" value={q} onChange={(e) => setQ(e.target.value)} />
      <div className="chips">{CATS.map(([k, l]) => <button key={k} className={`chip ${cat === k ? 'on' : ''}`} onClick={() => setCat(k)}>{l}</button>)}</div>
      {cat === 'all' && !q && <div className="banner"><div style={{ fontSize: 13, opacity: .85 }}>FEATURED</div><div style={{ fontSize: 22, fontWeight: 700, margin: '4px 0' }}>Laptop ko poora smartphone banayein</div><div style={{ fontSize: 14, opacity: .9 }}>Mini apps, web apps, Android apps, themes aur ringtones aik jagah.</div></div>}
      {(cat === 'themes' || (cat === 'all' && !q)) && <>
        <div className="hdrtxt">Themes</div>
        <div className="grid2">{THEME_PACKS.map((t) => (
          <button key={t.id} className="card" style={{ cursor: 'pointer', textAlign: 'left', padding: 0 }} onClick={() => { saveUi(t.ui); toast(t.name + ' laga diya') }}>
            <div style={{ height: 80, background: t.c }} /><div style={{ padding: 12 }}><b>{t.name}</b><div className="sub">Apply</div></div>
          </button>))}</div>
      </>}
      {(cat === 'sounds' || (cat === 'all' && !q)) && <>
        <div className="hdrtxt">Ringtones</div>
        <div className="list">{Object.entries(RINGTONES).map(([k, r]) => (
          <div key={k} className="row"><div className="ico" style={{ background: 'var(--accent)' }}>🎵</div><div className="main">{r.name}</div>
            <button className="mini" onClick={() => ringPreview(k)}>▶</button>
            <button className={`mini ${snd.ring === k ? '' : 'acc'}`} onClick={() => { setSound({ ring: k }); setSnd(getSound()); toast(r.name + ' ringtone set') }}>{snd.ring === k ? 'In use' : 'Set'}</button></div>))}</div>
        <div className="hdrtxt">SMS tones</div>
        <div className="list">{Object.entries(SMSTONES).map(([k, r]) => (
          <div key={k} className="row"><div className="ico" style={{ background: '#30b94d' }}>🔔</div><div className="main">{r.name}</div>
            <button className="mini" onClick={() => smsTone(k)}>▶</button>
            <button className={`mini ${snd.sms === k ? '' : 'acc'}`} onClick={() => { setSound({ sms: k }); setSnd(getSound()) }}>{snd.sms === k ? 'In use' : 'Set'}</button></div>))}</div>
      </>}
      {!['themes', 'sounds'].includes(cat) && <>
        <div className="hdrtxt">{cat === 'all' ? 'Apps' : CATS.find((c) => c[0] === cat)[1]}</div>
        <div className="grid2" style={{ gridTemplateColumns: 'repeat(auto-fill,minmax(280px,1fr))' }}>{apps.map((it) => <Card key={it.id} it={it} />)}</div>
      </>}
      <p className="sub" style={{ marginTop: 16 }}>Android apps Google Play Store se aati hain (Android engine ke andar). iPhone App Store ki apps Windows par nahi chal saktin.</p>
    </div>
  )
}
