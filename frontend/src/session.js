import { reactive } from 'vue'
import { get } from './api'

export const session = reactive({ boot: null, error: '' })

export async function loadSession() {
  session.error = ''
  try {
    session.boot = await get('session.get_boot')
  } catch (error) {
    session.error = error.message
  }
}

/** Keep the numbers on the bottom bar right after checking or deciding something. */
export async function refreshCounts() {
  try {
    session.boot.counts = await get('mistakes.counts')
  } catch {
    // the numbers are refreshed again next time
  }
}

/** New mistakes that arrived while the app was in the background. */
export async function refreshToAnswer() {
  try {
    session.boot.to_answer = await get('mistakes.to_answer')
  } catch {
    // tried again the next time the app is opened
  }
}

/** "S. ASHA" -> "S. Asha" */
export function tidyName(name = '') {
  return (name || '').trim().toLowerCase().replace(/(^|[\s.])\p{L}/gu, (part) => part.toUpperCase())
}
