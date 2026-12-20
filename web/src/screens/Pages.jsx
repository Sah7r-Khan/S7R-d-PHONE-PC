import { useEffect, useRef, useState } from 'react'
import QRCode from 'qrcode'
import { useApp } from '../ctx.js'
import { api, get } from '../api.js'
import { ACCENTS, WALLS } from '../App.jsx'
import { RINGTONES, SMSTONES, getSound, setSound, ringPreview, smsTone, ringStart, ringStop } from '../sounds.js'
import { ContactEdit } from './Contacts.jsx'
import { ChatPage } from './Messages.jsx'
import { droid } from './Apps.jsx'

const Tog = ({ v, on }) => <label className="toggle"><input type="checkbox" checked={!!v} onChange={(e) => on(e.target.checked)} /><span /></label>
const H = ({ children }) => <div className="hdrtxt">{children}</div>

// ---------------- SIM ----------------
function Sim() {
  const { runCode, cfg, saveUi, ui, toast } = useApp()
  const [info, setInfo] = useState(null), [fwd, setFwd] = useState(''), [qn, setQn] = useState(''), [qc, setQc] = useState(''), [pin, setPin] = useState('')
  const quick = ui.quick || cfg.quick || []
  useEffect(() => { get('/api/sim').then((d) => setInfo(d || false)) }, [])
  const addQ = () => { if (!/^[*#].*#$/.test(qc)) return toast('Code * se shuru aur # par khatam'); saveUi({ quick: [...quick, { name: qn || qc, code: qc }] }); setQn(''); setQc('') }
  const F = [['21', 'Har call'], ['67', 'Busy par'], ['61', 'Na uthane par'], ['62', 'Band / coverage nahi']]
  return (
    <div>
      <H>SIM info</H>
      <div className="list">{info === null ? <div className="row sub">Loading…</div> : info === false ? <div className="row sub">SIM info nahi mili (Doctor chalayein)</div> :
        Object.entries(info).map(([k, v]) => <div key={k} className="row"><div className="main">{k}</div><div className="sub" style={{ userSelect: 'all' }}>{v}</div></div>)}</div>
      {info && /PIN|PUK/.test(info['SIM status']) && <><input className="input" type="password" placeholder="SIM PIN" value={pin} onChange={(e) => setPin(e.target.value)} /><button className="btn" onClick={async () => { const r = await api('/api/sim/pin', 'POST', { pin }); toast(r.ok ? 'Unlocked' : r.error) }}>Unlock SIM</button></>}
      <H>Quick codes (balance, packages)</H>
      <div className="chips" style={{ flexWrap: 'wrap' }}>{quick.map((q, i) => <button key={i} className="chip" onClick={() => runCode(q.code)} onContextMenu={(e) => { e.preventDefault(); saveUi({ quick: quick.filter((_, j) => j !== i) }) }}>{q.name} <small style={{ opacity: .6 }}>{q.code}</small></button>)}
        {!quick.length && <span className="sub">Apne operator ke codes add karein (right-click = delete)</span>}</div>
      <div style={{ display: 'flex', gap: 6 }}><input className="input" placeholder="Naam" value={qn} onChange={(e) => setQn(e.target.value)} /><input className="input" placeholder="*123#" value={qc} onChange={(e) => setQc(e.target.value)} style={{ width: '45%' }} /><button className="mini acc" onClick={addQ}>＋</button></div>
      <H>Call forwarding</H>
      <input className="input" placeholder="Kis number par forward" value={fwd} onChange={(e) => setFwd(e.target.value)} />
      <div className="list" style={{ marginTop: 6 }}>{F.map(([c, n]) => <div key={c} className="row"><div className="main">{n}</div>
        <button className="mini" onClick={() => runCode(`*#${c}#`)}>Check</button><button className="mini acc" onClick={() => fwd ? runCode(`**${c}*${fwd}#`) : toast('Pehle number likhein')}>ON</button><button className="mini" onClick={() => runCode(`##${c}#`)}>OFF</button></div>)}</div>
      <H>Calls</H>
      <div className="list">
        {[['43', 'Call waiting'], ['31', 'Apna number chupao']].map(([c, n]) => <div key={c} className="row"><div className="main">{n}</div><button className="mini" onClick={() => runCode(`*#${c}#`)}>Check</button><button className="mini acc" onClick={() => runCode(`*${c}#`)}>ON</button><button className="mini" onClick={() => runCode(`#${c}#`)}>OFF</button></div>)}
        <div className="row"><div className="main">IMEI</div><button className="mini" onClick={() => runCode('*#06#')}>Dekho</button></div>
      </div>
      <p className="sub" style={{ marginTop: 12 }}>Dialer me koi bhi *…# code likh kar Call dabayein, app khud pehchan legi.</p>
    </div>
  )
}

// ---------------- Internet ----------------
function Internet() {
  const { toast } = useApp()
  const [f, setF] = useState(null), [ssid, setSsid] = useState(''), [pw, setPw] = useState(''), [speed, setSpeed] = useState(null)
  const [hs, setHs] = useState('S7R-d PHONE-PC'), [hp, setHp] = useState('phonepc123'), [data, setData] = useState(false), [hot, setHot] = useState(false)
  const load = async () => { const d = await get('/api/fast4g'); setF(d); if (d?.ssid && !ssid) setSsid(d.ssid) }
  useEffect(() => { load() }, [])
  const act = async (url, body, okMsg) => { toast('…'); const r = await api(url, 'POST', body || {}); toast(r.ok ? okMsg || r.data : r.error); load(); return r.ok }
  return (
    <div>
      <div className="list">
        <div className="row"><div className="main">⚡ Fast 4G mode<div className="sub">{f?.usb ? '✅ USB tethering: ' + f.usb : f?.wifi ? `✅ ${f.wifi} ${f.signal ? '· ' + f.signal : ''}` : 'Phone ka WiFi hotspot / USB · poori 4G speed'}</div></div>
          <Tog v={f?.enabled} on={(v) => act('/api/fast4g/' + (v ? 'on' : 'off'), { ssid, password: pw })} /></div>
        <div className="row"><div className="main">Bluetooth data<div className="sub">Slow (1-2 Mbps)</div></div><Tog v={data} on={async (v) => { if (await act('/api/internet/' + (v ? 'on' : 'off'))) setData(v) }} /></div>
        <div className="row"><div className="main">Speed test<div className="sub">{speed ?? '—'}</div></div><button className="mini" onClick={async () => { setSpeed('Test…'); const r = await get('/api/speedtest'); setSpeed(r ? r.mbps + ' Mbps' : 'Internet nahi') }}>Test</button></div>
      </div>
      <H>Phone ke hotspot ka naam aur password</H>
      <input className="input" placeholder="SSID (e.g. Nokia 2720)" value={ssid} onChange={(e) => setSsid(e.target.value)} />
      <input className="input" type="password" placeholder="Password" value={pw} onChange={(e) => setPw(e.target.value)} />
      <H>Laptop se doosre devices ko internet</H>
      <div className="list"><div className="row"><div className="main">Personal Hotspot</div><Tog v={hot} on={async (v) => { if (await act('/api/hotspot/' + (v ? 'on' : 'off'), { ssid: hs, password: hp })) setHot(v) }} /></div></div>
      <input className="input" value={hs} onChange={(e) => setHs(e.target.value)} /><input className="input" value={hp} onChange={(e) => setHp(e.target.value)} />
    </div>
  )
}

// ---------------- Doctor ----------------
function Doctor() {
  const [r, setR] = useState(null), [err, setErr] = useState(null)
  const run = async () => { setR(null); setErr(null); const x = await api('/api/doctor?fix=1'); x.ok ? setR(x.data) : setErr(x.error) }
  useEffect(() => { run() }, [])
  if (err) return <div className="card">{err}</div>
  if (!r) return <div className="card sub">Check aur fix ho raha hai… (1 minute tak)</div>
  const bad = r.filter((x) => !x.ok && !x.optional).length
  return (
    <div>
      <div style={{ textAlign: 'center', fontSize: 54 }}>{bad ? '⚠️' : '✅'}</div>
      <p style={{ textAlign: 'center', fontWeight: 600 }}>{bad ? `${bad} cheez(ein) par dhyan dein` : 'Sab theek hai'}</p>
      <div className="list">{r.map((x, i) => <div key={i} className="row"><div style={{ fontSize: 20 }}>{x.ok ? '✅' : x.optional ? '➖' : '❌'}</div>
        <div className="main">{x.name}{x.fixed && <small style={{ color: '#34c759' }}> · khud theek kiya</small>}<div className="sub" style={{ whiteSpace: 'normal' }}>{x.msg}</div></div></div>)}</div>
      <button className="btn" onClick={run}>Dobara chalayein</button>
    </div>
  )
}

// ---------------- Blocklist / Usage / Remote / Accounts ----------------
function Block() {
  const [b, setB] = useState(null), [add, setAdd] = useState('')
  const load = async () => setB(await get('/api/blocklist'))
  useEffect(() => { load() }, [])
  const set = async (body) => { await api('/api/blocklist', 'POST', body); load() }
  if (!b) return <div className="sub">…</div>
  return (
    <div>
      <div className="list">
        <div className="row"><div className="main">Hidden / private numbers block</div><Tog v={b.block_hidden} on={(v) => set({ block_hidden: v })} /></div>
        <div className="row"><div className="main">Jo contacts me nahi, sab block<div className="sub">Sakht spam filter</div></div><Tog v={b.block_unknown} on={(v) => set({ block_unknown: v })} /></div>
        <div className="row"><div className="main">OTP auto-copy</div><Tog v={b.otp_copy} on={(v) => set({ otp_copy: v })} /></div>
      </div>
      <div style={{ display: 'flex', gap: 6, marginTop: 12 }}><input className="input" placeholder="Number ya prefix (0300123*)" value={add} onChange={(e) => setAdd(e.target.value)} /><button className="mini acc" onClick={() => { set({ add }); setAdd('') }}>＋</button></div>
      <p className="sub">* lagane se us series ke tamam numbers block.</p>
      <div className="list">{b.numbers.length ? b.numbers.map((n) => <div key={n} className="row"><div className="main">{n}</div><button className="mini" onClick={() => set({ remove: n })}>Unblock</button></div>) : <div className="row sub">Koi blocked number nahi</div>}</div>
    </div>
  )
}
function Usage() {
  const [u, setU] = useState(null), [lim, setLim] = useState('')
  const load = async () => { const d = await get('/api/usage'); setU(d); if (d?.limit_mb) setLim(d.limit_mb) }
  useEffect(() => { load() }, [])
  if (!u) return <div className="sub">…</div>
  const mx = Math.max(1, ...Object.values(u.days))
  return (
    <div>
      <div style={{ textAlign: 'center', margin: '10px 0' }}><div style={{ fontSize: 44, fontWeight: 700 }}>{u.month_mb} MB</div><div className="sub">is mahine · aaj {u.today_mb} MB</div></div>
      {!!u.limit_mb && <><div style={{ height: 12, borderRadius: 6, background: '#8883', overflow: 'hidden' }}><div style={{ height: '100%', width: Math.min(100, u.percent) + '%', background: u.percent >= 100 ? '#ff3b30' : u.percent >= 80 ? '#ff9500' : '#34c759' }} /></div><p className="sub" style={{ textAlign: 'center' }}>{u.percent}% of {u.limit_mb} MB</p></>}
      <div className="card"><div className="bars">{Object.entries(u.days).map(([d, v]) => <div key={d} title={`${d}: ${v} MB`} style={{ height: `${Math.max(2, v / mx * 100)}%` }} />)}</div></div>
      <H>Monthly package limit (MB)</H>
      <div style={{ display: 'flex', gap: 6 }}><input className="input" type="number" value={lim} onChange={(e) => setLim(e.target.value)} placeholder="e.g. 10000" /><button className="mini acc" onClick={async () => { await api('/api/usage', 'POST', { limit_mb: lim }); load() }}>Save</button></div>
      <button className="btn sec" onClick={async () => { await api('/api/usage', 'POST', { reset: true }); load() }}>Meter reset</button>
    </div>
  )
}
function Remote() {
  const [r, setR] = useState(null)
  const load = async () => setR(await get('/api/remote'))
  useEffect(() => { load() }, [])
  const set = async (b) => { const x = await api('/api/remote', 'POST', b); if (x.ok) setR(x.data) }
  if (!r) return <div className="sub">…</div>
  return (
    <div>
      <div className="list"><div className="row"><div className="main">Remote access<div className="sub">Ghar ke WiFi par, PIN ke saath</div></div><Tog v={r.on} on={(v) => set({ on: v })} /></div></div>
      {r.on && <>
        <H>Doosre phone ke browser me kholein</H>
        <div className="list">{r.urls.map((u) => <div key={u} className="row"><div className="main" style={{ fontWeight: 600, userSelect: 'all' }}>{u}</div></div>)}</div>
        <QR text={r.urls[0] || ''} />
        <p style={{ textAlign: 'center', fontSize: 36, letterSpacing: 6, fontWeight: 700, margin: '8px 0' }}>{r.pin}</p><p className="sub" style={{ textAlign: 'center' }}>PIN (kisi ko na batayein)</p>
        <button className="btn sec" onClick={() => set({ on: true, new_pin: true })}>Naya PIN</button>
        <p className="sub">Windows Firewall poochhe to "Private networks" allow karein.</p>
      </>}
    </div>
  )
}
function QR({ text, size = 200 }) {
  const [src, setSrc] = useState('')
  useEffect(() => { if (text) QRCode.toDataURL(text, { width: size, margin: 1 }).then(setSrc) }, [text])
  return src ? <div style={{ textAlign: 'center', margin: 12 }}><img src={src} alt="QR" style={{ borderRadius: 12, background: '#fff', padding: 8 }} /></div> : null
}
function Accounts() {
  const { toast, go } = useApp()
  const [si, setSi] = useState(null), [ac, setAc] = useState(null)
  useEffect(() => { get('/api/sim').then(setSi); get('/api/accounts').then(setAc) }, [])
  const g = ac?.android || []
  return (
    <div>
      <H>SIM</H><div className="list"><div className="row"><div className="ico" style={{ background: '#34c759' }}>💳</div><div className="main">{si ? si['Apna number'] : 'SIM info nahi mili'}<div className="sub">{si?.['SIM status']}</div></div></div></div>
      <H>Google (Play Store, Gmail, YouTube)</H>
      <div className="list">{g.length ? g.map((a) => <div key={a.name} className="row"><div className="ico" style={{ background: '#4285f4' }}>G</div><div className="main">{a.name}<div className="sub">{a.type}</div></div></div>) : <div className="row sub">Koi Google account nahi (ya Android band hai)</div>}</div>
      <button className="btn" onClick={() => droid('addaccount', {}, toast, go)}>＋ Google account add</button>
      <p className="sub">Sign-in Android ke andar hota hai, S7R-d password nahi dekhta.</p>
    </div>
  )
}

// ---------------- Display / Sounds / About / Connection ----------------
function Display() {
  const { ui, theme, saveUi } = useApp()
  const T = [['win11', 'Windows 11', 'Fluent · Mica (recommended)'], ['ios26', 'iOS latest', 'Liquid Glass'], ['android16', 'Android latest', 'Expressive'], ['ios', 'iOS classic', ''], ['android', 'Android classic', '']]
  return (
    <div>
      <H>Style</H>
      <div className="grid2">{T.map(([id, n, s]) => <button key={id} className="card" style={{ cursor: 'pointer', textAlign: 'left', outline: theme === id ? '3px solid var(--accent)' : 'none' }} onClick={() => saveUi({ theme: id })}><b>{n}</b><div className="sub">{s || ' '}</div></button>)}</div>
      <H>Accent color</H>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>{Object.entries(ACCENTS).map(([k, c]) => <button key={k} onClick={() => saveUi({ accent: k })} style={{ width: 40, height: 40, borderRadius: '50%', border: ui.accent === k ? '3px solid var(--text)' : '0', background: c, cursor: 'pointer' }} />)}</div>
      <H>Wallpaper</H>
      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>{Object.entries(WALLS).map(([k, w]) => <button key={k} onClick={() => saveUi({ wall: k })} title={k} style={{ width: 64, height: 100, borderRadius: 14, border: ui.wall === k ? '3px solid var(--accent)' : '1px solid var(--line)', background: w || 'var(--bg)', cursor: 'pointer', fontSize: 11 }}>{k === 'none' ? 'None' : ''}</button>)}</div>
      <H>Dark mode</H>
      <div className="seg">{[['auto', 'Auto'], ['on', 'ON'], ['off', 'OFF']].map(([k, l]) => <button key={k} className={(ui.dark || 'auto') === k ? 'on' : ''} onClick={() => saveUi({ dark: k })}>{l}</button>)}</div>
      <div className="list"><div className="row"><div className="main">🌙 Do not disturb<div className="sub">Incoming call par ghanti nahi bajegi</div></div><Tog v={ui.dnd} on={(v) => saveUi({ dnd: v })} /></div></div>
    </div>
  )
}
function Sounds() {
  const [s, setS] = useState(getSound())
  const up = (p) => { setSound(p); setS(getSound()) }
  return (
    <div>
      <H>Ringtone</H>
      <div className="list">{Object.entries(RINGTONES).map(([k, r]) => <div key={k} className="row" onClick={() => { up({ ring: k }); ringPreview(k) }}><div className="main">{r.name}</div>{s.ring === k && <b style={{ color: 'var(--accent)' }}>✓</b>}</div>)}</div>
      <div className="list" style={{ marginTop: 10 }}><div className="row"><div className="main">Volume</div><input type="range" min="0" max="100" value={s.ringVol} onChange={(e) => up({ ringVol: +e.target.value })} style={{ width: '50%' }} /></div>
        <div className="row"><div className="main">Test ring (3 sec)</div><button className="mini" onClick={() => { ringStart(); setTimeout(ringStop, 3000) }}>▶</button></div></div>
      <H>SMS tone</H>
      <div className="list">{Object.entries(SMSTONES).map(([k, r]) => <div key={k} className="row" onClick={() => { up({ sms: k }); smsTone(k) }}><div className="main">{r.name}</div>{s.sms === k && <b style={{ color: 'var(--accent)' }}>✓</b>}</div>)}
        <div className="row"><div className="main">SMS sound ON</div><Tog v={s.smsOn} on={(v) => up({ smsOn: v })} /></div></div>
      <H>Other sounds</H>
      <div className="list"><div className="row"><div className="main">Keypad tones (DTMF)</div><Tog v={s.keypad} on={(v) => up({ keypad: v })} /></div>
        <div className="row"><div className="main">Touch sounds</div><Tog v={s.ui} on={(v) => up({ ui: v })} /></div></div>
    </div>
  )
}
function About() {
  const { cfg, theme } = useApp()
  const [si, setSi] = useState(null)
  useEffect(() => { get('/api/sim').then(setSi) }, [])
  const rows = [['Device name', 'S7R-d [PHONE-PC]'], ['Version', cfg.version || '3.2'], ['Style', theme], ['Platform', cfg.windows ? 'Windows (AT backend)' : 'Linux (HFP backend)'], ...(si ? ['Apna number', 'IMEI', 'Phone', 'ICCID (SIM serial)'].map((k) => [k, si[k]]) : [])]
  return <div className="list">{rows.map(([k, v]) => <div key={k} className="row"><div className="main">{k}</div><div className="sub" style={{ userSelect: 'all' }}>{v}</div></div>)}</div>
}
function Connection() {
  const { cfg, reloadCfg, toast, saveUi } = useApp()
  const [addr, setAddr] = useState(cfg.phone_addr || ''), [at, setAt] = useState(cfg.at_port || '')
  return (
    <div>
      <H>{cfg.windows ? 'Phone ka Bluetooth COM port' : 'Phone ka Bluetooth address'}</H>
      <input className="input" value={addr} onChange={(e) => setAddr(e.target.value)} placeholder={cfg.windows ? 'COM5' : 'AA:BB:CC:DD:EE:FF'} />
      {!cfg.windows && <><H>SIM features serial port (optional)</H><input className="input" value={at} onChange={(e) => setAt(e.target.value)} placeholder="/dev/rfcomm0" /></>}
      <button className="btn" onClick={async () => { await api('/api/config', 'POST', { phone_addr: addr, at_port: at }); reloadCfg(); toast('Saved') }}>Save</button>
      {cfg.windows && <button className="btn sec" onClick={() => saveUi({ wizardDone: false }).then(() => api('/api/config', 'POST', { phone_addr: '' })).then(reloadCfg)}>🔧 Setup wizard dobara</button>}
    </div>
  )
}

// ---------------- Mini apps ----------------
function Camera() {
  const v = useRef(), [stream, setStream] = useState(null), [shots, setShots] = useState([]), [err, setErr] = useState(null)
  useEffect(() => { let s; navigator.mediaDevices?.getUserMedia({ video: true }).then((x) => { s = x; setStream(x); v.current.srcObject = x }).catch(() => setErr('Camera nahi mila / permission nahi')); return () => s?.getTracks().forEach((t) => t.stop()) }, [])
  const snap = () => { const c = document.createElement('canvas'); c.width = v.current.videoWidth; c.height = v.current.videoHeight; c.getContext('2d').drawImage(v.current, 0, 0); const u = c.toDataURL('image/jpeg', .92); const a = document.createElement('a'); a.href = u; a.download = `S7R-d_${Date.now()}.jpg`; a.click(); setShots((s) => [u, ...s]) }
  return <div>{err && <div className="card sub">{err}</div>}<video ref={v} autoPlay playsInline /><button className="btn" onClick={snap} disabled={!stream}>📸 Photo</button><div className="grid2" style={{ gridTemplateColumns: 'repeat(3,1fr)' }}>{shots.map((s, i) => <img key={i} src={s} style={{ width: '100%', borderRadius: 10 }} />)}</div></div>
}
function Calc() {
  const [x, setX] = useState('0')
  const k = ['C', '±', '%', '÷', '7', '8', '9', '×', '4', '5', '6', '−', '1', '2', '3', '+', '0', '.', '⌫', '=']
  const press = (b) => setX((cx) => {
    if (b === 'C') return '0'; if (b === '⌫') return cx.length > 1 ? cx.slice(0, -1) : '0'
    if (b === '=') { try { const expr = cx.replace(/×/g, '*').replace(/÷/g, '/').replace(/−/g, '-').replace(/%/g, '/100'); if (!/^[\d+\-*/.() ]+$/.test(expr)) return 'Error'; return String(+Function('"use strict";return (' + expr + ')')().toFixed(10)) } catch { return 'Error' } }
    if (b === '±') return cx.startsWith('-') ? cx.slice(1) : '-' + cx
    return (cx === '0' || cx === 'Error') && !'÷×−+.%'.includes(b) ? b : cx + b
  })
  return <div><div style={{ fontSize: 50, textAlign: 'right', padding: '24px 8px', fontWeight: 300, wordBreak: 'break-all' }}>{x}</div>
    <div className="calc">{k.map((b) => <button key={b} onClick={() => press(b)} style={{ background: '÷×−+='.includes(b) ? '#ff9500' : 'C±%'.includes(b) ? '#a5a5a5' : '#333', color: 'C±%'.includes(b) ? '#000' : '#fff' }}>{b}</button>)}</div></div>
}
function Clock() {
  const [now, setNow] = useState(new Date()), [sw, setSw] = useState({ on: false, t0: 0, acc: 0 }), [al, setAl] = useState(localStorage.s7rdAlarm || ''), [tm, setTm] = useState(5), [tEnd, setTEnd] = useState(null)
  useEffect(() => { const t = setInterval(() => setNow(new Date()), 100); return () => clearInterval(t) }, [])
  useEffect(() => {
    const hm = now.toTimeString().slice(0, 5)
    if (al && hm === al && now.getSeconds() === 0) { ringStart(); setTimeout(ringStop, 15000) }
    if (tEnd && Date.now() >= tEnd) { setTEnd(null); ringStart(); setTimeout(ringStop, 10000) }
  }, [now])
  const ms = sw.acc + (sw.on ? Date.now() - sw.t0 : 0)
  return <div>
    <div style={{ textAlign: 'center', fontSize: 60, fontWeight: 200 }}>{now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</div>
    <div className="sub" style={{ textAlign: 'center' }}>{now.toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</div>
    <H>Stopwatch</H><div className="list"><div className="row"><div className="main" style={{ fontSize: 28, fontVariantNumeric: 'tabular-nums' }}>{Math.floor(ms / 60000)}:{String(Math.floor(ms / 1000) % 60).padStart(2, '0')}.{Math.floor(ms / 100) % 10}</div>
      <button className="mini acc" onClick={() => setSw(sw.on ? { ...sw, on: false, acc: sw.acc + Date.now() - sw.t0 } : { ...sw, on: true, t0: Date.now() })}>{sw.on ? 'Stop' : 'Start'}</button><button className="mini" onClick={() => setSw({ on: false, t0: 0, acc: 0 })}>Reset</button></div></div>
    <H>Timer</H><div className="list"><div className="row"><input className="input" type="number" value={tm} onChange={(e) => setTm(e.target.value)} style={{ width: 90 }} /> min
      <div className="main" style={{ textAlign: 'right' }}>{tEnd ? Math.ceil((tEnd - Date.now()) / 1000) + 's' : ''}</div><button className="mini acc" onClick={() => setTEnd(tEnd ? null : Date.now() + tm * 60000)}>{tEnd ? 'Cancel' : 'Start'}</button></div></div>
    <H>Alarm</H><div className="list"><div className="row"><input className="input" type="time" value={al} onChange={(e) => { setAl(e.target.value); localStorage.s7rdAlarm = e.target.value }} /><button className="mini" onClick={() => { setAl(''); localStorage.s7rdAlarm = ''; ringStop() }}>Off</button></div></div>
    <p className="sub">Alarm ke liye app khuli rehni chahiye.</p>
  </div>
}
function Notes() {
  const [n, setN] = useState(() => JSON.parse(localStorage.notes || '[]')), [t, setT] = useState('')
  const save = (x) => { setN(x); localStorage.notes = JSON.stringify(x) }
  return <div><textarea className="input" rows="4" value={t} onChange={(e) => setT(e.target.value)} placeholder="Naya note…" /><button className="btn" onClick={() => { if (t.trim()) { save([t.trim(), ...n]); setT('') } }}>Save</button>
    <div className="list">{n.map((x, i) => <div key={i} className="row"><div className="main" style={{ whiteSpace: 'pre-wrap' }}>{x}</div><button className="mini" onClick={() => navigator.clipboard?.writeText(x)}>📋</button><button className="mini" onClick={() => save(n.filter((_, j) => j !== i))}>🗑</button></div>)}</div></div>
}
function Recorder() {
  const [rec, setRec] = useState(null), [clips, setClips] = useState([]), [err, setErr] = useState(null)
  const start = async () => { try { const s = await navigator.mediaDevices.getUserMedia({ audio: true }); const r = new MediaRecorder(s); const ch = []; r.ondataavailable = (e) => ch.push(e.data); r.onstop = () => { s.getTracks().forEach((t) => t.stop()); setClips((c) => [{ url: URL.createObjectURL(new Blob(ch, { type: 'audio/webm' })), t: new Date().toLocaleTimeString() }, ...c]) }; r.start(); setRec(r) } catch { setErr('Mic nahi mila / permission nahi') } }
  return <div style={{ textAlign: 'center' }}>{err && <div className="card sub">{err}</div>}
    <button onClick={() => (rec ? (rec.stop(), setRec(null)) : start())} style={{ width: 110, height: 110, borderRadius: '50%', border: 0, background: rec ? '#ff3b30' : 'var(--accent)', color: '#fff', fontSize: 40, margin: 24, cursor: 'pointer' }}>{rec ? '■' : '🎙'}</button>
    <div className="sub">{rec ? 'Recording…' : 'Dabayein aur bolein'}</div>
    <div className="list" style={{ marginTop: 14, textAlign: 'left' }}>{clips.map((c, i) => <div key={i} className="row"><div className="main">{c.t}</div><audio src={c.url} controls style={{ height: 32 }} /><a className="mini" href={c.url} download={`S7R-d_${i}.webm`}>⬇</a></div>)}</div></div>
}
function Flash() { return <div onClick={() => document.documentElement.requestFullscreen?.()} style={{ position: 'absolute', inset: 0, background: '#fff', display: 'grid', placeItems: 'center', color: '#999' }}>Click = full screen torch</div> }
function QrMaker() {
  const [t, setT] = useState('https://'), [ws, setWs] = useState(''), [wp, setWp] = useState('')
  return <div><input className="input" value={t} onChange={(e) => setT(e.target.value)} placeholder="Text ya link" /><QR text={t} size={240} />
    <H>WiFi QR (doosre phone scan karke judein)</H><input className="input" placeholder="WiFi naam" value={ws} onChange={(e) => setWs(e.target.value)} /><input className="input" placeholder="Password" value={wp} onChange={(e) => setWp(e.target.value)} />
    {ws && <QR text={`WIFI:T:WPA;S:${ws};P:${wp};;`} size={240} />}</div>
}
function Units() {
  const U = { 'km → mile': (v) => v * 0.621371, 'mile → km': (v) => v / 0.621371, 'kg → lb': (v) => v * 2.20462, 'lb → kg': (v) => v / 2.20462, '°C → °F': (v) => v * 9 / 5 + 32, '°F → °C': (v) => (v - 32) * 5 / 9, 'inch → cm': (v) => v * 2.54, 'feet → m': (v) => v * 0.3048, 'marla → sq ft': (v) => v * 225, 'kanal → marla': (v) => v * 20, 'tola → gram': (v) => v * 11.664, 'MB → GB': (v) => v / 1024 }
  const [v, setV] = useState(1)
  return <div><input className="input" type="number" value={v} onChange={(e) => setV(+e.target.value)} /><div className="list" style={{ marginTop: 8 }}>{Object.entries(U).map(([k, f]) => <div key={k} className="row"><div className="main">{k}</div><b>{+f(v).toFixed(4)}</b></div>)}</div></div>
}

export const PAGES = {
  sim: { title: 'SIM card', C: Sim }, internet: { title: 'Network & internet', C: Internet }, doctor: { title: 'Doctor', C: Doctor },
  block: { title: 'Blocked numbers', C: Block }, usage: { title: 'Data usage', C: Usage }, remote: { title: 'Remote access', C: Remote },
  accounts: { title: 'Accounts', C: Accounts }, display: { title: 'Display & themes', C: Display }, sounds: { title: 'Sounds', C: Sounds },
  about: { title: 'About phone', C: About }, connection: { title: 'Phone connection', C: Connection },
  contact: { title: 'Contact', C: ContactEdit }, chat: { title: 'Chat', C: ChatPage, bare: true },
  camera: { title: 'Camera', C: Camera }, calc: { title: 'Calculator', C: Calc }, clock: { title: 'Clock', C: Clock }, notes: { title: 'Notes', C: Notes },
  recorder: { title: 'Voice Recorder', C: Recorder }, flash: { title: 'Screen Light', C: Flash }, qr: { title: 'QR Maker', C: QrMaker }, units: { title: 'Unit Converter', C: Units },
}
