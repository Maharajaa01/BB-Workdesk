<script setup>
import { reactive, ref } from 'vue'
import IconCheck from '~icons/lucide/check'
import IconX from '~icons/lucide/x'
import IconPlus from '~icons/lucide/plus'
import IconDone from '~icons/lucide/clipboard-check'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import MistakeCard from '../components/MistakeCard.vue'
import PageState from '../components/PageState.vue'
import RecordMistake from '../components/RecordMistake.vue'
import VoicePlayer from '../components/VoicePlayer.vue'
import { useLoader } from '../composables/useLoader'
import { dateTime } from '../dates'
import { __ } from '../i18n'
import { refreshCounts, tidyName } from '../session'
import { showNotice } from '../undo'

const { data, error, load } = useLoader(() => get('mistakes.to_check'))
const busy = ref('')
const form = reactive({ open: false, task: null })

async function correct(task) {
  busy.value = task.name
  try {
    await post('mistakes.mark_correct', { task: task.name })
    showNotice(__('{0}: correct', [task.title]))
  } catch (reason) {
    showNotice(reason.message, { tone: 'error' })
  }
  await Promise.all([load(), refreshCounts()])
  busy.value = ''
}

function openForm(task = null) {
  Object.assign(form, { open: true, task })
}

const saved = () => Promise.all([load(), refreshCounts()])
</script>

<template>
  <div class="space-y-4">
    <h1 class="text-[22px] font-bold text-slate-900">{{ __('To check') }}</h1>
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!data.tasks.length" :icon="IconDone" :title="__('Nothing to check now')" :body="__('Finished work will show here.')" />
      <div v-else class="space-y-3">
        <article v-for="task in data.tasks" :key="task.name" class="card p-4" :aria-label="task.title">
          <p class="text-[14px] font-semibold text-brand-700">{{ tidyName(task.employee_name) }}</p>
          <h3 class="break-words text-[16px] font-semibold leading-snug text-slate-900">{{ task.title }}</h3>
          <p class="mt-0.5 text-[14px] text-slate-600">{{ task.no_work ? __('No work, marked {0}', [dateTime(task.completed_on)]) : __('Done {0}', [dateTime(task.completed_on)]) }}</p>
          <p v-if="task.instructions" class="mt-2 line-clamp-3 whitespace-pre-line break-words text-[14px] text-slate-600">{{ task.instructions }}</p>
          <VoicePlayer v-if="task.voice_note" :src="task.voice_note" class="mt-2" />
          <div class="mt-3 grid grid-cols-2 gap-3">
            <AppButton variant="light" class="!px-3 !text-red-700" :disabled="!!busy" @click="openForm(task)"><IconX class="h-5 w-5" aria-hidden="true" />{{ __('Mistake') }}</AppButton>
            <AppButton variant="done" class="!px-3" :loading="busy === task.name" :disabled="!!busy" @click="correct(task)"><IconCheck v-if="busy !== task.name" class="h-5 w-5" aria-hidden="true" />{{ __('Correct') }}</AppButton>
          </div>
        </article>
      </div>

      <AppButton v-if="data.people.length" variant="light" class="mt-4 w-full" @click="openForm()"><IconPlus class="h-5 w-5" aria-hidden="true" />{{ __('Record another mistake') }}</AppButton>

      <section v-if="data.recorded.length" class="mt-6">
        <h2 class="mb-2.5 text-[16px] font-semibold text-slate-900">{{ __('Mistakes I recorded') }}</h2>
        <div class="space-y-3"><MistakeCard v-for="mistake in data.recorded" :key="mistake.name" :mistake="mistake" /></div>
      </section>
    </PageState>

    <RecordMistake v-if="data" v-model="form.open" :task="form.task" :people="data.people" @saved="saved" />
  </div>
</template>
