<script setup>
import { computed, reactive, ref } from 'vue'
import IconDone from '~icons/lucide/check-circle'
import { get, post } from '../api'
import AppButton from '../components/AppButton.vue'
import EmptyState from '../components/EmptyState.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import ReasonPopUp from '../components/ReasonPopUp.vue'
import { useLoader } from '../composables/useLoader'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'
import { showNotice } from '../undo'

const { data, error, load } = useLoader(() => get('tasks.carried_forward'))
const groups = computed(() => data.value || []) // empty while loading
const person = ref('')
const chosen = reactive(new Set())
const asking = ref(false)
const people = computed(() => [...new Map(groups.value.map((group) => [group.employee, tidyName(group.tasks[0].employee_name)]))].sort((a, b) => a[1].localeCompare(b[1])))
const tasks = computed(() => groups.value.filter((group) => !person.value || group.employee === person.value).flatMap((group) => group.tasks))
// only what is on screen can be deleted
const selected = computed(() => tasks.value.filter((task) => chosen.has(task.name)).map((task) => task.name))
const all = computed(() => tasks.value.length > 0 && selected.value.length === tasks.value.length)

const toggle = (task) => (chosen.has(task.name) ? chosen.delete(task.name) : chosen.add(task.name))
function toggleAll() {
  const add = !all.value
  tasks.value.forEach((task) => (add ? chosen.add(task.name) : chosen.delete(task.name)))
}

async function remove(reason) {
  const { removed } = await post('tasks.remove_tasks', { names: selected.value, reason })
  chosen.clear()
  showNotice(__('{0} deleted', [removed]))
  await load()
}
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__('Carried forward')" :sub="__('Still pending from before this month')" back="/me" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!data.length" :icon="IconDone" :title="__('Nothing carried forward')" />
      <template v-else>
        <label class="block"><span class="label">{{ __('Employee') }}</span>
          <select v-model="person" class="field"><option value="">{{ __('Everyone') }}</option><option v-for="[id, label] in people" :key="id" :value="id">{{ label }}</option></select>
        </label>
        <label class="mt-3 flex min-h-[48px] items-center gap-3 px-4 font-semibold text-slate-900"><input type="checkbox" class="tick" :checked="all" @change="toggleAll" />{{ __('Choose all ({0})', [tasks.length]) }}</label>
        <div class="card divide-y divide-slate-100 overflow-hidden">
          <label v-for="task in tasks" :key="task.name" class="flex min-h-[64px] cursor-pointer items-center gap-3 px-4 py-2.5">
            <input type="checkbox" class="tick" :checked="chosen.has(task.name)" @change="toggle(task)" />
            <span class="min-w-0">
              <span class="block break-words font-semibold text-slate-900">{{ task.title }}</span>
              <span class="block text-[14px] text-slate-600">{{ tidyName(task.employee_name) }} · {{ __('Due {0}', [shortDate(task.due_date)]) }}</span>
              <span class="block text-[14px] font-medium text-amber-800">{{ task.pending_label }}</span>
            </span>
          </label>
        </div>
        <div v-if="selected.length" class="sticky bottom-[calc(env(safe-area-inset-bottom)+5rem)] mt-4 lg:bottom-6"><AppButton variant="danger" class="w-full shadow-lg" @click="asking = true">{{ __('Delete {0} chosen', [selected.length]) }}</AppButton></div>
      </template>
    </PageState>
    <ReasonPopUp v-model="asking" :title="__('Delete {0} pending work?', [selected.length])" :hint="__('It goes off the work lists. The record is kept with your name and reason.')" :button="__('Delete')" :action="remove" />
  </div>
</template>
