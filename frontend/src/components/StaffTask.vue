<script setup>
// A task as HR and managers see it.
import { computed } from 'vue'
import { dateTime, shortDate } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'

const props = defineProps({ task: { type: Object, required: true }, named: Boolean })
const CHECKS = { Correct: 'Checked: correct', 'Mistake Found': 'Checked: mistake found' }
const state = computed(() => {
  const { status, pending_label, completed_on, no_work } = props.task
  if (no_work) return { text: __('No work, marked {0}', [dateTime(completed_on)]), look: 'text-slate-800' }
  if (status === 'Completed') return { text: __('Done {0}', [dateTime(completed_on)]), look: 'text-emerald-700' }
  if (status === 'Pending') return { text: pending_label || __('Pending'), look: 'font-medium text-amber-800' }
  return { text: status === 'Cancelled' ? __('Cancelled') : __('Deleted'), look: 'text-slate-600' }
})
</script>

<template>
  <article class="card p-4" :aria-label="task.title">
    <p v-if="named" class="text-[14px] font-semibold text-brand-700">{{ tidyName(task.employee_name) }}</p>
    <h3 class="break-words text-[16px] font-semibold leading-snug text-slate-900">{{ task.title }}</h3>
    <p class="mt-0.5 text-[14px] text-slate-600">{{ __('Due {0}', [shortDate(task.due_date)]) }} · <span :class="state.look">{{ state.text }}</span></p>
    <p v-if="task.close_reason" class="mt-0.5 break-words text-[14px] text-slate-600">{{ __('Reason: {0}', [task.close_reason]) }}</p>
    <p v-if="task.status === 'Completed' && (CHECKS[task.check_status] || task.checker_name)" class="mt-0.5 text-[14px] text-slate-600">
      {{ CHECKS[task.check_status] ? __(CHECKS[task.check_status]) : __('Not checked yet') }}<template v-if="task.checker_name"> · {{ tidyName(task.checker_name) }}</template>
    </p>
    <slot />
  </article>
</template>
