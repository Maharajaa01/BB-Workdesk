// Phone alerts through OneSignal, using the same setup as Help Desk: the phone is linked to the
// person's Frappe user name, and /OneSignalSDKWorker.js at the site root shows the alerts.
import { ref } from 'vue'
import { logout } from './api'
import { isApple, isInstalled } from './pwa'

const SDK = 'https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.page.js'

// loading | unavailable | install-first (iPhone) | blocked | off | on
export const alerts = ref('loading')
let started = null

function refresh(sdk) {
  if (Notification.permission === 'denied') alerts.value = 'blocked'
  else alerts.value = sdk.User.PushSubscription.optedIn ? 'on' : 'off'
}

export function startPush(appId, user) {
  if (started) return
  const supported = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window
  if (!appId || !supported) {
    alerts.value = appId && isApple() && !isInstalled() ? 'install-first' : 'unavailable'
    return
  }
  started = new Promise((resolve) => {
    const fail = (error) => {
      console.warn('Work Desk: phone alerts are not available', error)
      alerts.value = 'unavailable'
      resolve(null)
    }
    window.OneSignalDeferred = window.OneSignalDeferred || []
    window.OneSignalDeferred.push(async (sdk) => {
      try {
        await sdk.init({
          appId,
          serviceWorkerPath: 'OneSignalSDKWorker.js',
          serviceWorkerParam: { scope: '/' },
          notifyButton: { enable: false },
          welcomeNotification: { disable: true },
        })
        await sdk.login(user)
        sdk.User.PushSubscription.addEventListener('change', () => refresh(sdk))
        sdk.Notifications.addEventListener('permissionChange', () => refresh(sdk))
        refresh(sdk)
        resolve(sdk)
      } catch (error) {
        fail(error)
      }
    })
    const script = document.createElement('script')
    script.src = SDK
    script.defer = true
    script.onerror = () => fail('not loaded')
    document.head.appendChild(script)
  })
}

/** Must be called from a tap, or the phone does not ask for permission. */
export async function turnAlerts(on) {
  const sdk = await started
  if (!sdk) return
  await (on ? sdk.User.PushSubscription.optIn() : sdk.User.PushSubscription.optOut())
  refresh(sdk)
}

const atMost = (promise, ms) => Promise.race([promise, new Promise((resolve) => setTimeout(resolve, ms))])

/** Unlink the phone first, so the next person to use it does not get someone else's alerts. */
export async function signOut() {
  try {
    const sdk = started && (await atMost(started, 3000))
    if (sdk) await atMost(sdk.logout(), 3000)
  } catch {
    // signing out must always work
  }
  await logout()
}
