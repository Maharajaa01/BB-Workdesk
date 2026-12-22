<script setup>
import { computed, ref } from 'vue'
import IconDown from '~icons/lucide/chevron-down'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { statusLabel } from '../mistakes'
import { tidyName } from '../session'
import MistakeHistory from './MistakeHistory.vue'

const props = defineProps({ mistake: { type: Object, required: true }, mine: Boolean })
const open = ref(false)
const status = computed(() => statusLabel(props.mistake.status, props.mine))
</script>

<template>
  <article class="card p-4">
    <span class="inline-block rounded-full px-2.5 py-1 text-[13px] font-semibold" :class="status.look">{{ status.text }}</span>
    <h3 class="mt-2 break-words text-[16px] font-semibold leading-snug text-slate-900">{{ mistake.description || mistake.task_title || __('Voice note') }}</h3>
    <p class="mt-0.5 text-[14px] text-slate-600">
      <template v-if="!mine">{{ tidyName(mistake.employee_name) }} · </template>{{ shortDate(mistake.mistake_date) }}
      <template v-if="mistake.task_title && mistake.description"> · {{ mistake.task_title }}</template>
    </p>
    <button type="button" class="mt-1 inline-flex min-h-[44px] items-center gap-1 text-[14px] font-semibold text-brand-700" :aria-expanded="open" @click="open = !open">
      {{ open ? __('Hide history') : __('Show history') }}<IconDown class="h-5 w-5 transition" :class="open && 'rotate-180'" aria-hidden="true" />
    </button>
    <MistakeHistory v-if="open" :mistake="mistake" class="mt-2" />
  </article>
</template>
