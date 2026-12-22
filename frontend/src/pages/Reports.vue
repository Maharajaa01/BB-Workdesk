<script setup>
import IconRight from '~icons/lucide/chevron-right'
import IconReport from '~icons/lucide/bar-chart-3'
import { get } from '../api'
import PageState from '../components/PageState.vue'
import PageTitle from '../components/PageTitle.vue'
import { useLoader } from '../composables/useLoader'
import { session } from '../session'

const { data, error, load } = useLoader(() => get('reports.list_reports'))
</script>

<template>
  <div class="space-y-4">
    <PageTitle :title="session.boot.sees_all ? __('Reports') : __('My reports')" back="/me" />
    <PageState :error="error" :ready="!!data" @retry="load">
      <nav class="card divide-y divide-slate-100 overflow-hidden" :aria-label="__('Reports')">
        <RouterLink v-for="report in data" :key="report.key" :to="`/reports/${report.key}`" class="flex min-h-[56px] items-center gap-3 px-4 py-2 font-medium text-slate-900 hover:bg-slate-50">
          <IconReport class="h-5 w-5 shrink-0 text-brand-600" aria-hidden="true" /><span class="min-w-0 flex-1">{{ report.title }}</span><IconRight class="h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
        </RouterLink>
      </nav>
    </PageState>
  </div>
</template>
