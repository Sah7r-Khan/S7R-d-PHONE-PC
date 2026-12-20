const P = (d) => (p) => <svg viewBox="0 0 24 24" {...p}><path d={d} /></svg>
export const IPhone = P('M6.6 10.8a15.1 15.1 0 006.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1A17 17 0 013 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z')
export const IMsg = P('M4 3h16a2 2 0 012 2v11a2 2 0 01-2 2H8l-5 4V5a2 2 0 011-2z')
export const IUser = P('M12 12a5 5 0 100-10 5 5 0 000 10zm0 2c-4 0-9 2-9 5v3h18v-3c0-3-5-5-9-5z')
export const IApps = P('M4 4h6v6H4zm10 0h6v6h-6zM4 14h6v6H4zm10 0h6v6h-6z')
export const ISet = P('M19.4 13a7.6 7.6 0 000-2l2.1-1.6-2-3.5-2.5 1a7 7 0 00-1.7-1L15 3h-4l-.4 2.7a7 7 0 00-1.7 1l-2.5-1-2 3.5L6.6 11a7.6 7.6 0 000 2l-2.1 1.6 2 3.5 2.5-1a7 7 0 001.7 1L11 21h4l.4-2.7a7 7 0 001.7-1l2.5 1 2-3.5zM13 15.5a3.5 3.5 0 110-7 3.5 3.5 0 010 7z')
export const IStore = P('M6 2l-2 4v14a2 2 0 002 2h12a2 2 0 002-2V6l-2-4H6zm0 4h12M9 10a3 3 0 006 0h2a5 5 0 01-10 0h2z')
export const IMaster = P('M12 2a10 10 0 100 20 10 10 0 000-20zm1 5v5.4l4 2.3-1 1.7-5-3V7h2z')
export const IEnd = (p) => <IPhone {...p} style={{ transform: 'rotate(135deg)' }} />

// ---- Fluent-style outline icons (Windows 11 look) ----
const F = (...d) => (p) => (
  <svg viewBox="0 0 24 24" style={{ fill: "none" }} stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" {...p}>
    {d.map((x, i) => <path key={i} d={x} />)}
  </svg>
)
export const FPhone = F('M8.2 3.6l1.6 3.6a1.2 1.2 0 01-.3 1.4L8.1 9.9a11 11 0 006 6l1.3-1.4a1.2 1.2 0 011.4-.3l3.6 1.6a1.2 1.2 0 01.7 1.3l-.4 2.1a2 2 0 01-2 1.7A15.5 15.5 0 012.8 5.2a2 2 0 011.7-2l2.1-.4a1.2 1.2 0 011.6.8z')
export const FChat = F('M4 5.5A2.5 2.5 0 016.5 3h11A2.5 2.5 0 0120 5.5v8a2.5 2.5 0 01-2.5 2.5H10l-4.5 4v-4H6.5A2.5 2.5 0 014 13.5z', 'M8 8.5h8M8 11.5h5')
export const FPeople = F('M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7z', 'M2.5 20c0-3.3 2.9-5.5 6.5-5.5s6.5 2.2 6.5 5.5', 'M16 4.3a3.5 3.5 0 010 6.4', 'M18 14.8c2 .7 3.5 2.4 3.5 5.2')
export const FApps = F('M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z')
export const FStore = F('M4 8h16l-1 11.5a1.5 1.5 0 01-1.5 1.5h-11A1.5 1.5 0 015 19.5z', 'M8.5 8V6.5a3.5 3.5 0 017 0V8')
export const FHealth = F('M3 12h4l2-5 4 10 2-5h6')
export const FSettings = F('M12 15a3 3 0 100-6 3 3 0 000 6z', 'M19.4 15a1.7 1.7 0 00.3 1.8l.1.1a2 2 0 11-2.8 2.8l-.1-.1a1.7 1.7 0 00-1.8-.3 1.7 1.7 0 00-1 1.5V21a2 2 0 11-4 0v-.1a1.7 1.7 0 00-1.1-1.5 1.7 1.7 0 00-1.8.3l-.1.1a2 2 0 11-2.8-2.8l.1-.1a1.7 1.7 0 00.3-1.8 1.7 1.7 0 00-1.5-1H3a2 2 0 110-4h.1a1.7 1.7 0 001.5-1.1 1.7 1.7 0 00-.3-1.8l-.1-.1a2 2 0 112.8-2.8l.1.1a1.7 1.7 0 001.8.3H9a1.7 1.7 0 001-1.5V3a2 2 0 114 0v.1a1.7 1.7 0 001 1.5 1.7 1.7 0 001.8-.3l.1-.1a2 2 0 112.8 2.8l-.1.1a1.7 1.7 0 00-.3 1.8V9a1.7 1.7 0 001.5 1H21a2 2 0 110 4h-.1a1.7 1.7 0 00-1.5 1z')
export const FSearch = F('M10.5 17a6.5 6.5 0 100-13 6.5 6.5 0 000 13zM20 20l-4.8-4.8')
export const FBack = F('M15 5l-7 7 7 7')
export const FMenu = F('M4 7h16M4 12h16M4 17h16')
export const FDial = F('M6 5h.01M12 5h.01M18 5h.01M6 11h.01M12 11h.01M18 11h.01M6 17h.01M12 17h.01M18 17h.01')
export const FBattery = F('M3 8.5A1.5 1.5 0 014.5 7h13A1.5 1.5 0 0119 8.5v7a1.5 1.5 0 01-1.5 1.5h-13A1.5 1.5 0 013 15.5z', 'M21 10.5v3')
export const FSignal = F('M5 19v-3M10 19v-6M15 19V9M20 19V5')
export const FBell = F('M6 16V11a6 6 0 1112 0v5l1.5 2h-15z', 'M10 20.5a2 2 0 004 0')
export const FDevice = F('M8 2.5h8A1.5 1.5 0 0117.5 4v16a1.5 1.5 0 01-1.5 1.5H8A1.5 1.5 0 016.5 20V4A1.5 1.5 0 018 2.5z', 'M10.5 18.5h3')
export const FMic = F('M12 3a3 3 0 013 3v5a3 3 0 01-6 0V6a3 3 0 013-3z', 'M5.5 11a6.5 6.5 0 0013 0M12 17.5V21')
export const FSpeaker = F('M4 9.5h3.5L12 5.5v13l-4.5-4H4z', 'M16 9a4 4 0 010 6M18.5 6.5a7.5 7.5 0 010 11')
export const FPause = F('M8 5v14M16 5v14')
export const FAdd = F('M12 5v14M5 12h14')
export const FMerge = F('M6 4v4a5 5 0 005 5h1M18 4v4a5 5 0 01-5 5h-1M12 13v7M9 17l3 3 3-3')
export const FDel = F('M9 7l-5 5 5 5h11V7z', 'M12.5 10l4 4M16.5 10l-4 4')
