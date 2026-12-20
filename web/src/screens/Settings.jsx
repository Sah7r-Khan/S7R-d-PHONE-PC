import { useApp } from '../ctx.js'

const Row = ({ ic, c, t, s, onClick }) => (
  <div className="row" onClick={onClick}><div className="ico" style={{ background: c }}>{ic}</div><div className="main">{t}<div className="sub">{s}</div></div>›</div>
)

export default function Settings() {
  const { open, st, cfg, go } = useApp()
  return (
    <div className="screen">
      <div className="title">Settings</div>
      <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 14, marginBottom: 14, cursor: 'pointer' }} onClick={() => open('accounts')}>
        <div className="av" style={{ width: 56, height: 56, fontSize: 24 }}>S7</div>
        <div><b style={{ fontSize: 18 }}>S7R-d [PHONE-PC]</b><div className="sub">{st.modems?.length ? '🟢 ' + st.modems[0].name : '🔴 Phone connected nahi'} · Accounts</div></div>
      </div>
      <div className="list">
        <Row ic="📶" c="#007aff" t="Network & internet" s="Fast 4G, mobile data, hotspot" onClick={() => open('internet')} />
        <Row ic="💳" c="#34c759" t="SIM card & codes" s="USSD, forwarding, call waiting, PIN" onClick={() => open('sim')} />
        <Row ic="🔗" c="#5856d6" t="Phone connection" s={cfg.phone_addr || 'Setup nahi'} onClick={() => open('connection')} />
      </div>
      <div className="list" style={{ marginTop: 14 }}>
        <Row ic="🎨" c="#ec4899" t="Display & themes" s="Style, accent, wallpaper, dark mode" onClick={() => open('display')} />
        <Row ic="🔔" c="#ef4444" t="Sounds & ringtones" s="Ringtone, SMS tone, keypad tones" onClick={() => open('sounds')} />
        <Row ic="🌙" c="#6366f1" t="Do not disturb" s="Calls ki ghanti band" onClick={() => open('display')} />
      </div>
      <div className="list" style={{ marginTop: 14 }}>
        <Row ic="⛔" c="#8e8e93" t="Blocked numbers" s="Spam, unknown, hidden" onClick={() => open('block')} />
        <Row ic="📊" c="#ff9500" t="Data usage" s="MB meter, package alert" onClick={() => open('usage')} />
        <Row ic="📲" c="#0a84ff" t="Remote access" s="Doosre phone/tablet se chalayein" onClick={() => open('remote')} />
        <Row ic="👤" c="#5856d6" t="Accounts" s="Google / Play Store, SIM" onClick={() => open('accounts')} />
      </div>
      <div className="list" style={{ marginTop: 14 }}>
        <Row ic="🛡" c="linear-gradient(135deg,#0ea5e9,#22c55e)" t="Phone Master" s="Battery, RAM, storage, cleaner" onClick={() => go('master')} />
        <Row ic="🩺" c="#ff3b30" t="Doctor (auto-fix)" s="Har masla khud check aur theek" onClick={() => open('doctor')} />
        <Row ic="ℹ️" c="#8e8e93" t="About phone" s="IMEI, number, version" onClick={() => open('about')} />
      </div>
      <p className="sub" style={{ textAlign: 'center', marginTop: 18 }}><b>S7R-d</b> [PHONE-PC] · v4.0 · <a href="/?ui=classic" style={{ color: 'var(--accent)' }}>classic UI</a></p>
    </div>
  )
}
