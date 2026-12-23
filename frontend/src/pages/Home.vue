<script setup>
import { computed, ref } from 'vue'
import IconNext from '~icons/lucide/chevron-right'
import IconClock from '~icons/lucide/clock'
import IconDone from '~icons/lucide/party-popper'
import IconOff from '~icons/lucide/wifi-off'
import IconPending from '~icons/lucide/clipboard-list'
import IconMistake from '~icons/lucide/alert-triangle'
import IconUser from '~icons/lucide/user-x'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import SkeletonCards from '../components/SkeletonCards.vue'
import TaskCard from '../components/TaskCard.vue'
import { useMyWork } from '../composables/useMyWork'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { session, tidyName } from '../session'

const TABS = [
  { key: 'daily', label: 'Daily', empty: 'No daily work today' },
  { key: 'weekly', label: 'Weekly', empty: 'No weekly work this week' },
  { key: 'monthly', label: 'Monthly', empty: 'No monthly work yet this month' },
]
const { work, error, load, busy, lateDays, done } = useMyWork()
const tab = ref('daily')
const current = computed(() => TABS.find(({ key }) => key === tab.value))
const left = (key) => work.value[key].filter((task) => task.status === 'Pending').length
const hello = computed(() => {
  const hour = new Date().getHours()
  return hour < 12 ? __('Good morning') : hour < 17 ? __('Good afternoon') : __('Good evening')
})
</script>

<template>
  <div class="space-y-5">
    <header class="rounded-3xl bg-gradient-to-br from-brand-500 via-brand-600 to-brand-800 p-5 text-white">
      <p class="text-[14px] text-white/90">{{ hello }}</p>
      <h1 class="break-words text-[22px] font-bold leading-tight">{{ tidyName(session.boot.full_name) }}</h1>
      <p v-if="work" class="mt-0.5 text-[14px] text-white/90">{{ shortDate(work.today) }}</p>
      <dl v-if="work" class="mt-4 grid grid-cols-2 gap-2.5">
        <div class="rounded-2xl bg-white/15 p-3">
          <dt class="flex items-center gap-1.5 text-[13px] text-white"><IconPending class="h-4 w-4 shrink-0" aria-hidden="true" />{{ __('Pending work') }}</dt>
          <dd class="mt-0.5 text-[26px] font-bold tabular-nums leading-tight">{{ work.pending_count }}</dd>
        </div>
        <RouterLink to="/mistakes" class="block rounded-2xl bg-white/15 p-3 transition hover:bg-white/25">
          <dt class="flex items-center gap-1.5 text-[13px] text-white"><IconMistake class="h-4 w-4 shrink-0" aria-hidden="true" />{{ __('Mistakes this month') }}</dt>
          <dd class="mt-0.5 text-[26px] font-bold tabular-nums leading-tight">{{ work.mistakes_this_month }}</dd>
        </RouterLink>
      </dl>
    </header>

    <EmptyState v-if="!session.boot.employee" :icon="IconUser" :title="__('No work list for this login')" :body="__('This login is not linked to a staff record.')" />
    <EmptyState v-else-if="error" :icon="IconOff" :title="__('Could not load your work')" :body="error">
      <AppButton @click="load">{{ __('Try again') }}</AppButton>
    </EmptyState>
    <SkeletonCards v-else-if="!work" />

    <template v-else>
      <RouterLink v-if="lateDays.length" to="/pending" class="flex min-h-[72px] items-center gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 transition hover:bg-amber-100">
        <IconClock class="h-6 w-6 shrink-0 text-amber-700" aria-hidden="true" />
        <span class="min-w-0 flex-1">
          <span class="block text-[16px] font-semibold leading-snug text-slate-900">{{ lateDays.length === 1 ? __('You have pending work for 1 day') : __('You have pending work for {0} days', [lateDays.length]) }}</span>
          <span class="mt-0.5 block text-[14px] font-medium text-amber-800">{{ __('Tap to update') }}</span>
        </span>
        <IconNext class="h-5 w-5 shrink-0 text-amber-700" aria-hidden="true" />
      </RouterLink>

      <section>
        <div class="mb-3 grid grid-cols-3 rounded-2xl bg-slate-200/70 p-1" role="tablist" :aria-label="__('Work')">
          <button
            v-for="{ key, label } in TABS"
            :id="`tab-${key}`"
            :key="key"
            type="button"
            role="tab"
            aria-controls="work-list"
            :aria-selected="tab === key"
            class="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl text-[15px] font-semibold transition"
            :class="tab === key ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600'"
            @click="tab = key"
          >
            {{ __(label) }}
            <span v-if="left(key)" class="grid h-5 min-w-[1.25rem] place-items-center rounded-full bg-brand-600 px-1 text-[12px] tabular-nums text-white">{{ left(key) }}</span>
          </button>
        </div>
        <div id="work-list" class="space-y-3" role="tabpanel" :aria-labelledby="`tab-${tab}`">
          <TaskCard v-for="task in work[tab]" :key="task.name" :task="task" :today="work.today" :busy="busy.has(task.name)" @done="done" @none="done($event, 1)" />
          <EmptyState v-if="!work[tab].length" :icon="IconDone" :title="__(current.empty)" />
        </div>
      </section>
    </template>
  </div>
</template>
