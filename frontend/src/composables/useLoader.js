import { onBeforeUnmount, onMounted, ref } from 'vue'
import { showNotice } from '../undo'

/** Loads a screen's data now and whenever the app is opened again. */
export function useLoader(fetcher) {
  const data = ref(null)
  const error = ref('')
  let latest = 0

  async function load() {
    const mine = ++latest
    try {
      const result = await fetcher()
      if (mine !== latest) return
      data.value = result
      error.value = ''
    } catch (reason) {
      if (mine !== latest) return
      // keep showing the list when only a refresh failed
      if (data.value) showNotice(reason.message, { tone: 'error' })
      else error.value = reason.message
    }
  }

  const onShow = () => document.visibilityState === 'visible' && load()
  onMounted(() => {
    load()
    document.addEventListener('visibilitychange', onShow)
  })
  onBeforeUnmount(() => document.removeEventListener('visibilitychange', onShow))
  return { data, error, load }
}
