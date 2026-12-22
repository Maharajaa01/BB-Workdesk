<script setup>
defineProps({ icon: { type: [Object, Function], default: null }, title: String, body: String })
</script>

<template>
  <div class="card flex flex-col items-center px-6 py-10 text-center">
    <span v-if="icon" class="mb-4 grid h-14 w-14 place-items-center rounded-2xl bg-brand-50 text-brand-600">
      <component :is="icon" class="h-7 w-7" aria-hidden="true" />
    </span>
    <p class="text-[16px] font-semibold text-slate-900">{{ title }}</p>
    <p v-if="body" class="mt-1 max-w-xs text-[14px] text-slate-600">{{ body }}</p>
    <div v-if="$slots.default" class="mt-5"><slot /></div>
  </div>
</template>
