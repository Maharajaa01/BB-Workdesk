<script setup>
import { computed, ref } from 'vue'
import IconRight from '~icons/lucide/chevron-right'
import IconNobody from '~icons/lucide/user-x'
import { get } from '../api'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import { useLoader } from '../composables/useLoader'
import { shortDate } from '../dates'
import { tidyName } from '../session'

const { data, error, load } = useLoader(() => get('team.overview'))
const TILES = [
  { key: 'done_today', kind: 'done', label: 'Done today', look: 'text-emerald-700' },
  { key: 'pending', kind: 'pending', label: 'Pending work', look: 'text-amber-800' },
  { key: 'awaiting', kind: 'awaiting', label: 'Waiting for reply', look: 'text-slate-900' },
  { key: 'escalated', kind: 'escalated', label: 'Manager to decide', look: 'text-red-700' },
]
const search = ref('')
const found = computed(() => {
  const wanted = search.value.trim().toLowerCase()
  return data.value.employees.filter((person) => (person.employee_name || '').toLowerCase().includes(wanted))
})
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__('Team')" :sub="data ? shortDate(data.today) : ''" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <RouterLink v-for="tile in TILES" :key="tile.key" :to="`/team/list/${tile.kind}`" class="card block p-4 transition hover:border-brand-500">
          <span class="block text-[26px] font-bold tabular-nums leading-tight" :class="tile.look">{{ data[tile.key] }}</span>
          <span class="text-[14px] text-slate-600">{{ __(tile.label) }}</span>
        </RouterLink>
      </div>
      <p v-if="data.nobody_to_decide" class="mt-4 rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700">{{ __('{0} mistakes have no manager who can decide, because the managers are part of them.', [data.nobody_to_decide]) }}</p>

      <section class="mt-6">
        <h2 class="mb-2.5 text-[16px] font-semibold text-slate-900">{{ __('Employees') }}</h2>
        <input v-model="search" type="search" class="field mb-3" :placeholder="__('Search by name')" :aria-label="__('Search by name')" />
        <EmptyState v-if="!found.length" :icon="IconNobody" :title="__('Nobody found')" />
        <div v-else class="card divide-y divide-slate-100 overflow-hidden">
          <RouterLink v-for="person in found" :key="person.name" :to="`/team/${encodeURIComponent(person.name)}`" class="flex min-h-[64px] items-center gap-3 px-4 py-2.5 hover:bg-slate-50">
            <span class="min-w-0 flex-1">
              <span class="block break-words font-semibold text-slate-900">{{ tidyName(person.employee_name) }}</span>
              <span class="flex flex-wrap gap-x-2 text-[13px]">
                <span :class="person.pending ? 'font-medium text-amber-800' : 'text-slate-600'">{{ person.pending ? __('{0} pending', [person.pending]) : __('No pending work') }}</span>
                <span v-if="person.awaiting" class="text-slate-600">· {{ __('{0} waiting for reply', [person.awaiting]) }}</span>
              </span>
            </span>
            <IconRight class="h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
          </RouterLink>
        </div>
      </section>
    </PageState>
  </div>
</template>
