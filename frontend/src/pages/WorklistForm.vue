<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import PopUp from '../components/PopUp.vue'
import ReasonPopUp from '../components/ReasonPopUp.vue'
import VoiceRecorder from '../components/VoiceRecorder.vue'
import { shortDate, todayInIndia } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'
import { showNotice } from '../undo'

const { name } = useRoute().params
const router = useRouter()
const FREQUENCIES = ['Daily', 'Weekly', 'Monthly', 'One Time']
const WEEKDAYS = ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']
const form = reactive({
  title: '', instructions: '', employee: '', checker: '', frequency: 'Daily',
  ...Object.fromEntries(WEEKDAYS.map((day) => [day, 0])),
  day_of_month: 1, dates_of_month: '', date_later: 0, one_time_date: todayInIndia(), start_date: todayInIndia(), end_date: '', voice_note: '',
})
const plan = ref('days') // how weekly and monthly work is planned: days, dates or later
const chosen = ref([]) // dates of the month
const PLANS = { Weekly: { days: 'Days', dates: 'Dates', later: 'Decide later' }, Monthly: { dates: 'Dates', later: 'Decide later' } }
const by = computed(() => (PLANS[form.frequency] ? (PLANS[form.frequency][plan.value] ? plan.value : 'dates') : ''))
const toggleDate = (day) => (chosen.value = chosen.value.includes(day) ? chosen.value.filter((other) => other !== day) : [...chosen.value, day].sort((a, b) => a - b))
/** What is sent to the server: only the way of planning that is on the screen. */
const values = () => ({
  ...form,
  ...(by.value === 'days' ? {} : Object.fromEntries(WEEKDAYS.map((day) => [day, 0]))),
  dates_of_month: by.value === 'dates' ? chosen.value.join(',') : '',
  day_of_month: by.value === 'dates' ? chosen.value[0] || 0 : 0,
  date_later: by.value === 'later' ? 1 : 0,
})
const newDate = ref('')
const planning = ref(false)
const people = ref(null)
const saved = ref(null) // the worklist as it is on the server
const loadError = ref('')
const error = ref('')
const recording = ref(false)
const saving = ref(false)
const reminding = ref(false)
const stopping = ref(false)
const cancelPending = ref(true)
const dates = ref([])

// loaded once: refreshing in the background would undo what is being typed
async function load() {
  loadError.value = ''
  try {
    const [staff, worklist] = await Promise.all([get('team.people'), name ? get('worklists.get_worklist', { name }) : null])
    if (worklist) {
      saved.value = worklist
      for (const key of Object.keys(form)) form[key] = worklist[key] ?? ''
      chosen.value = String(worklist.dates_of_month || worklist.day_of_month || '').split(',').filter(Boolean).map(Number)
      plan.value = worklist.date_later ? 'later' : worklist.dates_of_month ? 'dates' : 'days'
      form.one_time_date = worklist.one_time_date || todayInIndia()
    }
    people.value = staff
  } catch (reason) {
    loadError.value = reason.message
  }
}
onMounted(load)

// someone who has since left stays visible on their old worklist
const choices = (current) => {
  const list = people.value.map((person) => ({ value: person.name, label: tidyName(person.employee_name) }))
  return current && !list.some(({ value }) => value === current) ? [{ value: current, label: __('{0} (left)', [current]) }, ...list] : list
}
const active = computed(() => !saved.value || saved.value.is_active)

let timer
let latest = 0
watch(
  () => [people.value, form.employee, form.frequency, by.value, chosen.value, form.one_time_date, form.start_date, form.end_date, ...WEEKDAYS.map((day) => form[day])],
  () => {
    clearTimeout(timer)
    const mine = ++latest
    timer = setTimeout(async () => {
      if (!people.value || !form.employee) return (dates.value = [])
      try {
        const result = await post('worklists.preview_dates', { values: values() })
        if (mine === latest) dates.value = result
      } catch {
        if (mine === latest) dates.value = []
      }
    }, 300)
  },
)

