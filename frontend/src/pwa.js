// Installing the app on a phone, and the service worker that lets it open quickly.
import { ref } from 'vue'

export const canInstall = ref(false)
let prompt = null

export const isInstalled = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true

/** iPhones have no install button; the app is added from the Share menu. */
export const isApple = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.userAgent.includes('Macintosh') && navigator.maxTouchPoints > 1)

export async function install() {
  if (!prompt) return
  await prompt.prompt()
  await prompt.userChoice
  prompt = null
  canInstall.value = false
}

export function startPwa() {
  window.addEventListener('beforeinstallprompt', (event) => {
    event.preventDefault()
    prompt = event
    canInstall.value = true
  })
  window.addEventListener('appinstalled', () => (canInstall.value = false))
  if ('serviceWorker' in navigator && !import.meta.env.DEV) {
    navigator.serviceWorker.register('/workdesk_sw.js', { scope: '/workdesk' }).catch((error) => console.warn('Work Desk: offline support is off', error))
  }
  // An app left open during an update asks for files that are gone: open the page again, once.
  window.addEventListener('vite:preloadError', (event) => {
    const last = Number(sessionStorage.getItem('workdesk:reloaded') || 0)
    if (!navigator.onLine || Date.now() - last < 30000) return
    event.preventDefault()
    sessionStorage.setItem('workdesk:reloaded', Date.now())
    window.location.reload()
  })
}
