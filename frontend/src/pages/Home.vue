<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import IconClock from '~icons/lucide/clock'
import IconDone from '~icons/lucide/party-popper'
import IconOff from '~icons/lucide/wifi-off'
import IconPending from '~icons/lucide/clipboard-list'
import IconMistake from '~icons/lucide/alert-triangle'
import IconUser from '~icons/lucide/user-x'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import CarriedGroup from '../components/CarriedGroup.vue'
import EmptyState from '../components/EmptyState.vue'
import SkeletonCards from '../components/SkeletonCards.vue'
import TaskCard from '../components/TaskCard.vue'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { session, tidyName } from '../session'
import { showNotice } from '../undo'

const TABS = [
  { key: 'daily', label: 'Daily', empty: 'No daily work today' },
  { key: 'weekly', label: 'Weekly', empty: 'No weekly work this week' },
  { key: 'monthly', label: 'Monthly', empty: 'No monthly work yet this month' },
]
const work = ref(null)
const error = ref('')
const tab = ref('daily')
const busy = reactive(new Set())
const current = computed(() => TABS.find(({ key }) => key === tab.value))
const left = (key) => work.value[key].filter((task) => task.status === 'Pending').length
const hello = computed(() => {
  const hour = new Date().getHours()
  return hour < 12 ? __('Good morning') : hour < 17 ? __('Good afternoon') : __('Good evening')
})

let latest = 0
async function load() {
  if (!session.boot.employee) return
  const mine = ++latest
  try {
    const result = await get('tasks.my_work')
    if (mine !== latest) return
    work.value = result
    error.value = ''
  } catch (reason) {
    if (mine !== latest) return
    // keep showing the list when only a refresh failed
    if (work.value) showNotice(reason.message, { tone: 'error' })
    else error.value = reason.message
  }
}

async function change(method, task) {
  busy.add(task.name)
  try {
    await post(method, { name: task.name })
    await load()
    return true
  } catch (reason) {
    showNotice(reason.message, { tone: 'error' })
    load()
    return false
  } finally {
    busy.delete(task.name)
  }
}

async function done(task) {
  if (await change('tasks.mark_done', task)) {
    showNotice(__('{0}: done', [task.title]), { undo: () => change('tasks.undo_done', task) })
  }
}

// phones keep the app open for days: refresh when it is opened again
const onShow = () => document.visibilityState === 'visible' && load()
onMounted(() => {
  load()
  document.addEventListener('visibilitychange', onShow)
})
onBeforeUnmount(() => document.removeEventListener('visibilitychange', onShow))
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
        <div class="rounded-2xl bg-white/15 p-3">
          <dt class="flex items-center gap-1.5 text-[13px] text-white"><IconMistake class="h-4 w-4 shrink-0" aria-hidden="true" />{{ __('Mistakes this month') }}</dt>
          <dd class="mt-0.5 text-[26px] font-bold tabular-nums leading-tight">{{ work.mistakes_this_month }}</dd>
        </div>
      </dl>
    </header>

    <EmptyState v-if="!session.boot.employee" :icon="IconUser" :title="__('No work list for this login')" :body="__('This login is not linked to a staff record.')" />
    <EmptyState v-else-if="error" :icon="IconOff" :title="__('Could not load your work')" :body="error">
      <AppButton @click="load">{{ __('Try again') }}</AppButton>
    </EmptyState>
    <SkeletonCards v-else-if="!work" />

    <template v-else>
      <section v-if="work.carried.length" aria-labelledby="carried">
        <h2 id="carried" class="mb-2.5 flex items-center gap-2 text-[16px] font-semibold text-slate-900">
          <IconClock class="h-5 w-5 text-amber-700" aria-hidden="true" />{{ __('Carried forward') }}
        </h2>
        <div class="space-y-3">
          <template v-for="group in work.carried" :key="group.worklist || group.tasks[0].name">
            <CarriedGroup v-if="group.count > 1" :group="group" :today="work.today" :busy="busy" @done="done" />
            <TaskCard v-else class="border-amber-200" :task="group.tasks[0]" :today="work.today" :busy="busy.has(group.tasks[0].name)" @done="done" />
          </template>
        </div>
      </section>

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
          <TaskCard v-for="task in work[tab]" :key="task.name" :task="task" :today="work.today" :busy="busy.has(task.name)" @done="done" />
          <EmptyState v-if="!work[tab].length" :icon="IconDone" :title="__(current.empty)" />
        </div>
      </section>
    </template>
  </div>
</template>
