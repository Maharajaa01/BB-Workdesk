<script setup>
/**
 * Record, stop, play back, record again, delete. `v-model` is the saved file's address, ready to be
 * put in a voice note field. `busy` tells the form to wait while a recording is being saved.
 */
import { ref, watch } from 'vue'
import IconMic from '~icons/lucide/mic'
import IconSquare from '~icons/lucide/square'
import IconRedo from '~icons/lucide/rotate-ccw'
import IconTrash from '~icons/lucide/trash-2'
import { uploadVoice } from '../api'
import { useRecorder } from '../composables/useRecorder'
import { seconds } from '../dates'
import { session } from '../session'
import VoicePlayer from './VoicePlayer.vue'

const saved = defineModel({ type: String, default: '' })
const emit = defineEmits(['busy'])
const limit = () => session.boot?.max_voice_seconds || 120
const { state, elapsed, left, error, blob, url, start, stop, clear } = useRecorder(limit)

const saving = ref(false)
const saveError = ref('')
watch([state, saving], () => emit('busy', saving.value || ['asking', 'recording'].includes(state.value)))
watch(blob, (value) => value && save())

async function save() {
  const mine = blob.value
  saving.value = true
  saveError.value = ''
  try {
    const { file_url } = await uploadVoice(mine)
    if (blob.value === mine) saved.value = file_url
  } catch (reason) {
    if (blob.value === mine) saveError.value = reason.message
  } finally {
    if (blob.value === mine || !blob.value) saving.value = false
  }
}

function again() {
  saved.value = ''
  saveError.value = ''
  start()
}

function remove() {
  saved.value = ''
  saveError.value = ''
  clear()
}
</script>

<template>
  <div class="rounded-2xl border border-slate-200 bg-white p-3">
    <div v-if="state === 'recording'" class="flex items-center gap-3">
      <span class="h-3 w-3 shrink-0 animate-pulse rounded-full bg-red-600" aria-hidden="true" />
      <p class="min-w-0 flex-1" role="timer">
        <span class="block font-semibold text-slate-900">{{ __('Recording') }} <span class="tabular-nums">{{ seconds(elapsed) }}</span></span>
        <span class="block text-[13px]" :class="left <= 15 ? 'font-semibold text-red-700' : 'text-slate-600'">{{ __('{0} left', [seconds(left)]) }}</span>
      </p>
      <button type="button" class="inline-flex min-h-[48px] items-center gap-2 rounded-xl bg-red-600 px-5 font-semibold text-white active:scale-[.97]" @click="stop">
        <IconSquare class="h-4 w-4 fill-current" aria-hidden="true" />{{ __('Stop') }}
      </button>
    </div>

    <div v-else-if="url || saved">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <VoicePlayer :src="url || saved" :label="__('Play')" />
        <div class="flex gap-2">
          <button type="button" class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3 text-[14px] font-medium text-slate-700 hover:bg-slate-100" @click="again">
            <IconRedo class="h-4 w-4" aria-hidden="true" />{{ __('Record again') }}
          </button>
          <button type="button" class="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3 text-[14px] font-medium text-red-700 hover:bg-red-50" @click="remove">
            <IconTrash class="h-4 w-4" aria-hidden="true" />{{ __('Delete') }}
          </button>
        </div>
      </div>
      <p v-if="saving" class="mt-1 text-[13px] text-slate-600" role="status">{{ __('Saving…') }}</p>
      <p v-else-if="saveError" class="mt-1 text-[14px] text-red-700" role="alert">
        {{ saveError }}
        <button type="button" class="min-h-[44px] px-2 font-semibold underline" @click="save">{{ __('Try again') }}</button>
      </p>
      <p v-else-if="saved" class="mt-1 text-[13px] font-medium text-emerald-700" role="status">{{ __('Voice note saved') }}</p>
    </div>

    <button v-else type="button" class="flex min-h-[48px] w-full items-center gap-3 text-left" :disabled="state === 'asking'" @click="start">
      <span class="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-red-50 text-red-600"><IconMic class="h-6 w-6" aria-hidden="true" /></span>
      <span>
        <span class="block font-semibold text-slate-900">{{ state === 'asking' ? __('Please allow the microphone…') : __('Record a voice note') }}</span>
        <span class="block text-[13px] text-slate-600">{{ __('Up to {0} minutes', [Math.round(limit() / 6) / 10]) }}</span>
      </span>
    </button>
    <p v-if="error" class="mt-2 text-[14px] text-red-700" role="alert">{{ error }}</p>
  </div>
</template>
