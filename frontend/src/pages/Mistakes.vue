<script setup>
import IconDone from '~icons/lucide/shield-check'
import { get } from '../api'
import EmptyState from '../components/EmptyState.vue'
import MistakeCard from '../components/MistakeCard.vue'
import PageState from '../components/PageState.vue'
import { useLoader } from '../composables/useLoader'

const { data, error, load } = useLoader(() => get('mistakes.my_mistakes'))
</script>

<template>
  <div class="space-y-4">
    <h1 class="text-[22px] font-bold text-slate-900">{{ __('My mistakes') }}</h1>
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!data.length" :icon="IconDone" :title="__('No mistakes')" :body="__('Nothing has been recorded against you.')" />
      <div v-else class="space-y-3"><MistakeCard v-for="mistake in data" :key="mistake.name" :mistake="mistake" mine /></div>
    </PageState>
  </div>
</template>
