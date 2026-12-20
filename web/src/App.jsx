import { useEffect, useMemo, useRef, useState, useCallback } from 'react'
import { Ctx, isCode, fmtDur } from './ctx.js'
import { api, get, useEvents } from './api.js'
import { ringStart, ringStop, smsTone, click } from './sounds.js'
import { IPhone, IMsg, IUser, IApps, ISet, IStore, IMaster, IEnd, FPhone, FChat, FPeople, FApps, FStore, FHealth, FSettings, FSearch, FBack, FBattery, FSignal, FBell, FDevice, FMic, FSpeaker, FPause, FAdd, FMerge, FDial } from './icons.jsx'
import { initials } from './ctx.js'
import Phone, { Dialer } from './screens/Phone.jsx'
import Messages from './screens/Messages.jsx'
import Contacts from './screens/Contacts.jsx'
import Apps from './screens/Apps.jsx'
import Store from './screens/Store.jsx'
import Master from './screens/Master.jsx'
import Settings from './screens/Settings.jsx'
import { PAGES } from './screens/Pages.jsx'

export const ACCENTS = { win: '#0067c0', blue: '#007aff', purple: '#7c3aed', green: '#16a34a', orange: '#f97316', pink: '#ec4899', red: '#ef4444', teal: '#0d9488', amber: '#8b5000' }
export const WALLS = {
  aurora: 'radial-gradient(120% 80% at 10% 0%,#ffd1e8 0,transparent 55%),radial-gradient(120% 90% at 100% 30%,#b9d7ff 0,transparent 60%),radial-gradient(100% 70% at 30% 100%,#c8f5e1 0,transparent 60%),#eef1f8',
  night: 'radial-gradient(120% 80% at 10% 0%,#4b1d3f 0,transparent 55%),radial-gradient(120% 90% at 100% 30%,#16325c 0,transparent 60%),radial-gradient(100% 70% at 30% 100%,#0f3b2e 0,transparent 60%),#05060a',
  sunset: 'linear-gradient(160deg,#ff9a8b 0%,#ff6a88 45%,#ff99ac 100%)',
  ocean: 'linear-gradient(160deg,#2193b0,#6dd5ed)',
  forest: 'linear-gradient(160deg,#134e5e,#71b280)',
  mono: 'linear-gradient(160deg,#232526,#414345)',
  sand: 'linear-gradient(160deg,#fdf8f4,#f6e6d8)',
  mica: 'var(--mica)',
  none: '',
}
const DEFAULT_ACCENT = { win11: 'win', ios26: 'blue', android16: 'amber', ios: 'blue', android: 'purple' }
const NAV = [
  ['phone', 'Phone', IPhone], ['msgs', 'Messages', IMsg], ['contacts', 'Contacts', IUser],
  ['apps', 'Apps', IApps], ['store', 'Store', IStore], ['master', 'Master', IMaster], ['set', 'Settings', ISet],
]
const FNAV = [
  ['phone', 'Calls', FPhone], ['msgs', 'Messages', FChat], ['contacts', 'Contacts', FPeople],
  ['apps', 'Apps', FApps], ['store', 'Store', FStore], ['master', 'Phone Master', FHealth],
]
const MOBILE_NAV = ['phone', 'msgs', 'contacts', 'apps', 'set']

function useWidth() {
  const [w, setW] = useState(window.innerWidth)
  useEffect(() => { const f = () => setW(window.innerWidth); window.addEventListener('resize', f); return () => window.removeEventListener('resize', f) }, [])
  return w
}

