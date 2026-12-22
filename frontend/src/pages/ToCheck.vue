<script setup>
import { computed, reactive, ref } from 'vue'
import IconCheck from '~icons/lucide/check'
import IconX from '~icons/lucide/x'
import IconPlus from '~icons/lucide/plus'
import IconDone from '~icons/lucide/clipboard-check'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import MistakeCard from '../components/MistakeCard.vue'
import NoteFields from '../components/NoteFields.vue'
import PageState from '../components/PageState.vue'
import PopUp from '../components/PopUp.vue'
import VoicePlayer from '../components/VoicePlayer.vue'
import { useLoader } from '../composables/useLoader'
import { dateTime } from '../dates'
import { __ } from '../i18n'
import { refreshCounts, tidyName } from '../session'
import { showNotice } from '../undo'

const { data, error, load } = useLoader(() => get('mistakes.to_check'))
const busy = ref('')
const recording = ref(false)
const saving = ref(false)
const form = reactive({ open: false, task: null, employee: '', date: '', text: '', voice: '', error: '' })
const title = computed(() => (form.task ? __('Mistake in {0}', [form.task.title]) : __('Record a mistake')))
// India time, whatever the phone is set to
const today = () => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }).format(new Date())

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
  const people = data.value.people
  Object.assign(form, { open: true, task, employee: people.length === 1 ? people[0].name : '', date: today(), text: '', voice: '', error: '' })
}

async function save() {
  if (!form.task && !form.employee) return (form.error = __('Please choose the employee.'))
  if (!form.text.trim() && !form.voice) return (form.error = __('Please describe the mistake or add a voice note.'))
  form.error = ''
  saving.value = true
  try {
    await post('mistakes.record_mistake', {
      description: form.text,
      voice_note: form.voice,
      ...(form.task ? { task: form.task.name } : { employee: form.employee, mistake_date: form.date }),
    })
    form.open = false
    showNotice(__('Mistake recorded'))
    await Promise.all([load(), refreshCounts()])
  } catch (reason) {
    form.error = reason.message
  } finally {
    saving.value = false
  }
}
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
          <p class="mt-0.5 text-[14px] text-slate-600">{{ __('Done {0}', [dateTime(task.completed_on)]) }}</p>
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

    <PopUp v-model="form.open" :title="title" :hint="form.task ? tidyName(form.task.employee_name) : ''">
      <form class="space-y-4" @submit.prevent="save">
        <template v-if="!form.task">
          <label class="block">
            <span class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Employee') }}</span>
            <select v-model="form.employee" class="field">
              <option value="" disabled>{{ __('Choose') }}</option>
              <option v-for="person in data.people" :key="person.name" :value="person.name">{{ tidyName(person.employee_name) }}</option>
            </select>
          </label>
          <label class="block">
            <span class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Date') }}</span>
            <input v-model="form.date" type="date" class="field" :max="today()" required />
          </label>
        </template>
        <NoteFields v-model:text="form.text" v-model:voice="form.voice" :label="__('What was wrong?')" @busy="recording = $event" />
        <p v-if="form.error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ form.error }}</p>
        <div class="grid grid-cols-2 gap-3">
          <AppButton variant="light" :disabled="saving" @click="form.open = false">{{ __('Back') }}</AppButton>
          <AppButton type="submit" :loading="saving" :disabled="recording">{{ __('Save') }}</AppButton>
        </div>
      </form>
    </PopUp>
  </div>
</template>
