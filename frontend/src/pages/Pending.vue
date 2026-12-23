<script setup>
import IconDone from '~icons/lucide/party-popper'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import TaskCard from '../components/TaskCard.vue'
import { useMyWork } from '../composables/useMyWork'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { session } from '../session'

// the employee's own unfinished work from earlier days, one day at a time
const { work, error, load, busy, lateDays, done } = useMyWork()
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__('Pending days')" :sub="__('Tap Done for work you finished, or No work if there was none.')" back="/" />
    <PageState :error="error" :ready="!!work || !session.boot.employee" @retry="load">
      <EmptyState v-if="!lateDays.length" :icon="IconDone" :title="__('All days are up to date')" />
      <section v-for="{ day, tasks } in lateDays" :key="day" class="mb-6" :aria-labelledby="`day-${day}`">
        <h2 :id="`day-${day}`" class="mb-2.5 flex items-baseline justify-between gap-3 text-[16px] font-semibold text-slate-900">
          {{ shortDate(day) }}
          <span class="text-[14px] font-medium text-amber-800">{{ __('{0} pending', [tasks.length]) }}</span>
        </h2>
        <div class="space-y-3">
          <TaskCard v-for="task in tasks" :key="task.name" class="border-amber-200" :task="task" :today="work.today" :busy="busy.has(task.name)" @done="done" @none="done($event, 1)" />
        </div>
      </section>
    </PageState>
  </div>
</template>
