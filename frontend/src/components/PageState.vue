<script setup>
import IconOff from '~icons/lucide/wifi-off'
import AppButton from './AppButton.vue'
import EmptyState from './EmptyState.vue'
import SkeletonCards from './SkeletonCards.vue'

// loading and error, the same on every screen
defineProps({ error: String, ready: Boolean })
defineEmits(['retry'])
</script>

<template>
  <EmptyState v-if="error" :icon="IconOff" :title="__('Could not load this page')" :body="error">
    <AppButton @click="$emit('retry')">{{ __('Try again') }}</AppButton>
  </EmptyState>
  <SkeletonCards v-else-if="!ready" />
  <slot v-else />
</template>
