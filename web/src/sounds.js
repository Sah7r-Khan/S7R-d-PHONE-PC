// Sounds: WebAudio se banaye gaye ringtones, SMS tones, keypad DTMF, UI clicks (koi file download nahi)
let ctx = null
const ac = () => (ctx ||= new (window.AudioContext || window.webkitAudioContext)())
const prefs = () => { try { return JSON.parse(localStorage.s7rdSound || '{}') } catch { return {} } }
export const getSound = () => ({ ring: 'aurora', sms: 'note', ringVol: 70, keypad: true, ui: true, smsOn: true, ...prefs() })
export const setSound = (p) => { localStorage.s7rdSound = JSON.stringify({ ...getSound(), ...p }) }

function tone(f, d, t0, vol, type = 'sine', f2) {
  if (!f) return
  const c = ac(), g = c.createGain()
  g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(vol, t0 + 0.012)
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + d)
  g.connect(c.destination)
  ;[f, f2].filter(Boolean).forEach((fr) => {
    const o = c.createOscillator(); o.type = type; o.frequency.value = fr; o.connect(g); o.start(t0); o.stop(t0 + d + 0.03)
  })
}

export const RINGTONES = {
  aurora: { name: 'Aurora', type: 'sine', pat: [[784, .18], [988, .18], [1319, .3], [0, .1], [988, .18], [1175, .4], [0, 1.2]] },
  classic: { name: 'Classic bell', type: 'square', pat: [[880, .12], [0, .05], [880, .12], [0, .05], [880, .12], [0, 1]] },
  marimba: { name: 'Marimba', type: 'triangle', pat: [[523, .15], [659, .15], [784, .15], [659, .15], [523, .3], [0, .9]] },
  digital: { name: 'Digital', type: 'square', pat: [[1400, .08], [0, .06], [1400, .08], [0, .06], [1400, .08], [0, .9]] },
  chime: { name: 'Soft chime', type: 'sine', pat: [[660, .35], [880, .35], [990, .5], [0, 1]] },
  retro: { name: 'Retro phone', type: 'square', pat: [[440, .05, 480], [0, .02], [440, .05, 480], [0, .02], [440, .05, 480], [0, .02], [440, .05, 480], [0, 1.2]] },
  pulse: { name: 'Pulse', type: 'sawtooth', pat: [[330, .1], [0, .1], [392, .1], [0, .1], [494, .2], [0, 1]] },
  calm: { name: 'Calm waves', type: 'sine', pat: [[392, .6], [523, .6], [440, .8], [0, 1.4]] },
}
export const SMSTONES = {
  note: { name: 'Note', pat: [[1047, .12], [1319, .2]] },
  ding: { name: 'Ding', pat: [[1568, .35]] },
  pop: { name: 'Pop', pat: [[600, .05], [900, .08]] },
  bloom: { name: 'Bloom', pat: [[784, .1], [988, .1], [1175, .25]] },
}

function playPat(p, type, vol) { const c = ac(); let t = c.currentTime; p.forEach(([f, d, f2]) => { tone(f, d, t, vol, type, f2); t += d }); return p.reduce((a, [, d]) => a + d, 0) }

let ringT = null
export function ringStart(name) {
  const s = getSound(); const r = RINGTONES[name || s.ring]; if (!r || ringT) return
  const vol = (s.ringVol / 100) * 0.22
  const len = playPat(r.pat, r.type, vol); ringT = setInterval(() => playPat(r.pat, r.type, vol), len * 1000)
}
export function ringStop() { clearInterval(ringT); ringT = null }
export function ringPreview(name) { ringStop(); const r = RINGTONES[name]; if (r) playPat(r.pat, r.type, (getSound().ringVol / 100) * 0.22) }
export function smsTone(name) { const s = getSound(); if (!s.smsOn && !name) return; const t = SMSTONES[name || s.sms]; if (t) playPat(t.pat, 'sine', 0.15) }

const DTMF = { 1: [697, 1209], 2: [697, 1336], 3: [697, 1477], 4: [770, 1209], 5: [770, 1336], 6: [770, 1477], 7: [852, 1209], 8: [852, 1336], 9: [852, 1477], '*': [941, 1209], 0: [941, 1336], '#': [941, 1477] }
export function dtmf(k) { if (!getSound().keypad) return; const f = DTMF[k]; if (f) tone(f[0], 0.12, ac().currentTime, 0.08, 'sine', f[1]) }
export function click() { if (getSound().ui) tone(1800, 0.03, ac().currentTime, 0.03, 'sine') }
// S7R-d startup chime (E5 G#5 B5 E6)
export function bootChime() {
  try {
    const c = ac(); if (c.state === 'suspended') c.resume()
    const t = c.currentTime + 0.05
    ;[659.25, 830.61, 987.77, 1318.5].forEach((f, i) => tone(f, 1.1, t + i * 0.12, 0.09, 'sine'))
  } catch { /* autoplay blocked */ }
}
