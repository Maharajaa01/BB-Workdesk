<script setup>
import { ref } from 'vue'
import IconDown from '~icons/lucide/chevron-down'
import TaskCard from './TaskCard.vue'
import VoicePlayer from './VoicePlayer.vue'

// the same work missed on several days
defineProps({ group: { type: Object, required: true }, today: String, busy: { type: Object, required: true } })
defineEmits(['done'])
const open = ref(false)
</script>

<template>
  <article class="card border-amber-200 p-4" :aria-label="group.title">
    <button type="button" class="flex min-h-[48px] w-full items-center gap-3 text-left" :aria-expanded="open" @click="open = !open">
      <span class="min-w-0 flex-1">
        <span class="block break-words text-[16px] font-semibold leading-snug text-slate-900">{{ group.title }}</span>
        <span class="mt-0.5 block text-[14px] font-medium text-amber-800">{{ __('{0} days pending', [group.count]) }}</span>
      </span>
      <span class="inline-flex shrink-0 items-center gap-1 text-[14px] font-semibold text-brand-700">
        {{ open ? __('Hide') : __('Show days') }}<IconDown class="h-5 w-5 transition" :class="open && 'rotate-180'" aria-hidden="true" />
      </span>
    </button>
    <VoicePlayer v-if="group.tasks[0].voice_note" :src="group.tasks[0].voice_note" class="mt-2" />
    <div v-if="open" class="mt-3">
      <p v-if="group.tasks[0].instructions" class="mb-3 whitespace-pre-line break-words text-[14px] text-slate-600">{{ group.tasks[0].instructions }}</p>
      <TaskCard v-for="task in group.tasks" :key="task.name" plain :task="task" :today="today" :busy="busy.has(task.name)" @done="$emit('done', $event)" />
    </div>
  </article>
</template>
