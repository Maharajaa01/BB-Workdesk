<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IconPlus from '~icons/lucide/plus'
import IconList from '~icons/lucide/list-todo'
import { get } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import WorklistCard from '../components/WorklistCard.vue'
import { useLoader } from '../composables/useLoader'
import { shortDate } from '../dates'

const route = useRoute()
const router = useRouter()
const { data, error, load } = useLoader(() => get('worklists.list_worklists'))
const TABS = ['Daily', 'Weekly', 'Monthly']
const tab = computed(() => (TABS.includes(route.query.tab) ? route.query.tab : 'Daily'))
const search = ref('')
const found = computed(() => {
  const wanted = search.value.trim().toLowerCase()
  return data.value.worklists.filter((item) => `${item.title} ${item.employee_name}`.toLowerCase().includes(wanted))
})
const running = (frequency) => found.value.filter((item) => item.is_active && item.frequency === frequency)
const monthly = computed(() => running('Monthly').filter((item) => !item.date_later).sort((a, b) => a.day_of_month - b.day_of_month))
const oneTime = computed(() => running('One Time').sort((a, b) => (a.one_time_date < b.one_time_date ? 1 : -1)))
const undated = computed(() => running(tab.value).filter((item) => item.date_later))
const weeklyByDate = computed(() => running('Weekly').filter((item) => item.dates_of_month))
const stopped = computed(() => found.value.filter((item) => !item.is_active && (item.frequency === tab.value || (tab.value === 'Daily' && item.frequency === 'One Time'))))
const days = computed(() => data.value.week.map((day) => ({ ...day, items: running('Weekly').filter((item) => item[day.key]) })))
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__('Worklists')">
      <AppButton @click="router.push('/worklists/new')"><IconPlus class="h-5 w-5" aria-hidden="true" />{{ __('New') }}</AppButton>
    </PageTitle>
    <PageState :error="error" :ready="!!data" @retry="load">
      <div class="grid grid-cols-3 rounded-2xl bg-slate-200/70 p-1" role="group" :aria-label="__('Worklists')">
        <button v-for="key in TABS" :key="key" type="button" class="min-h-[44px] rounded-xl text-[15px] font-semibold transition" :class="tab === key ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600'" :aria-pressed="tab === key" @click="router.replace({ query: { tab: key } })">{{ __(key) }}</button>
      </div>
      <input v-model="search" type="search" class="field mt-3" :placeholder="__('Search work or employee')" :aria-label="__('Search work or employee')" />

      <div class="mt-4 space-y-3">
        <template v-if="tab === 'Weekly'">
          <section v-for="day in days" :key="day.key" class="pb-2">
            <h2 class="mb-2 flex items-center gap-2 text-[16px] font-semibold" :class="day.date === data.today ? 'text-brand-700' : 'text-slate-900'">
              {{ shortDate(day.date) }}<span v-if="day.date === data.today" class="rounded-full bg-brand-50 px-2 py-0.5 text-[12px]">{{ __('Today') }}</span>
            </h2>
            <div v-if="day.items.length" class="space-y-3"><WorklistCard v-for="item in day.items" :key="item.name" :worklist="item" /></div>
            <p v-else class="text-[14px] text-slate-600">{{ __('No weekly work') }}</p>
          </section>
          <template v-if="weeklyByDate.length">
            <h2 class="pt-3 text-[16px] font-semibold text-slate-900">{{ __('On dates of the month') }}</h2>
            <WorklistCard v-for="item in weeklyByDate" :key="item.name" :worklist="item" />
          </template>
        </template>
        <template v-else>
          <WorklistCard v-for="item in tab === 'Daily' ? running('Daily') : monthly" :key="item.name" :worklist="item" />
          <EmptyState v-if="!(tab === 'Daily' ? running('Daily') : monthly).length && !undated.length" :icon="IconList" :title="tab === 'Daily' ? __('No daily worklists') : __('No monthly worklists')" />
          <template v-if="tab === 'Daily' && oneTime.length">
            <h2 class="pt-3 text-[16px] font-semibold text-slate-900">{{ __('One time') }}</h2>
            <WorklistCard v-for="item in oneTime" :key="item.name" :worklist="item" />
          </template>
        </template>
        <template v-if="undated.length">
          <h2 class="pt-3 text-[16px] font-semibold text-slate-900">{{ __('Date decided later') }}</h2>
          <WorklistCard v-for="item in undated" :key="item.name" :worklist="item" />
        </template>
        <template v-if="stopped.length">
          <h2 class="pt-3 text-[16px] font-semibold text-slate-900">{{ __('Stopped') }}</h2>
          <WorklistCard v-for="item in stopped" :key="item.name" :worklist="item" />
        </template>
      </div>
    </PageState>
  </div>
</template>
