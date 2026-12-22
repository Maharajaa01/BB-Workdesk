import { __ } from './i18n'

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

// Dates come from the server as plain "2026-12-22" in India time. They are read as written, never
// through the phone's own timezone, so nobody sees the wrong day.
const asUtc = (day) => {
  const [y, m, d] = String(day).slice(0, 10).split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d))
}

export function shortDate(day) {
  const date = asUtc(day)
  return `${__(DAYS[date.getUTCDay()])} ${date.getUTCDate()} ${__(MONTHS[date.getUTCMonth()])}`
}

export function dueLabel(day, today) {
  const gap = Math.round((asUtc(day) - asUtc(today)) / 86400000)
  if (gap === 0) return __('Due today')
  if (gap === 1) return __('Due tomorrow')
  return __('Due {0}', [shortDate(day)])
}

export function clockTime(datetime) {
  const [hours, minutes] = String(datetime).slice(11, 16).split(':').map(Number)
  return `${hours % 12 || 12}:${String(minutes).padStart(2, '0')} ${hours < 12 ? 'am' : 'pm'}`
}

export function seconds(value) {
  const total = Math.max(0, Math.floor(value))
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, '0')}`
}

/** Today in India, whatever the phone is set to. */
export const todayInIndia = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date())

const dayMonth = (day) => `${asUtc(day).getUTCDate()} ${__(MONTHS[asUtc(day).getUTCMonth()])}`

/** "21 Dec – 27 Dec" */
export const rangeLabel = (start, end) => `${dayMonth(start)} – ${dayMonth(end)}`
export const monthLabel = (day) => new Intl.DateTimeFormat('en-IN', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(asUtc(day))

/** "Tue 22 Dec, 3:20 pm" */
export const dateTime = (datetime) => `${shortDate(datetime)}, ${clockTime(datetime)}`
