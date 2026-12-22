import { computed, onBeforeUnmount, ref, shallowRef } from 'vue'
import { __ } from '../i18n'

// MP4 first: every phone can play it. Older Android phones can only record WebM.
const TYPES = ['audio/mp4;codecs=mp4a.40.2', 'audio/mp4', 'audio/webm;codecs=opus', 'audio/webm', 'audio/ogg;codecs=opus']

export function pickType() {
  return TYPES.find((type) => window.MediaRecorder?.isTypeSupported?.(type))
}

function microphoneError(error) {
  if (['NotAllowedError', 'SecurityError'].includes(error?.name)) {
    return __('The microphone is blocked. Tap the lock or settings icon beside the web address, allow Microphone, then try again.')
  }
  if (['NotFoundError', 'OverconstrainedError'].includes(error?.name)) return __('No microphone was found on this device.')
  if (error?.name === 'NotReadableError') return __('Another app is using the microphone. Close it and try again.')
  return __('Recording could not start. Please try again.')
}

/** state: idle -> asking -> recording -> recorded */
export function useRecorder(maxSeconds) {
  const state = ref('idle')
  const elapsed = ref(0)
  const error = ref('')
  const blob = shallowRef(null)
  const url = ref('')
  const left = computed(() => Math.max(0, Math.ceil(maxSeconds() - elapsed.value)))
  let recorder, stream, timer, startedAt
  let attempt = 0

  function release() {
    clearInterval(timer)
    stream?.getTracks().forEach((track) => track.stop())
    stream = null
  }

  function clear() {
    attempt += 1
    if (recorder) {
      recorder.onstop = null
      if (recorder.state !== 'inactive') recorder.stop()
      recorder = null
    }
    release()
    if (url.value) URL.revokeObjectURL(url.value)
    url.value = ''
    blob.value = null
    elapsed.value = 0
    state.value = 'idle'
  }

  async function start() {
    clear()
    error.value = ''
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      error.value = window.isSecureContext
        ? __('This browser cannot record. Please use Chrome on Android or Safari on iPhone.')
        : __('Recording works only on the secure (https) address of this app.')
      return
    }
    const mine = attempt
    state.value = 'asking'
    let opened
    try {
      opened = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
    } catch (reason) {
      if (mine !== attempt) return
      state.value = 'idle'
      error.value = microphoneError(reason)
      return
    }
    // the person left the screen while the phone was asking
    if (mine !== attempt) return opened.getTracks().forEach((track) => track.stop())
    stream = opened

    const chunks = []
    try {
      const mimeType = pickType()
      recorder = new MediaRecorder(stream, { ...(mimeType && { mimeType }), audioBitsPerSecond: 48000 })
      recorder.ondataavailable = (event) => event.data.size && chunks.push(event.data)
      recorder.onstop = () => {
        const type = (recorder.mimeType || mimeType || 'audio/webm').split(';')[0]
        release()
        const recorded = new Blob(chunks, { type })
        if (!recorded.size) {
          state.value = 'idle'
          error.value = __('Nothing was recorded. Please try again.')
          return
        }
        blob.value = recorded
        url.value = URL.createObjectURL(recorded)
        state.value = 'recorded'
      }
      recorder.start(1000)
    } catch (reason) {
      release()
      state.value = 'idle'
      error.value = microphoneError(reason)
      return
    }
    startedAt = performance.now()
    state.value = 'recording'
    timer = setInterval(() => {
      elapsed.value = Math.min(maxSeconds(), (performance.now() - startedAt) / 1000)
      if (elapsed.value >= maxSeconds()) stop()
    }, 200)
  }

  function stop() {
    clearInterval(timer)
    if (recorder && recorder.state !== 'inactive') recorder.stop()
  }

  onBeforeUnmount(clear)
  return { state, elapsed, left, error, blob, url, start, stop, clear }
}
