<script setup>
import { onBeforeUnmount, ref } from 'vue'
import IconPlay from '~icons/lucide/play'
import IconPause from '~icons/lucide/pause'
import { seconds } from '../dates'

defineProps({ src: { type: String, required: true }, label: { type: String, default: '' } })

const audio = ref(null)
const playing = ref(false)
const failed = ref(false)
const at = ref(0)

function toggle() {
  const player = audio.value
  if (!player.paused) return player.pause()
  failed.value = false
  // only one voice note at a time
  document.querySelectorAll('audio').forEach((other) => other !== player && other.pause())
  if (player.error) player.load()
  player.play().catch((error) => (failed.value = error.name !== 'AbortError'))
}
onBeforeUnmount(() => audio.value?.pause())
</script>

<template>
  <div>
    <audio
      ref="audio"
      :src="src"
      preload="none"
      @play="playing = true"
      @pause="playing = false"
      @timeupdate="at = audio?.currentTime || 0"
      @ended="((playing = false), (at = 0))"
    />
    <button
      type="button"
      class="inline-flex min-h-[44px] items-center gap-2.5 rounded-full bg-brand-50 py-1 pl-1.5 pr-4 text-[14px] font-semibold text-brand-700 transition hover:bg-brand-100 active:scale-[.98]"
      @click="toggle"
    >
      <span class="grid h-8 w-8 place-items-center rounded-full bg-brand-600 text-white">
        <component :is="playing ? IconPause : IconPlay" class="h-4 w-4" aria-hidden="true" />
      </span>
      {{ playing ? __('Pause') : label || __('Listen') }}
      <span v-if="playing || at" class="tabular-nums text-slate-600">{{ seconds(at) }}</span>
    </button>
    <p v-if="failed" class="mt-1 text-[13px] text-red-700" role="alert">{{ __('This voice note could not be played. Please try again.') }}</p>
  </div>
</template>
