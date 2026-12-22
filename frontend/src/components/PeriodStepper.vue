<script setup>
import IconLeft from '~icons/lucide/chevron-left'
import IconRight from '~icons/lucide/chevron-right'

defineProps({ label: { type: String, required: true }, next: { type: String, default: null } })
defineEmits(['earlier', 'later'])
</script>

<template>
  <div class="flex items-center justify-between">
    <button type="button" class="grid h-11 w-11 place-items-center rounded-full text-slate-700 hover:bg-slate-200/60" :aria-label="__('Earlier')" @click="$emit('earlier')"><IconLeft class="h-6 w-6" aria-hidden="true" /></button>
    <p class="text-[16px] font-semibold text-slate-900" aria-live="polite">{{ label }}</p>
    <button type="button" class="grid h-11 w-11 place-items-center rounded-full text-slate-700 hover:bg-slate-200/60 disabled:opacity-30" :aria-label="__('Later')" :disabled="!next" @click="$emit('later')"><IconRight class="h-6 w-6" aria-hidden="true" /></button>
  </div>
</template>
