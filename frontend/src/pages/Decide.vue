<script setup>
import { reactive, ref } from 'vue'
import IconDone from '~icons/lucide/scale'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import MistakeHistory from '../components/MistakeHistory.vue'
import NoteFields from '../components/NoteFields.vue'
import PageState from '../components/PageState.vue'
import PopUp from '../components/PopUp.vue'
import { useLoader } from '../composables/useLoader'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { refreshCounts, tidyName } from '../session'
import { showNotice } from '../undo'

const { data, error, load } = useLoader(() => get('mistakes.escalations'))
const recording = ref(false)
const saving = ref(false)
const form = reactive({ open: false, mistake: null, uphold: true, text: '', voice: '', error: '' })

function openForm(mistake, uphold) {
  Object.assign(form, { open: true, mistake, uphold, text: '', voice: '', error: '' })
}

async function save() {
  saving.value = true
  form.error = ''
  try {
    await post('mistakes.decide', { name: form.mistake.name, uphold: form.uphold ? 1 : 0, note: form.text, voice_note: form.voice })
    form.open = false
    showNotice(form.uphold ? __('Upheld: this mistake counts') : __('Dismissed: this mistake does not count'))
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
    <h1 class="text-[22px] font-bold text-slate-900">{{ __('Mistakes to decide') }}</h1>
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!data.length" :icon="IconDone" :title="__('Nothing to decide')" :body="__('Denied and unanswered mistakes will show here.')" />
      <div v-else class="space-y-3">
        <article v-for="mistake in data" :key="mistake.name" class="card p-4">
          <h3 class="text-[17px] font-semibold text-slate-900">{{ tidyName(mistake.employee_name) }}</h3>
          <p class="mb-3 mt-0.5 text-[14px] text-slate-600"><template v-if="mistake.task_title">{{ mistake.task_title }} · </template>{{ shortDate(mistake.mistake_date) }}</p>
          <MistakeHistory :mistake="mistake" />
          <div v-if="mistake.can_decide" class="mt-4 grid grid-cols-2 gap-3">
            <AppButton variant="light" class="flex-col !gap-0 !px-2" @click="openForm(mistake, false)">{{ __('Dismiss') }}<span class="text-[12px] font-normal text-slate-600">{{ __('Does not count') }}</span></AppButton>
            <AppButton variant="danger" class="flex-col !gap-0 !px-2" @click="openForm(mistake, true)">{{ __('Uphold') }}<span class="text-[12px] font-normal">{{ __('Counts as a mistake') }}</span></AppButton>
          </div>
          <p v-else class="mt-4 rounded-xl bg-slate-100 px-4 py-3 text-[14px] text-slate-700">{{ __('You are part of this one, so another manager will decide.') }}</p>
        </article>
      </div>
    </PageState>

    <PopUp v-model="form.open" :title="form.uphold ? __('Uphold this mistake?') : __('Dismiss this mistake?')" :hint="form.uphold ? __('It will count for {0}.', [tidyName(form.mistake?.employee_name)]) : __('It will not count.')">
      <form class="space-y-4" @submit.prevent="save">
        <NoteFields v-model:text="form.text" v-model:voice="form.voice" :label="__('Note (if you want)')" @busy="recording = $event" />
        <p v-if="form.error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ form.error }}</p>
        <div class="grid grid-cols-2 gap-3">
          <AppButton variant="light" :disabled="saving" @click="form.open = false">{{ __('Back') }}</AppButton>
          <AppButton type="submit" :variant="form.uphold ? 'danger' : 'primary'" :loading="saving" :disabled="recording">{{ form.uphold ? __('Uphold') : __('Dismiss') }}</AppButton>
        </div>
      </form>
    </PopUp>
  </div>
</template>