function submit() {
  error.value = ''
  if (!form.title.trim()) return (error.value = __('Please enter a title.'))
  if (!form.employee) return (error.value = __('Please choose the employee.'))
  if (by.value === 'dates' && !chosen.value.length) return (error.value = __('Please choose at least one date.'))
  if (by.value === 'days' && !WEEKDAYS.some((day) => form[day])) return (error.value = __('Please choose at least one day of the week.'))
  if (!form.voice_note) return (reminding.value = true)
  save()
}

async function save() {
  reminding.value = false
  saving.value = true
  try {
    await post('worklists.save_worklist', { values: values(), name })
    showNotice(__('Worklist saved'))
    router.replace({ path: '/worklists', query: { tab: form.frequency === 'One Time' ? 'Daily' : form.frequency } })
  } catch (reason) {
    error.value = reason.message
  } finally {
    saving.value = false
  }
}

async function addDate() {
  planning.value = true
  error.value = ''
  try {
    const { day } = await post('worklists.choose_date', { name, day: newDate.value })
    showNotice(__('Work planned for {0}', [shortDate(day)]))
    newDate.value = ''
    saved.value = await get('worklists.get_worklist', { name })
  } catch (reason) {
    showNotice(reason.message, { tone: 'error' })
  } finally {
    planning.value = false
  }
}

async function stop(reason) {
  await post('worklists.stop_worklist', { name, reason, cancel_pending: cancelPending.value ? 1 : 0 })
  showNotice(__('Worklist stopped'))
  await load()
}

