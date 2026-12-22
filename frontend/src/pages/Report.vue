<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IconDownload from '~icons/lucide/download'
import IconNone from '~icons/lucide/check-circle'
import { get, methodUrl } from '../api'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import PeriodStepper from '../components/PeriodStepper.vue'
import { useLoader } from '../composables/useLoader'
import { monthLabel, rangeLabel, shortDate } from '../dates'
import { session, tidyName } from '../session'

const route = useRoute()
const router = useRouter()
const { key } = route.params
// kept in the address, so coming back from an employee shows the same report
const filters = () => ({ key, day: route.query.day, employee: route.query.employee })
const { data, error, load } = useLoader(() => get('reports.run_report', filters()))
watch(() => [route.query.day, route.query.employee], () => route.path === `/reports/${key}` && load())
const change = (query) => router.replace({ query: { ...route.query, ...query } })

const people = ref([])
onMounted(async () => {
  if (session.boot.sees_all) people.value = await get('team.people').catch(() => [])
})
const label = computed(() => (data.value.period === 'month' ? monthLabel(data.value.start) : rangeLabel(data.value.start, data.value.end)))
const first = computed(() => data.value.columns[0])
const more = computed(() => data.value.columns.slice(1))
const show = (row, column) => {
  const value = row[column.key]
  if (value && column.type.startsWith('name')) return tidyName(value)
  if (column.type === 'date') return shortDate(value)
  return value === 0 || value ? value : '–'
}
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="data?.title || __('Report')" back="/reports" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <div class="grid gap-3 sm:grid-cols-2">
        <label v-if="data.period === 'day'" class="block"><span class="label">{{ __('Date') }}</span><input type="date" class="field" :value="data.start" :max="data.today" @change="change({ day: $event.target.value || undefined })" /></label>
        <label v-if="session.boot.sees_all" class="block"><span class="label">{{ __('Employee') }}</span>
          <select class="field" :value="data.employee || ''" @change="change({ employee: $event.target.value || undefined })">
            <option value="">{{ __('Everyone') }}</option>
            <option v-for="person in people" :key="person.name" :value="person.name">{{ tidyName(person.employee_name) }}</option>
          </select>
        </label>
      </div>
      <PeriodStepper v-if="data.period !== 'day'" class="mt-3" :label="label" :next="data.next" @earlier="change({ day: data.previous })" @later="change({ day: data.next })" />

      <div class="card mt-3 flex items-center justify-between gap-3 p-4">
        <p><span class="block text-[26px] font-bold tabular-nums leading-tight text-slate-900">{{ data.total.value }}</span><span class="text-[14px] text-slate-600">{{ data.total.label }}</span></p>
        <a :href="methodUrl('reports.export_report', filters())" download class="inline-flex min-h-[48px] items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 font-semibold text-slate-800 hover:bg-slate-50"><IconDownload class="h-5 w-5" aria-hidden="true" />{{ __('Excel') }}</a>
      </div>

      <EmptyState v-if="!data.rows.length" class="mt-4" :icon="IconNone" :title="__('Nothing to show')" />
      <template v-else>
        <!-- phone: one card for each row -->
        <div class="mt-4 space-y-3 sm:hidden">
          <article v-for="(row, index) in data.rows" :key="index" class="card p-4">
            <h2 class="break-words text-[16px] font-semibold text-slate-900">{{ show(row, first) }}</h2>
            <dl class="mt-1 space-y-0.5 text-[14px]">
              <div v-for="column in more" :key="column.key" class="flex justify-between gap-4"><dt class="shrink-0 text-slate-600">{{ column.label }}</dt><dd class="min-w-0 break-words text-right font-medium text-slate-900">{{ show(row, column) }}</dd></div>
            </dl>
            <RouterLink v-if="row.link" :to="row.link" class="mt-1 inline-flex min-h-[44px] items-center font-semibold text-brand-700">{{ row.link_label || __('Show the mistakes') }}</RouterLink>
          </article>
        </div>
        <!-- wider screens: a table -->
        <div class="card mt-4 hidden overflow-x-auto sm:block">
          <table class="w-full text-left text-[14px]">
            <thead><tr class="border-b border-slate-200 text-slate-600"><th v-for="column in data.columns" :key="column.key" scope="col" class="px-4 py-3 font-medium" :class="column.type === 'number' && 'text-right'">{{ column.label }}</th></tr></thead>
            <tbody>
              <tr v-for="(row, index) in data.rows" :key="index" class="border-b border-slate-100 last:border-0">
                <td v-for="column in data.columns" :key="column.key" class="px-4 py-3 align-top" :class="column.type === 'number' ? 'text-right tabular-nums' : 'break-words'">
                  <RouterLink v-if="row.link && (row.link_label ? column.key === 'title' : column.type === 'name')" :to="row.link" class="font-semibold text-brand-700 hover:underline">{{ show(row, column) }}</RouterLink>
                  <template v-else>{{ show(row, column) }}</template>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="data.row_count > data.rows.length" class="mt-3 text-[14px] text-slate-600">{{ __('Showing the first {0} of {1}. The Excel file has all of them.', [data.rows.length, data.row_count]) }}</p>
      </template>
    </PageState>
  </div>
</template>
