<script setup>
import IconMic from '~icons/lucide/mic'
import { shortDate } from '../dates'
import { tidyName } from '../session'

defineProps({ worklist: { type: Object, required: true } })
</script>

<template>
  <RouterLink :to="`/worklists/${encodeURIComponent(worklist.name)}`" class="card block p-4 transition hover:border-brand-500">
    <span class="block break-words text-[16px] font-semibold leading-snug text-slate-900">{{ worklist.title }}</span>
    <span class="mt-0.5 block text-[14px] text-slate-600">{{ tidyName(worklist.employee_name) }}<template v-if="worklist.checker_name"> · {{ __('Checker: {0}', [tidyName(worklist.checker_name)]) }}</template></span>
    <span v-if="worklist.date_later" class="block text-[14px] text-slate-600">{{ worklist.planned.length ? __('Planned: {0}', [worklist.planned.map(shortDate).join(', ')]) : __('Date not decided') }}</span>
    <span v-else-if="worklist.dates_of_month || worklist.frequency === 'Monthly'" class="block text-[14px] text-slate-600">{{ __('Date {0} of every month', [(worklist.dates_of_month || String(worklist.day_of_month)).split(',').join(', ')]) }}</span>
    <span v-if="worklist.frequency === 'One Time'" class="block text-[14px] text-slate-600">{{ __('One time, {0}', [shortDate(worklist.one_time_date)]) }}</span>
    <span v-if="worklist.is_active && !worklist.voice_note" class="mt-2 inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-2.5 py-1 text-[13px] font-semibold text-amber-800"><IconMic class="h-4 w-4" aria-hidden="true" />{{ __('Add voice note') }}</span>
    <span v-if="!worklist.is_active" class="mt-1 block break-words text-[14px] text-slate-600">{{ __('Stopped: {0}', [worklist.stop_reason || '']) }}</span>
  </RouterLink>
</template>
