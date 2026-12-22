<script setup>
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import IconRight from '~icons/lucide/chevron-right'
import IconReview from '~icons/lucide/calendar-check'
import { get } from '../api'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import { useLoader } from '../composables/useLoader'
import { rangeLabel } from '../dates'
import { tidyName } from '../session'

const route = useRoute()
const router = useRouter()
const { data, error, load } = useLoader(() => get('team.weekly_reviews', { week_start: route.query.week }))
watch(() => route.query.week, () => route.path === '/reviews' && load())
const GROUPS = [
  { start: 'Employee', title: 'Employees with no mistakes' },
  { start: 'Checker', title: 'Checkers who noted no mistakes' },
]
const groups = computed(() => GROUPS.map((group) => ({ ...group, rows: data.value.reviews.filter((row) => row.review_type.startsWith(group.start)) })).filter(({ rows }) => rows.length))
const LOOKS = {
  Pending: ['To review', 'bg-amber-100 text-amber-800'],
  Correct: ['Correct', 'bg-emerald-100 text-emerald-800'],
  'Not Correct': ['Not correct', 'bg-red-100 text-red-700'],
}
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__('Weekly review')" back="/me" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!data.weeks.length" :icon="IconReview" :title="__('No reviews yet')" :body="__('They are made every week for the week before.')" />
      <template v-else>
        <label class="block"><span class="label">{{ __('Week') }}</span>
          <select class="field" :value="data.week_start" @change="router.replace({ query: { week: $event.target.value } })">
            <option v-for="week in data.weeks" :key="week.week_start" :value="week.week_start">{{ rangeLabel(week.week_start, week.week_end) }}</option>
          </select>
        </label>
        <section v-for="group in groups" :key="group.start" class="mt-6">
          <h2 class="mb-2.5 text-[16px] font-semibold text-slate-900">{{ __(group.title) }}</h2>
          <div class="card divide-y divide-slate-100 overflow-hidden">
            <RouterLink v-for="row in group.rows" :key="row.name" :to="`/reviews/${encodeURIComponent(row.name)}`" class="flex min-h-[56px] items-center gap-3 px-4 py-2 hover:bg-slate-50">
              <span class="min-w-0 flex-1 break-words font-semibold text-slate-900">{{ tidyName(row.employee_name) }}</span>
              <span class="shrink-0 rounded-full px-2.5 py-1 text-[13px] font-semibold" :class="LOOKS[row.result][1]">{{ __(LOOKS[row.result][0]) }}</span>
              <IconRight class="h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
            </RouterLink>
          </div>
        </section>
      </template>
    </PageState>
  </div>
</template>
