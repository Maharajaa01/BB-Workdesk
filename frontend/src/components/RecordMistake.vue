<script setup>
// Records a mistake on a finished task, or for an employee without a task.
import { computed, reactive, ref, watch } from 'vue'
import { post } from '../api'
import { todayInIndia } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'
import { showNotice } from '../undo'
import AppButton from './AppButton.vue'
import NoteFields from './NoteFields.vue'
import PopUp from './PopUp.vue'

const open = defineModel({ type: Boolean, default: false })
const props = defineProps({
  task: { type: Object, default: null },
  people: { type: Array, default: () => [] },
  day: { type: String, default: '' }, // the date offered first
})
const emit = defineEmits(['saved'])
const form = reactive({ employee: '', date: '', text: '', voice: '', error: '' })
const recording = ref(false)
const saving = ref(false)
const title = computed(() => (props.task ? __('Mistake in {0}', [props.task.title]) : __('Record a mistake')))
const only = computed(() => (props.people.length === 1 ? props.people[0] : null))
const hint = computed(() => tidyName(props.task?.employee_name || only.value?.employee_name))

watch(open, (value) => {
  if (value) Object.assign(form, { employee: only.value?.name || '', date: props.day || todayInIndia(), text: '', voice: '', error: '' })
})

async function save() {
  if (!props.task && !form.employee) return (form.error = __('Please choose the employee.'))
  if (!form.text.trim() && !form.voice) return (form.error = __('Please describe the mistake or add a voice note.'))
  form.error = ''
  saving.value = true
  try {
    await post('mistakes.record_mistake', {
      description: form.text,
      voice_note: form.voice,
      ...(props.task ? { task: props.task.name } : { employee: form.employee, mistake_date: form.date }),
    })
    open.value = false
    showNotice(__('Mistake recorded'))
    emit('saved')
  } catch (reason) {
    form.error = reason.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <PopUp v-model="open" :title="title" :hint="hint">
    <form class="space-y-4" @submit.prevent="save">
      <template v-if="!task">
        <label v-if="!only" class="block">
          <span class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Employee') }}</span>
          <select v-model="form.employee" class="field">
            <option value="" disabled>{{ __('Choose') }}</option>
            <option v-for="person in people" :key="person.name" :value="person.name">{{ tidyName(person.employee_name) }}</option>
          </select>
        </label>
        <label class="block">
          <span class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Date') }}</span>
          <input v-model="form.date" type="date" class="field" :max="todayInIndia()" required />
        </label>
      </template>
      <NoteFields v-model:text="form.text" v-model:voice="form.voice" :label="__('What was wrong?')" @busy="recording = $event" />
      <p v-if="form.error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ form.error }}</p>
      <div class="grid grid-cols-2 gap-3">
        <AppButton variant="light" :disabled="saving" @click="open = false">{{ __('Back') }}</AppButton>
        <AppButton type="submit" :loading="saving" :disabled="recording">{{ __('Save') }}</AppButton>
      </div>
    </form>
  </PopUp>
</template>
