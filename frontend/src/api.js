import { __ } from './i18n'

const PREFIX = '/api/method/bb_workdesk.api.'

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message)
    this.status = status
  }
}

function serverMessage(payload) {
  try {
    const last = JSON.parse(payload._server_messages).pop()
    const html = JSON.parse(last).message || ''
    return new DOMParser().parseFromString(html, 'text/html').body.textContent.trim()
  } catch {
    return ''
  }
}

function errorText(status, payload) {
  const message = serverMessage(payload)
  if (message) return message
  if (status === 403) return __('You are not allowed to do this.')
  if (status === 413) return __('This file is too large.')
  if (status >= 500) return __('Something went wrong on the server. Please try again.')
  return __('Something went wrong. Please try again.')
}

async function send(url, options) {
  let response
  try {
    response = await fetch(url, { credentials: 'same-origin', cache: 'no-store', ...options })
  } catch (error) {
    if (/taking too long/.test(error?.message)) throw new ApiError(__(error.message))
    throw new ApiError(__('No internet connection. Please check it and try again.'))
  }
  const payload = await response.json().catch(() => ({}))
  if (response.ok) return payload.message
  const signedOut = response.status === 401 || payload.session_expired || /Login to access/.test(payload.exception || '')
  if (signedOut && !url.endsWith('/login')) window.location.assign(loginPath())
  throw new ApiError(errorText(response.status, payload), response.status)
}

const headers = () => ({ Accept: 'application/json', 'X-Frappe-CSRF-Token': window.csrf_token || '' })

/** The address of a server call; empty values are left out. */
export function methodUrl(name, args = {}) {
  const query = new URLSearchParams(Object.entries(args).filter(([, value]) => value != null && value !== '')).toString()
  return `${PREFIX}${name}${query && `?${query}`}`
}

export const get = (name, args) => send(methodUrl(name, args), { headers: headers() })

export function post(name, args = {}) {
  return send(PREFIX + name, {
    method: 'POST',
    headers: { ...headers(), 'Content-Type': 'application/json' },
    body: JSON.stringify(args),
  })
}

export function uploadVoice(blob) {
  const form = new FormData()
  form.append('file', blob, 'voice')
  return send(`${PREFIX}voice.upload_voice`, { method: 'POST', headers: headers(), body: form })
}

/** The same accounts and passwords as the ERP, Help Desk and HR apps. */
export async function login(usr, pwd) {
  try {
    const response = await fetch('/api/method/login', {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ usr, pwd }),
    })
    const payload = await response.json().catch(() => ({}))
    if (response.status === 401) throw new ApiError(__('Wrong email or password. Please try again.'), 401)
    if (!response.ok) throw new ApiError(errorText(response.status, payload), response.status)
    if (payload.verification) throw new ApiError(__('Please sign in from the main ERP page first.'), 400)
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError(__('No internet connection. Please check it and try again.'))
  }
}

export async function logout() {
  await fetch('/api/method/logout', { method: 'POST', credentials: 'same-origin', headers: headers() }).catch(() => {})
  window.location.assign('/workdesk/login')
}

export function loginPath() {
  const path = window.location.pathname.replace(/^\/workdesk/, '')
  return path && path !== '/' && !path.startsWith('/login')
    ? `/workdesk/login?next=${encodeURIComponent(path)}`
    : '/workdesk/login'
}

/** Only pages inside this app, so a link cannot send someone to another website after sign-in. */
export function safeNext(value) {
  return typeof value === 'string' && /^\/[a-z]/i.test(value) && !value.startsWith('/login') ? `/workdesk${value}` : '/workdesk'
}
