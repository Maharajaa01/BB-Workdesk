<script setup>
// Shown before anything else until every waiting mistake has been answered, one at a time.
import { computed, ref, watch } from 'vue'
import IconCheck from '~icons/lucide/check'
import IconX from '~icons/lucide/x'
import { post } from '../api'
import { dateTime, shortDate } from '../dates'
import { __ } from '../i18n'
import { refreshToAnswer, session, tidyName } from '../session'
import { showNotice } from '../undo'
import AppButton from './AppButton.vue'
import NoteFields from './NoteFields.vue'
import VoicePlayer from './VoicePlayer.vue'

const mistake = computed(() => session.boot.to_answer[0])
const total = ref(session.boot.to_answer.length)
const number = computed(() => Math.max(1, total.value - session.boot.to_answer.length + 1))
const denying = ref(false)
const reason = ref('')
const voice = ref('')
const recording = ref(false)
const sending = ref('')
const error = ref('')

watch(
  () => mistake.value?.name,
  () => {
    denying.value = false
    reason.value = voice.value = error.value = ''
    total.value = Math.max(total.value, session.boot.to_answer.length)
    window.scrollTo(0, 0)
  },
)

async function answer(method, args = {}) {
  sending.value = method
  error.value = ''
  const { name } = mistake.value
  try {
    const result = await post(`mistakes.${method}`, { name, ...args })
    const late = result.escalation_reason === 'No Response'
    showNotice(
      late
        ? __('The time to reply was over. The manager will decide.')
        : method === 'accept' ? __('Accepted') : __('Sent to the manager'),
      { tone: late ? 'error' : 'done' },
    )
    session.boot.to_answer = session.boot.to_answer.filter((item) => item.name !== name)
  } catch (reason_) {
    error.value = reason_.message
    refreshToAnswer() // it may have been closed meanwhile
  } finally {
    sending.value = ''
  }
}

function sendDenial() {
  if (!reason.value.trim() && !voice.value) {
    error.value = __('Please write or record why you do not agree.')
    return
  }
  answer('deny', { reason: reason.value, voice_note: voice.value })
}
</script>

<template>
  <main class="flex min-h-[100dvh] flex-col bg-slate-50 px-4 pb-[max(1.25rem,env(safe-area-inset-bottom))] pt-[max(1.25rem,env(safe-area-inset-top))]">
    <div class="mx-auto flex w-full max-w-md flex-1 flex-col">
      <h1 class="text-[22px] font-bold text-slate-900">{{ __('Please reply to this mistake') }}</h1>
      <p class="mt-1 text-[14px] text-slate-600">
        <template v-if="total > 1">{{ __('{0} of {1}', [number, total]) }} · </template>{{ __('Reply by {0}', [dateTime(mistake.respond_by)]) }}
      </p>

      <article class="card mt-4 p-5">
        <p v-if="mistake.task_title" class="text-[14px] font-semibold text-brand-700">{{ mistake.task_title }}</p>
        <p v-if="mistake.description" class="mt-1 whitespace-pre-line break-words text-[18px] font-semibold leading-snug text-slate-900">{{ mistake.description }}</p>
        <VoicePlayer v-if="mistake.voice_note" :src="mistake.voice_note" class="mt-3" />
        <p class="mt-3 text-[14px] text-slate-600">{{ __('Recorded by {0}', [tidyName(mistake.finder_name)]) }} · {{ shortDate(mistake.mistake_date) }}</p>
      </article>

      <form v-if="denying" class="mt-4 space-y-4" @submit.prevent="sendDenial">
        <NoteFields :key="mistake.name" v-model:text="reason" v-model:voice="voice" :label="__('Why do you not agree?')" @busy="recording = $event" />
        <p v-if="error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ error }}</p>
        <div class="grid grid-cols-2 gap-3">
          <AppButton variant="light" :disabled="!!sending" @click="((denying = false), (error = ''))">{{ __('Back') }}</AppButton>
          <AppButton type="submit" variant="danger" :loading="!!sending" :disabled="recording">{{ __('Send') }}</AppButton>
        </div>
      </form>
      <div v-else class="mt-auto pt-6">
        <p v-if="error" class="mb-3 rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ error }}</p>
        <div class="grid grid-cols-2 gap-3">
          <AppButton variant="danger" class="min-h-[64px] text-[18px]" :disabled="!!sending" @click="((denying = true), (error = ''))"><IconX class="h-6 w-6" aria-hidden="true" />{{ __('Deny') }}</AppButton>
          <AppButton variant="done" class="min-h-[64px] text-[18px]" :loading="sending === 'accept'" @click="answer('accept')"><IconCheck v-if="!sending" class="h-6 w-6" aria-hidden="true" />{{ __('Accept') }}</AppButton>
        </div>
      </div>
    </div>
  </main>
</template>
