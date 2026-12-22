<script setup>
defineProps({ hero: Boolean })
</script>

<template>
  <div class="space-y-3" role="status" :aria-label="__('Loading')">
    <div v-if="hero" class="h-44 animate-pulse rounded-3xl bg-brand-100" />
    <div v-for="i in 3" :key="i" class="h-28 animate-pulse rounded-2xl bg-slate-200/70" />
  </div>
</template>
