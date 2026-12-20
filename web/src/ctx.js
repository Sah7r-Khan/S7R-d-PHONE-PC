import { createContext, useContext } from 'react'
export const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)
export const esc = (s) => String(s ?? '')
export const initials = (s) => (s || '?').split(' ').map((w) => w[0]).join('').slice(0, 2).toUpperCase()
export const fmtDur = (s) => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0')
export const isCode = (v) => /^[*#][0-9*#+]*#$/.test(v)
