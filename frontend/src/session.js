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

/** "S. ASHA" -> "S. Asha" */
export function tidyName(name = '') {
  return (name || '').trim().toLowerCase().replace(/(^|[\s.])\p{L}/gu, (part) => part.toUpperCase())
}
