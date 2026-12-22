<script setup>
// A list of tasks where pending ones can be cancelled.
import { reactive } from 'vue'
import { post } from '../api'
import { shortDate } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'
import { showNotice } from '../undo'
import AppButton from './AppButton.vue'
import ReasonPopUp from './ReasonPopUp.vue'
import StaffTask from './StaffTask.vue'

defineProps({ tasks: { type: Array, required: true }, named: Boolean })
const emit = defineEmits(['changed'])
const asking = reactive({ open: false, task: null })

async function cancel(reason) {
  await post('tasks.cancel_task', { name: asking.task.name, reason })
  showNotice(__('{0}: cancelled', [asking.task.title]))
  emit('changed')
}
</script>

<template>
  <div class="space-y-3">
    <StaffTask v-for="task in tasks" :key="task.name" :task="task" :named="named">
      <AppButton v-if="task.status === 'Pending'" variant="light" class="mt-3 !min-h-[44px] !text-red-700" @click="Object.assign(asking, { open: true, task })">{{ __('Cancel work') }}</AppButton>
    </StaffTask>
    <ReasonPopUp
      v-model="asking.open"
      :title="__('Cancel this work?')"
      :hint="asking.task ? `${tidyName(asking.task.employee_name)} · ${asking.task.title} · ${shortDate(asking.task.due_date)}` : ''"
      :button="__('Cancel work')"
      :action="cancel"
    />
  </div>
</template>