export default function App() {
  const [cfg, setCfg] = useState(null)
  const [st, setSt] = useState({ modems: [], calls: [], network: {} })
  const [tab, setTab] = useState('phone')
  const [pages, setPages] = useState([])          // sub-page stack: [{id, props}]
  const [toastMsg, setToast] = useState(null)
  const [dlg, setDlg] = useState(null)            // {title,text,session}
  const [contacts, setContacts] = useState([])
  const [histTick, setHistTick] = useState(0)
  const [callStart, setCallStart] = useState(null)
  const [now, setNow] = useState(Date.now())
  const lastCalls = useRef([])
  const width = useWidth()
  
  const ui = cfg?.ui || {}
  const theme = ui.theme || cfg?.theme || 'win11'
  const fluent = theme === 'win11'
  const [sysDark, setSysDark] = useState(window.matchMedia('(prefers-color-scheme: dark)').matches)
  useEffect(() => { const m = window.matchMedia('(prefers-color-scheme: dark)'); const f = (e) => setSysDark(e.matches); m.addEventListener('change', f); return () => m.removeEventListener('change', f) }, [])
  const dark = ui.dark === 'on' || ((ui.dark || 'auto') === 'auto' && sysDark)
  const accent = ACCENTS[ui.accent || DEFAULT_ACCENT[theme]] || ACCENTS.blue
  const wallKey = ui.wall || (theme === 'ios26' ? (dark ? 'night' : 'aurora') : theme === 'win11' ? 'mica' : 'none')
  const desktop = width >= 1200
  const fmode = width >= 1200 ? 'wide' : width >= 760 ? 'compact' : 'narrow'

  const toast = useCallback((m) => { setToast(m); clearTimeout(window.__tt); window.__tt = setTimeout(() => setToast(null), 3200) }, [])
  const saveUi = useCallback(async (patch) => {
    setCfg((c) => ({ ...c, ui: { ...(c?.ui || {}), ...patch } }))
    await api('/api/config', 'POST', { ui: patch, ...(patch.theme ? { theme: patch.theme } : {}) })
  }, [])
  const reloadCfg = useCallback(async () => { const c = await get('/api/config'); if (c) setCfg(c) }, [])
  const reloadContacts = useCallback(async () => { const l = await get('/api/contacts/local'); if (l) setContacts(l) }, [])
  useEffect(() => { reloadCfg(); reloadContacts() }, [reloadCfg, reloadContacts])
  // v4: naya Windows 11 (Fluent) look sab ke liye default; Settings > Display se purana style wapas
  useEffect(() => { if (cfg && !cfg.ui?.v4) saveUi({ theme: 'win11', accent: 'win', wall: 'mica', v4: true }) }, [cfg, saveUi])
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t) }, [])

  // realtime
  useEvents({
    status: (d) => setSt(d),
    sms: () => { smsTone(); },
    otp: (e) => toast(`🔑 OTP ${e.code} copy ho gaya (${e.from})`),
    history: () => setHistTick((x) => x + 1),
    notify: (e) => { if (!/^OTP/.test(e.title)) toast(`${e.title}: ${e.body}`) },
  })

  const calls = st.calls || []
  const incoming = calls.find((c) => c.state === 'incoming' && !c.blocked)
  const active = calls.find((c) => ['active', 'dialing', 'alerting', 'held'].includes(c.state))
  useEffect(() => { if (incoming && !ui.dnd) ringStart(); else ringStop() }, [incoming?.path, ui.dnd])
  useEffect(() => {
    if (active?.state === 'active' && !callStart) setCallStart(Date.now())
    if (!calls.length && lastCalls.current.length) { setCallStart(null); setHistTick((x) => x + 1) }
    lastCalls.current = calls
  }, [calls])

  const nameOf = useCallback((n) => {
    if (!n) return 'Unknown'
    const d = n.replace(/\D/g, '').slice(-10)
    const c = contacts.find((c) => c.numbers.some((x) => x.replace(/\D/g, '').slice(-10) === d))
    return c ? c.name : n
  }, [contacts])

  const runCode = useCallback(async (code) => {
    setDlg({ title: code, text: 'Chal raha hai…', session: false })
    const r = await api('/api/mmi', 'POST', { code })
    setDlg(r.ok ? r.data : { title: code, text: r.error, session: false })
  }, [])
  const dial = useCallback((n) => {
    if (!n) return
    if (isCode(n)) return runCode(n)
    click(); api('/api/dial', 'POST', { number: n }).then((r) => !r.ok && toast(r.error))
  }, [runCode, toast])
  const open = useCallback((id, props = {}) => setPages((p) => [...p, { id, props }]), [])
  const back = useCallback(() => setPages((p) => p.slice(0, -1)), [])
  const go = useCallback((t) => { click(); setPages([]); setTab(t) }, [])

  const value = { cfg, ui, theme, fluent, tab, st, contacts, setContacts, reloadContacts, reloadCfg, saveUi, toast, dial, runCode, open, back, go, nameOf, histTick, desktop, accent, dark, setDlg }
  const vars = { '--accent': accent, '--accent-soft': `color-mix(in srgb, ${accent} 20%, transparent)`, '--accent-ink': `color-mix(in srgb, ${accent} 75%, ${dark ? 'white' : 'black'})`, '--accent-ink2': accent, '--wall': WALLS[wallKey] || WALLS.mono }

  if (!cfg) return <div className="boot"><div className="boot-logo">S7</div><div className="boot-ring" /></div>

  const screens = { phone: <Phone />, msgs: <Messages />, contacts: <Contacts />, apps: <Apps />, store: <Store />, master: <Master />, set: <Settings /> }
  const top = pages[pages.length - 1]
  const Page = top && PAGES[top.id]
  const net = st.network || {}
  const bars = '▂▄▆█'.slice(0, Math.max(1, Math.ceil((net.strength || 0) / 25)))
  const statusBar = (
    <div className="bar">
      <span>{new Date(now).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
      <span>{st.modems?.length ? `${net.operator || ''} ${bars} ${st.battery != null ? st.battery + '%🔋' : ''}` : 'No phone'}{ui.dnd ? ' 🌙' : ''}</span>
    </div>
  )

  const overlays = (
    <>
      {incoming && (fluent
        ? <IncomingToast call={incoming} name={nameOf(incoming.number)} />
        : <div className="ov callov">
          <div className="st" style={{ margin: 0 }}>Incoming call</div>
          <div className="who" style={{ marginTop: 8 }}>{nameOf(incoming.number)}</div>
          <div className="sub" style={{ color: '#fffa' }}>{incoming.number}</div>
          <div className="acts">
            <div className="cg"><button className="callbtn end" onClick={() => api('/api/hangup', 'POST', {})}><IEnd /></button>Decline</div>
            <div className="cg"><button className="callbtn" onClick={() => api('/api/answer', 'POST', { path: incoming.path })}><IPhone /></button>Accept</div>
          </div>
        </div>)}
      {!incoming && active && !(fluent && fmode === 'wide') && <InCall calls={calls} active={active} callStart={callStart} />}
      {dlg && <UssdDialog dlg={dlg} setDlg={setDlg} />}
      {cfg.windows && !cfg.phone_addr && !ui.wizardDone && <Wizard />}
      {toastMsg && <div className="toast">{fluent && <div className="toast-h"><span className="applogo sm">S7</span>S7R-d Phone</div>}{toastMsg}</div>}
    </>
  )

  if (fluent) {
    const navItems = fmode === 'narrow' ? FNAV.filter(([id]) => MOBILE_NAV.includes(id)).concat([['set', 'Settings', FSettings]]) : FNAV
    const crumb = (NAV.find(([id]) => id === tab) || [])[1]
    return (
      <Ctx.Provider value={value}>
        <div className={`root t-win11 ${dark ? 'dark' : ''}`} style={vars}>
          <div className={`shell fluent f-${fmode} ${wallKey !== 'none' ? 'wall-on' : ''}`}>
            <TitleBar st={st} now={now} />
            <div className="fbody">
              {fmode !== 'narrow' && (
                <nav className="navpane">
                  {fmode === 'wide' && <DeviceCard st={st} />}
                  {navItems.map(([id, label, Ico]) => <button key={id} title={label} className={`nv ${tab === id && !pages.length ? 'on' : tab === id ? 'half' : ''}`} onClick={() => go(id)}><Ico /><span>{label}</span></button>)}
                  <div style={{ flex: 1 }} />
                  <button title="Settings" className={`nv ${tab === 'set' && !pages.length ? 'on' : tab === 'set' ? 'half' : ''}`} onClick={() => go('set')}><FSettings /><span>Settings</span></button>
                </nav>
              )}
              <main className="layer">
                {screens[tab]}
                {Page && (Page.bare ? <div className="ov page"><Page.C {...top.props} /></div> :
                  <div className="ov page">
                    <div className="hdr"><button className="backbtn" onClick={back} title="Back"><FBack /></button>
                      <span className="crumb"><span className="c1" onClick={() => setPages([])}>{crumb}</span><span className="sep">›</span><span>{Page.title}</span></span></div>
                    <div className="screen"><div className="pagebody"><Page.C {...top.props} /></div></div>
                  </div>)}
              </main>
              {fmode === 'wide' && (
                <aside className="callpane">
                  {!incoming && active ? <InCall calls={calls} active={active} callStart={callStart} inline /> : <>
                    <div className="pane-h"><FDial /> Dialpad</div>
                    <div className="compact"><Dialer /></div>
                  </>}
                </aside>
              )}
            </div>
            {fmode === 'narrow' && (
              <nav className="nav">{navItems.map(([id, label, Ico]) => <button key={id} className={tab === id ? 'on' : ''} onClick={() => go(id)}><Ico />{label}</button>)}</nav>
            )}
            {overlays}
          </div>
        </div>
      </Ctx.Provider>
    )
  }

  return (
    <Ctx.Provider value={value}>
      <div className={`root t-${theme} ${dark ? 'dark' : ''}`} style={vars}>
        <div className={`shell ${desktop ? 'desktop' : 'mobile'} ${wallKey !== 'none' ? 'wall-on' : ''}`}>
          {desktop && (
            <div className="side">
              <div className="brand">S7R-d</div><div className="sub" style={{ padding: '0 12px 14px' }}>[PHONE-PC] v3</div>
              {NAV.map(([id, label, Ico]) => <button key={id} className={`sb ${tab === id && !pages.length ? 'on' : ''}`} onClick={() => go(id)}><Ico />{label}</button>)}
              <div style={{ marginTop: 'auto' }} className="sub">{st.modems?.length ? '🟢 ' + st.modems[0].name : '🔴 Phone connected nahi'}</div>
            </div>
          )}
          <div className={desktop ? 'mainc' : ''} style={desktop ? {} : { display: 'contents' }}>
            {statusBar}
            {screens[tab]}
            {!desktop && (
              <nav className="nav">
                {NAV.filter(([id]) => MOBILE_NAV.includes(id)).map(([id, label, Ico]) => <button key={id} className={tab === id ? 'on' : ''} onClick={() => go(id)}><Ico />{label}</button>)}
              </nav>
            )}
            {Page && (Page.bare ? <div className="ov page"><Page.C {...top.props} /></div> :
              <div className="ov page"><div className="hdr"><button onClick={back}>‹</button><span style={{ flex: 1 }}>{Page.title}</span></div><div className="screen" style={{ paddingTop: 12 }}><Page.C {...top.props} /></div></div>)}
          </div>
          {desktop && <div className="rightp"><div className="hdr" style={{ background: 'none' }}>Dialer</div><div className="compact" style={{ overflowY: 'auto', padding: '0 12px' }}><Dialer /></div></div>}

          {overlays}
        </div>
      </div>
    </Ctx.Provider>
  )
}