async function restart() {
  saving.value = true
  error.value = ''
  try {
    await post('worklists.restart_worklist', { name })
    showNotice(__('Worklist started again'))
    await load()
  } catch (reason) {
    error.value = reason.message
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="name ? __('Edit worklist') : __('New worklist')" back="/worklists" />
    <PageState :error="loadError" :ready="!!people" @retry="load">
      <p v-if="!active" class="mb-4 rounded-xl bg-slate-200/70 px-4 py-3 text-[14px] text-slate-700">{{ __('Stopped: {0}', [saved.stop_reason || '']) }}</p>
      <form v-if="active && saved?.date_later" class="card mb-4 space-y-3 p-4 sm:p-5" @submit.prevent="addDate">
        <p v-if="saved.planned.length" class="text-[15px] text-slate-800">{{ __('Planned: {0}', [saved.planned.map(shortDate).join(', ')]) }}</p>
        <label class="block"><span class="label">{{ __('Choose the date for this work') }}</span><input v-model="newDate" type="date" class="field" :min="saved.start_date > todayInIndia() ? saved.start_date : todayInIndia()" :max="saved.end_date || undefined" required /></label>
        <AppButton type="submit" class="w-full" :loading="planning">{{ __('Add this date') }}</AppButton>
      </form>
      <form class="card space-y-5 p-4 sm:p-5" @submit.prevent="submit">
        <label class="block"><span class="label">{{ __('Work') }}</span><input v-model="form.title" class="field" maxlength="140" /></label>
        <label class="block"><span class="label">{{ __('Employee') }}</span>
          <select v-model="form.employee" class="field"><option value="" disabled>{{ __('Choose') }}</option><option v-for="person in choices(form.employee)" :key="person.value" :value="person.value">{{ person.label }}</option></select>
        </label>
        <label class="block"><span class="label">{{ __('Checker (if any)') }}</span>
          <select v-model="form.checker" class="field"><option value="">{{ __('No checker') }}</option><option v-for="person in choices(form.checker).filter(({ value }) => value !== form.employee)" :key="person.value" :value="person.value">{{ person.label }}</option></select>
        </label>

        <fieldset>
          <legend class="label">{{ __('How often') }}</legend>
          <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
            <button v-for="item in FREQUENCIES" :key="item" type="button" class="choice" :class="form.frequency === item && 'choice-on'" :aria-pressed="form.frequency === item" @click="form.frequency = item">{{ item === 'One Time' ? __('One time') : __(item) }}</button>
          </div>
        </fieldset>
        <fieldset v-if="by">
          <legend class="label">{{ __('Plan by') }}</legend>
          <div class="grid gap-2" :class="form.frequency === 'Weekly' ? 'grid-cols-3' : 'grid-cols-2'">
            <button v-for="(text, key) in PLANS[form.frequency]" :key="key" type="button" class="choice" :class="by === key && 'choice-on'" :aria-pressed="by === key" @click="plan = key">{{ __(text) }}</button>
          </div>
          <p v-if="by === 'later'" class="mt-1 text-[13px] text-slate-600">{{ __('No work is created until you choose a date here after saving.') }}</p>
        </fieldset>
        <fieldset v-if="by === 'days'">
          <legend class="label">{{ __('Days') }}</legend>
          <div class="grid grid-cols-4 gap-2 sm:grid-cols-7">
            <button v-for="day in WEEKDAYS" :key="day" type="button" class="choice !px-0" :class="form[day] && 'choice-on'" :aria-pressed="!!form[day]" @click="form[day] = form[day] ? 0 : 1">{{ __(day.charAt(0).toUpperCase() + day.slice(1, 3)) }}</button>
          </div>
        </fieldset>
        <fieldset v-if="by === 'dates'">
          <legend class="label">{{ __('Dates of the month') }}</legend>
          <div class="grid grid-cols-7 gap-1.5">
            <button v-for="day in 31" :key="day" type="button" class="choice !px-0" :class="chosen.includes(day) && 'choice-on'" :aria-pressed="chosen.includes(day)" @click="toggleDate(day)">{{ day }}</button>
          </div>
          <p v-if="chosen.some((day) => day > 28)" class="mt-1 text-[13px] text-slate-600">{{ __('In shorter months it falls on the last day.') }}</p>
        </fieldset>
        <label v-if="form.frequency === 'One Time'" class="block"><span class="label">{{ __('Date') }}</span><input v-model="form.one_time_date" type="date" class="field" required /></label>
        <div v-else class="grid gap-5 sm:grid-cols-2">
          <label class="block"><span class="label">{{ __('Start date') }}</span><input v-model="form.start_date" type="date" class="field" required /></label>
          <label class="block"><span class="label">{{ __('End date (if any)') }}</span><input v-model="form.end_date" type="date" class="field" :min="form.start_date" /></label>
        </div>
        <div v-if="dates.length" class="rounded-xl bg-brand-50 p-4" aria-live="polite">
          <p class="text-[14px] font-semibold text-slate-900">{{ __('Next dates') }}</p>
          <ul class="mt-1 space-y-0.5 text-[15px] text-slate-800">
            <li v-for="item in dates" :key="item.planned">{{ shortDate(item.due) }}<span v-if="item.moved" class="text-[13px] text-slate-600"> · {{ __('{0} is a day off', [shortDate(item.planned)]) }}</span></li>
          </ul>
        </div>

        <label class="block"><span class="label">{{ __('Instructions (if any)') }}</span><textarea v-model="form.instructions" rows="3" class="field h-auto min-h-[88px] py-3" /></label>
        <div>
          <span class="label">{{ __('Voice note') }}</span>
          <VoiceRecorder v-model="form.voice_note" @busy="recording = $event" />
        </div>
        <p v-if="error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ error }}</p>
        <AppButton type="submit" class="w-full" :loading="saving" :disabled="recording">{{ __('Save') }}</AppButton>
      </form>
      <AppButton v-if="name && active" variant="light" class="mt-4 w-full !text-red-700" :disabled="saving" @click="((cancelPending = true), (stopping = true))">{{ __('Stop this worklist') }}</AppButton>
      <AppButton v-if="name && !active" variant="light" class="mt-4 w-full" :loading="saving" @click="restart">{{ __('Start again') }}</AppButton>
    </PageState>

    <PopUp v-model="reminding" :title="__('Add a voice note?')" :hint="__('This work has no voice note. A voice note helps the employee understand the work.')">
      <div class="grid gap-3">
        <AppButton @click="reminding = false">{{ __('Add voice note') }}</AppButton>
        <AppButton variant="light" @click="save">{{ __('Save without it') }}</AppButton>
      </div>
    </PopUp>
    <ReasonPopUp v-model="stopping" :title="__('Stop this worklist?')" :hint="__('No new work will be created from it.')" :button="__('Stop')" :action="stop">
      <label v-if="saved?.pending" class="flex min-h-[44px] items-center gap-3 text-[15px] text-slate-800"><input v-model="cancelPending" type="checkbox" class="tick" />{{ __('Also cancel its pending work ({0})', [saved.pending]) }}</label>
    </ReasonPopUp>
  </div>
</template>
