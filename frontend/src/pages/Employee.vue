<script setup>
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IconPlus from '~icons/lucide/plus'
import IconDone from '~icons/lucide/check-circle'
import { get } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import MistakeCard from '../components/MistakeCard.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import PeriodStepper from '../components/PeriodStepper.vue'
import RecordMistake from '../components/RecordMistake.vue'
import SaidBlock from '../components/SaidBlock.vue'
import StaffTasks from '../components/StaffTasks.vue'
import { useLoader } from '../composables/useLoader'
import { monthLabel, rangeLabel, shortDate } from '../dates'
import { __ } from '../i18n'
import { session, tidyName } from '../session'

const route = useRoute()
const router = useRouter()
const PERIODS = [['day', 'Day'], ['week', 'Week'], ['month', 'Month']]
const TILES = [
  { key: 'pending', label: 'Pending work' },
  { key: 'confirmed', label: 'Confirmed mistakes' },
  { key: 'awaiting', label: 'Waiting for reply' },
  { key: 'escalated', label: 'Manager to decide' },
  { key: 'identified', label: 'Found in others' },
  { key: 'tasks', label: 'All work' },
]
// kept in the address, so going back shows the same thing
const period = computed(() => route.query.period || 'month')
const employee = route.params.employee
const { data, error, load } = useLoader(() => get('team.employee_profile', { employee, period: period.value, day: route.query.day }))
watch(() => [route.query.period, route.query.day], () => route.path.startsWith('/team/') && load())
const PLANNED = { key: 'planned', label: 'Planned work' }
const ahead = computed(() => data.value.start > data.value.today)
const tiles = computed(() => {
  if (ahead.value) return [PLANNED, ...TILES.filter(({ key }) => key === 'tasks')]
  return [...TILES, ...(data.value.planned?.length ? [PLANNED] : []), ...(data.value.missed_checks.length ? [{ key: 'missed_checks', label: 'Missed checks' }] : [])]
})
const show = computed(() => (tiles.value.some(({ key }) => key === route.query.show) ? route.query.show : tiles.value[0].key))
const planDates = ({ frequency, dates }) => (frequency === 'Daily' && dates.length > 1 ? __('Every working day ({0} days)', [dates.length]) : dates.map(shortDate).join(', '))
const label = computed(() => {
  const { period: shown, start, end } = data.value
  return shown === 'day' ? shortDate(start) : shown === 'week' ? rangeLabel(start, end) : monthLabel(start)
})

const change = (query) => router.replace({ query: { ...route.query, ...query } })
const list = ref(null)
async function choose(key) {
  await change({ show: key })
  await nextTick()
  list.value?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
}
const recording = reactive({ open: false })
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="data ? tidyName(data.employee.employee_name) : __('Employee')" :sub="data ? tidyName(data.employee.designation) : ''" back="/team" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <div class="grid grid-cols-3 rounded-2xl bg-slate-200/70 p-1" role="group" :aria-label="__('Period')">
        <button v-for="[key, text] in PERIODS" :key="key" type="button" class="min-h-[44px] rounded-xl text-[15px] font-semibold transition" :class="period === key ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600'" :aria-pressed="period === key" @click="change({ period: key, day: undefined })">{{ __(text) }}</button>
      </div>
      <PeriodStepper class="mt-3" :label="label" :next="data.next" @earlier="change({ day: data.previous })" @later="change({ day: data.next })" />

      <div class="mt-2 grid grid-cols-2 gap-2.5 sm:grid-cols-3">
        <button v-for="tile in tiles" :key="tile.key" type="button" class="card p-3 text-left transition" :class="show === tile.key && '!border-brand-600 ring-1 ring-brand-600'" :aria-pressed="show === tile.key" @click="choose(tile.key)">
          <span class="block text-[24px] font-bold tabular-nums leading-tight text-slate-900">{{ (data[tile.key] || []).length }}</span>
          <span class="text-[14px] text-slate-600">{{ __(tile.label) }}</span>
        </button>
      </div>

      <section ref="list" class="mt-6 scroll-mb-40">
        <h2 class="mb-2.5 text-[16px] font-semibold text-slate-900">
          {{ __(tiles.find(({ key }) => key === show)?.label || 'Missed checks') }}
          <span v-if="show === 'pending' && data.pending_day !== data.today" class="font-normal text-slate-600">· {{ __('on {0}', [shortDate(data.pending_day)]) }}</span>
        </h2>
        <p v-if="show === 'planned'" class="mb-3 text-[14px] text-slate-600">{{ __('Each work is given to the employee on its own day.') }}</p>
        <EmptyState v-if="!data[show]?.length" :icon="IconDone" :title="__('Nothing here')" />
        <StaffTasks v-else-if="show === 'pending' || show === 'tasks'" :tasks="data[show]" @changed="load" />
        <div v-else-if="show === 'planned'" class="space-y-3">
          <RouterLink v-for="item in data.planned" :key="item.name" :to="`/worklists/${encodeURIComponent(item.name)}`" class="card block p-4 transition hover:border-brand-500">
            <span class="block break-words text-[16px] font-semibold leading-snug text-slate-900">{{ item.title }}</span>
            <span class="mt-0.5 block text-[14px] text-slate-600">{{ __(item.frequency) }} · {{ planDates(item) }}</span>
            <span v-if="item.checker_name" class="block text-[14px] text-slate-600">{{ __('Checker: {0}', [tidyName(item.checker_name)]) }}</span>
          </RouterLink>
        </div>
        <div v-else-if="show === 'missed_checks'" class="space-y-3">
          <article v-for="item in data.missed_checks" :key="item.name" class="card p-4"><SaidBlock :who="__('Week {0}', [rangeLabel(item.week_start, item.week_end)])" :text="item.remarks" :voice="item.voice_note" /></article>
        </div>
        <div v-else class="space-y-3"><MistakeCard v-for="mistake in data[show]" :key="mistake.name" :mistake="mistake" /></div>
      </section>

      <AppButton v-if="session.boot.employee && !data.is_me && data.employee.status === 'Active'" variant="light" class="mt-4 w-full" @click="recording.open = true"><IconPlus class="h-5 w-5" aria-hidden="true" />{{ __('Record a mistake') }}</AppButton>
      <RecordMistake v-model="recording.open" :people="[data.employee]" @saved="load" />
    </PageState>
  </div>
</template>
