<script setup>
import IconCheck from '~icons/lucide/check-circle-2'
import IconAlert from '~icons/lucide/alert-circle'
import { hideNotice, notice } from '../undo'

function undo() {
  const action = notice.undo
  hideNotice()
  action()
}
</script>

<template>
  <div class="pointer-events-none fixed inset-x-0 bottom-[calc(env(safe-area-inset-bottom)+5.25rem)] z-40 px-4 lg:bottom-8 lg:pl-64" role="status" aria-live="polite">
    <Transition enter-active-class="transition duration-200" enter-from-class="translate-y-3 opacity-0" leave-active-class="transition duration-150" leave-to-class="opacity-0">
      <div v-if="notice.text" class="pointer-events-auto mx-auto flex min-h-[52px] max-w-md items-center gap-3 rounded-2xl bg-slate-900 py-1 pl-4 pr-1.5 text-white shadow-pop">
        <component :is="notice.tone === 'error' ? IconAlert : IconCheck" class="h-5 w-5 shrink-0" :class="notice.tone === 'error' ? 'text-red-200' : 'text-emerald-200'" aria-hidden="true" />
        <span class="min-w-0 flex-1 py-2 text-[14px]">{{ notice.text }}</span>
        <button v-if="notice.undo" type="button" class="min-h-[44px] rounded-xl px-4 text-[15px] font-bold text-brand-200 hover:bg-white/10" @click="undo">
          {{ __('Undo') }}
        </button>
      </div>
    </Transition>
  </div>
</template>