function InCall({ calls, active, callStart, inline }) {
  const [muted, setMuted] = useState(false), [pad, setPad] = useState(false), [spk, setSpk] = useState(true)
  const { nameOf, toast, fluent } = useAppLocal()
  const secs = callStart ? Math.floor((Date.now() - callStart) / 1000) : 0
  const who = calls.filter((c) => c.state !== 'incoming').map((c) => nameOf(c.number)).join(' & ')
  const B = ({ on, ic, em, label, onClick }) => <div className="cg"><button className={on ? 'act' : ''} onClick={onClick}>{fluent ? ic : em}</button>{label}</div>
  return (
    <div className={`ov callov ${inline ? 'inline' : ''}`}>
      {fluent && <div className="bigav">{initials(who)}</div>}
      <div className="who">{who}</div>
      <div className="st">{active.state === 'active' ? fmtDur(secs) : active.state === 'held' ? 'On hold' : 'Calling…'}</div>
      {pad ? (
        <div className="pad" style={{ margin: '10px 0 20px' }}>{[...'123456789*0#'].map((k) => <button key={k} className="key inkey" onClick={() => api('/api/dtmf', 'POST', { tones: k })}>{k}</button>)}</div>
      ) : (
        <div className="cgrid">
          <B on={muted} ic={<FMic />} em="🎙" label="Mute" onClick={() => { setMuted(!muted); api('/api/mute', 'POST', { muted: !muted }) }} />
          <B ic={<FDial />} em="⌗" label="Keypad" onClick={() => setPad(true)} />
          <B on={!spk} ic={<FSpeaker />} em="🔊" label="Speaker" onClick={() => { setSpk(!spk); api('/api/volume', 'POST', { value: spk ? 30 : 80 }) }} />
          <B ic={<FPause />} em="⏸" label="Hold / swap" onClick={() => api('/api/hold', 'POST')} />
          <B ic={<FAdd />} em="＋" label="Add call" onClick={() => { api('/api/hold', 'POST'); toast('Naya number dial karein, pehli call hold par') }} />
          <B ic={<FMerge />} em="⇄" label="Merge" onClick={() => api('/api/merge', 'POST')} />
        </div>
      )}
      {pad && <button className="mini" style={{ marginBottom: 16 }} onClick={() => setPad(false)}>Hide keypad</button>}
      <button className="callbtn end" onClick={() => api('/api/hangup', 'POST', {})}><IEnd />{fluent && <span>End call</span>}</button>
    </div>
  )
}

