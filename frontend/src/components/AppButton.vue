<script setup>
import IconLoader from '~icons/lucide/loader-2'

defineProps({ variant: { type: String, default: 'primary' }, loading: Boolean, disabled: Boolean, type: { type: String, default: 'button' } })
const LOOKS = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700',
  done: 'bg-emerald-600 text-white hover:bg-emerald-700',
  danger: 'bg-red-600 text-white hover:bg-red-700',
  light: 'border border-slate-200 bg-white text-slate-800 hover:bg-slate-50',
}
</script>

<template>
  <button
    :type="type"
    class="inline-flex min-h-[48px] items-center justify-center gap-2 rounded-xl px-5 text-[15px] font-semibold transition active:scale-[.97] disabled:opacity-60"
    :class="LOOKS[variant]"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
  >
    <IconLoader v-if="loading" class="h-5 w-5 animate-spin" aria-hidden="true" />
    <slot />
  </button>
</template>
