<script setup>
import { computed, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import IconPlus from '~icons/lucide/plus'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import NoteFields from '../components/NoteFields.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import PopUp from '../components/PopUp.vue'
import RecordMistake from '../components/RecordMistake.vue'
import SaidBlock from '../components/SaidBlock.vue'
import StaffTask from '../components/StaffTask.vue'
import { useLoader } from '../composables/useLoader'
import { dateTime, rangeLabel } from '../dates'
import { __ } from '../i18n'
import { refreshCounts, session, tidyName } from '../session'
import { showNotice } from '../undo'

const { name } = useRoute().params
const { data, error, load } = useLoader(() => get('team.review_details', { name }))
const form = reactive({ open: false, correct: true, text: '', voice: '', error: '' })
const mistake = reactive({ open: false, task: null })
const recording = ref(false)
const saving = ref(false)
const waiting = computed(() => data.value.result === 'Pending')
// a mistake that was missed goes through the normal flow, from this same screen
const canRecord = computed(() => !data.value.is_checker && data.value.result === 'Not Correct' && data.value.can_review && session.boot.employee)

function ask(correct) {
  Object.assign(form, { open: true, correct, text: '', voice: '', error: '' })
}

async function save() {
  if (!form.correct && data.value.is_checker && !form.text.trim()) return (form.error = __('Please write what the checker missed.'))
  saving.value = true
  form.error = ''
  try {
    await post('team.submit_review', { name, correct: form.correct ? 1 : 0, remarks: form.text, voice_note: form.voice })
    form.open = false
    showNotice(__('Review saved'))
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
    <PageTitle :title="data ? tidyName(data.employee_name) : __('Weekly review')" :sub="data ? rangeLabel(data.week_start, data.week_end) : ''" back="/reviews" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <div class="card p-4">
        <p class="text-[16px] font-semibold text-slate-900">{{ data.is_checker ? __('Noted no mistakes in the work they check') : __('No mistakes were recorded this week') }}</p>
        <p v-if="data.unchecked" class="mt-1 text-[14px] font-medium text-amber-800">{{ __('{0} of {1} were not checked at all.', [data.unchecked, data.tasks.length]) }}</p>
        <template v-if="waiting && data.can_review">
          <p class="mt-1 text-[14px] text-slate-600">{{ __('Look at the work below. Is this right?') }}</p>
          <div class="mt-3 grid grid-cols-2 gap-3">
            <AppButton variant="danger" class="!px-2" @click="ask(false)">{{ __('Not correct') }}</AppButton>
            <AppButton variant="done" class="!px-2" @click="ask(true)">{{ __('Correct') }}</AppButton>
          </div>
        </template>
        <p v-else-if="waiting" class="mt-1 text-[14px] text-slate-600">{{ __('Waiting for a manager to review.') }}</p>
        <SaidBlock v-else class="mt-3" :who="__('{0}, by {1}', [data.result === 'Correct' ? __('Correct') : __('Not correct'), tidyName(data.reviewer_name)])" :when="dateTime(data.reviewed_on)" :text="data.remarks" :voice="data.voice_note" />
        <AppButton v-if="canRecord" class="mt-3 w-full" @click="Object.assign(mistake, { open: true, task: null })"><IconPlus class="h-5 w-5" aria-hidden="true" />{{ __('Record the missed mistake') }}</AppButton>
      </div>

      <h2 class="mb-2.5 mt-6 text-[16px] font-semibold text-slate-900">{{ data.is_checker ? __('Work they had to check') : __('Work this week') }}</h2>
      <div class="space-y-3">
        <StaffTask v-for="task in data.tasks" :key="task.name" :task="task" :named="data.is_checker">
          <AppButton v-if="canRecord && task.status === 'Completed'" variant="light" class="mt-3 !min-h-[44px] !text-red-700" @click="Object.assign(mistake, { open: true, task })">{{ __('Mistake in this work') }}</AppButton>
        </StaffTask>
      </div>
      <RecordMistake v-model="mistake.open" :task="mistake.task" :people="[{ name: data.employee, employee_name: data.employee_name }]" :day="data.week_end" @saved="load" />
    </PageState>

    <PopUp v-model="form.open" :title="form.correct ? __('Mark as correct?') : __('Mark as not correct?')" :hint="data ? tidyName(data.employee_name) : ''">
      <form class="space-y-4" @submit.prevent="save">
        <NoteFields v-model:text="form.text" v-model:voice="form.voice" :label="!form.correct && data.is_checker ? __('What did the checker miss?') : __('Note (if you want)')" @busy="recording = $event" />
        <p v-if="form.error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ form.error }}</p>
        <div class="grid grid-cols-2 gap-3">
          <AppButton variant="light" :disabled="saving" @click="form.open = false">{{ __('Back') }}</AppButton>
          <AppButton type="submit" :variant="form.correct ? 'done' : 'danger'" :loading="saving" :disabled="recording">{{ __('Save') }}</AppButton>
        </div>
      </form>
    </PopUp>
  </div>
</template>