function IncomingToast({ call, name }) {
  return (
    <div className="incoming">
      <div className="toast-h"><span className="applogo sm">S7</span>S7R-d Phone · Incoming call</div>
      <div className="inc-body"><div className="av lg">{initials(name)}</div><div><div className="inc-name">{name}</div><div className="sub">{call.number}</div></div></div>
      <div className="inc-acts">
        <button className="fbtn accept" onClick={() => api('/api/answer', 'POST', { path: call.path })}><IPhone /> Accept</button>
        <button className="fbtn decline" onClick={() => api('/api/hangup', 'POST', {})}><IEnd /> Decline</button>
      </div>
    </div>
  )
}

function TitleBar({ st, now }) {
  const { contacts, dial, open, ui, saveUi } = useAppLocal()
  const [q, setQ] = useState(''), [focus, setFocus] = useState(false)
  const net = st.network || {}, connected = !!st.modems?.length
  const hits = q.length >= 2 ? contacts.filter((c) => c.name.toLowerCase().includes(q.toLowerCase()) || c.numbers.some((n) => n.replace(/\D/g, '').includes(q.replace(/\D/g, '') || '\u0000'))).slice(0, 6) : []
  const isNum = /^[+\d*#][\d*#\s-]{2,}$/.test(q)
  const pick = (fn) => { fn(); setQ(''); setFocus(false) }
  return (
    <header className="titlebar">
      <div className="tb-app"><span className="applogo">S7</span><span className="tb-name">S7R-d Phone</span><span className="tb-tag">PHONE-PC</span></div>
      <div className="tb-search">
        <FSearch className="si" />
        <input placeholder="Contacts ya number search karein" value={q} onChange={(e) => setQ(e.target.value)} onFocus={() => setFocus(true)} onBlur={() => setTimeout(() => setFocus(false), 150)}
          onKeyDown={(e) => { if (e.key === 'Enter') { if (isNum) pick(() => dial(q.replace(/[\s-]/g, ''))); else if (hits[0]) pick(() => open('contact', { c: hits[0] })) } if (e.key === 'Escape') setQ('') }} />
        {focus && (hits.length > 0 || isNum) && (
          <div className="flyout">
            {isNum && <div className="fo-row" onMouseDown={() => pick(() => dial(q.replace(/[\s-]/g, '')))}><span className="fo-ic"><FPhone /></span><div className="main">Call {q}</div></div>}
            {hits.map((c) => (
              <div key={c.name} className="fo-row" onMouseDown={() => pick(() => open('contact', { c }))}>
                <div className="av sm">{initials(c.name)}</div><div className="main">{c.name}<div className="sub">{c.numbers[0]}</div></div>
                <button className="ibtn" title="Call" onMouseDown={(e) => { e.stopPropagation(); pick(() => dial(c.numbers[0])) }}><FPhone /></button>
                <button className="ibtn" title="Message" onMouseDown={(e) => { e.stopPropagation(); pick(() => open('chat', { num: c.numbers[0] })) }}><FChat /></button>
              </div>))}
          </div>)}
      </div>
      <div className="tb-status">
        <button className={`ibtn ${ui.dnd ? 'on' : ''}`} title={ui.dnd ? 'Do not disturb ON' : 'Do not disturb'} onClick={() => saveUi({ dnd: !ui.dnd })}><FBell /></button>
        <div className={`pill ${connected ? 'ok' : 'off'}`} title={connected ? st.modems[0].name : 'Phone connected nahi'}>
          <span className="dot" />{connected ? (net.operator || st.modems[0].name) : 'Not connected'}
          {connected && <><FSignal /><span>{net.strength != null ? Math.round(net.strength) + '%' : ''}</span></>}
          {st.battery != null && <><FBattery /><span>{st.battery}%</span></>}
        </div>
        <span className="tb-time">{new Date(now).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
      </div>
    </header>
  )
}

function DeviceCard({ st }) {
  const { open } = useAppLocal()
  const connected = !!st.modems?.length, net = st.network || {}
  return (
    <div className="devcard" onClick={() => open('connection')} title="Phone connection">
      <div className="dev-img"><FDevice /></div>
      <div style={{ minWidth: 0 }}>
        <div className="dev-name">{connected ? st.modems[0].name : 'Mera phone'}</div>
        <div className="sub"><span className={`dot ${connected ? 'ok' : 'off'}`} />{connected ? 'Connected' : 'Connected nahi'}</div>
        {connected && <div className="dev-meter"><span style={{ width: (net.strength || 0) + '%' }} /></div>}
      </div>
    </div>
  )
}

import { useApp as useAppLocal } from './ctx.js'

function UssdDialog({ dlg, setDlg }) {
  const [txt, setTxt] = useState('')
  const send = async () => {
    if (!txt) return
    setDlg({ ...dlg, text: 'Bheja ja raha hai…', session: false })
    const r = await api('/api/ussd/reply', 'POST', { text: txt }); setTxt('')
    setDlg(r.ok ? { title: dlg.title, ...r.data } : { title: 'Error', text: r.error, session: false })
  }
  const close = () => { if (dlg.session) api('/api/ussd/cancel', 'POST'); setDlg(null) }
  return (
    <div className="ov dlg"><div className="box">
      <div style={{ fontWeight: 600, fontSize: 18 }}>{dlg.title}</div>
      <pre>{dlg.text}</pre>
      {dlg.session && <input className="input" autoFocus value={txt} onChange={(e) => setTxt(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && send()} placeholder="Jawab likhein (e.g. 1)" />}
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 8 }}>
        <button className="mini" onClick={close}>{dlg.session ? 'Cancel' : 'OK'}</button>
        {dlg.session && <button className="mini acc" onClick={send}>Send</button>}
      </div>
    </div></div>
  )
}

function Wizard() {
  const { saveUi, reloadCfg } = useAppLocal()
  const [step, setStep] = useState(0), [scan, setScan] = useState(''), [net, setNet] = useState(''), [busy, setBusy] = useState(false)
  const doScan = async () => {
    setBusy(true); setScan('Phone dhoondh raha hoon, COM port bana raha hoon… (1 minute tak)')
    const r = await api('/api/setup/scan', 'POST', {})
    setScan(r.ok ? (r.data.chosen ? `✅ Phone mil gaya: ${r.data.chosen}\n${r.data.msg}` : '❌ ' + r.data.msg) : 'Error: ' + r.error)
    setBusy(false); reloadCfg()
  }
  const doNet = async () => { setBusy(true); setNet('Ban raha hai…'); const r = await api('/api/setup/internet', 'POST', {}); setNet(r.ok ? '✅ ' + r.data : '⚠ ' + r.error + '\n(Fast 4G mode phir bhi chalega)'); setBusy(false) }
  const steps = [
    { t: 'Phone pair karein', d: 'Keypad phone me Bluetooth ON aur visible rakhein. Phir Windows Bluetooth settings me "Add device" se apna phone chunein.', a: ['Bluetooth settings kholo', () => api('/api/setup/bluetooth', 'POST', {})] },
    { t: 'Phone dhoondo + COM port', d: 'S7R-d paired phone dhoondh kar calls aur SMS ke liye COM port khud set karega.', a: ['Auto setup chalao', doScan], res: scan },
    { t: 'Mobile data', d: 'Phone ke data ko laptop par internet ke liye set karein. Poori 4G speed ke liye phone ka WiFi hotspot ON karke Settings > Network > Fast 4G use karein.', a: ['Internet setup', doNet], res: net },
  ]
  const S = steps[step]
  return (
    <div className="ov wiz">
      <div className="wiz-card">
        <div className="wiz-side">
          <div className="tb-app"><span className="applogo">S7</span><span className="tb-name">S7R-d setup</span></div>
          {steps.map((x, i) => <div key={i} className={`wstep ${i === step ? 'on' : i < step ? 'done' : ''}`} onClick={() => setStep(i)}><span className="wnum">{i < step ? '✓' : i + 1}</span>{x.t}</div>)}
        </div>
        <div className="wiz-main">
          <div className="sub">Step {step + 1} of 3</div>
          <h2>{S.t}</h2>
          <p>{S.d}</p>
          <button className="btn" disabled={busy} onClick={S.a[1]}>{busy ? 'Chal raha hai…' : S.a[0]}</button>
          {S.res && <div className="res">{S.res}</div>}
          <div className="wiz-foot">
            <button className="mini" onClick={() => saveUi({ wizardDone: true })}>Skip</button>
            <div style={{ flex: 1 }} />
            {step > 0 && <button className="mini" onClick={() => setStep(step - 1)}>Back</button>}
            {step < 2 ? <button className="mini acc" onClick={() => setStep(step + 1)}>Next</button> : <button className="mini acc" onClick={() => saveUi({ wizardDone: true })}>Finish</button>}
          </div>
        </div>
      </div>
    </div>
  )
}
