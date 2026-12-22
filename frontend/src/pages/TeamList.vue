<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import IconDone from '~icons/lucide/check-circle'
import { get } from '../api'
import EmptyState from '../components/EmptyState.vue'
import MistakeCard from '../components/MistakeCard.vue'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import StaffTasks from '../components/StaffTasks.vue'
import { useLoader } from '../composables/useLoader'

const TITLES = { done: 'Done today', pending: 'Pending work', awaiting: 'Waiting for reply', escalated: 'Manager to decide' }
const { kind } = useRoute().params
const { data, error, load } = useLoader(() => get('team.overview_list', { kind }))
const rows = computed(() => data.value.tasks || data.value.mistakes)
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="__(TITLES[kind])" back="/team" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <EmptyState v-if="!rows.length" :icon="IconDone" :title="__('Nothing here now')" />
      <StaffTasks v-else-if="data.tasks" :tasks="rows" named @changed="load" />
      <div v-else class="space-y-3"><MistakeCard v-for="mistake in rows" :key="mistake.name" :mistake="mistake" /></div>
    </PageState>
  </div>
</template>
