<script setup>
import { computed, ref } from 'vue'
import IconCheck from '~icons/lucide/check'
import { clockTime, dueLabel, shortDate } from '../dates'
import { __ } from '../i18n'
import AppButton from './AppButton.vue'
import VoicePlayer from './VoicePlayer.vue'

const props = defineProps({ task: { type: Object, required: true }, today: String, busy: Boolean, plain: Boolean })
defineEmits(['done', 'none'])

const open = ref(false)
const completed = computed(() => props.task.status === 'Completed')
const when = computed(() => {
  const { completed_on, pending_label, due_date } = props.task
  if (!completed.value) return pending_label || dueLabel(due_date, props.today)
  if (props.task.no_work) return __('No work, {0}', [shortDate(completed_on)])
  return completed_on.slice(0, 10) === props.today
    ? __('Done at {0}', [clockTime(completed_on)])
    : __('Done on {0}', [shortDate(completed_on)])
})
</script>

<template>
  <article :class="plain ? 'border-t border-amber-200 py-3' : 'card p-4'" :aria-label="task.title">
    <div class="flex items-center gap-3">
      <span v-if="completed" class="grid h-10 w-10 shrink-0 place-items-center rounded-full bg-emerald-100 text-emerald-700"><IconCheck class="h-5 w-5" aria-hidden="true" /></span>
      <div class="min-w-0 flex-1">
        <h3 v-if="!plain" class="break-words text-[16px] font-semibold leading-snug" :class="completed ? 'text-slate-600' : 'text-slate-900'">{{ task.title }}</h3>
        <p class="mt-0.5 flex flex-wrap gap-x-2 text-[14px]" :class="completed ? 'text-emerald-700' : task.pending_label ? 'font-medium text-amber-800' : 'text-slate-600'">
          {{ when }}
          <span v-if="task.frequency === 'One Time'" class="text-slate-600">· {{ __('One time') }}</span>
        </p>
      </div>
      <AppButton v-if="!completed" variant="done" class="shrink-0" :loading="busy" :aria-label="__('Mark {0} as done', [task.title])" @click="$emit('done', task)">
        <IconCheck v-if="!busy" class="h-5 w-5" aria-hidden="true" />{{ __('Done') }}
      </AppButton>
    </div>
    <button v-if="!completed" type="button" class="mt-1 min-h-[44px] text-[14px] font-semibold text-slate-600 hover:text-slate-900 disabled:opacity-50" :disabled="busy" :aria-label="__('{0}: there was no work', [task.title])" @click="$emit('none', task)">{{ __('No work') }}</button>
    <template v-if="!plain && !completed">
      <button v-if="task.instructions" type="button" class="mt-2 block min-h-[44px] w-full text-left text-[14px] text-slate-600" :aria-expanded="open" @click="open = !open">
        <span class="whitespace-pre-line break-words" :class="!open && 'line-clamp-2'">{{ task.instructions }}</span>
      </button>
      <VoicePlayer v-if="task.voice_note" :src="task.voice_note" class="mt-2" />
    </template>
  </article>
</template>
