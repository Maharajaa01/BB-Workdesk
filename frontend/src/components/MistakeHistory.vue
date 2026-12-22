<script setup>
import { computed } from 'vue'
import { dateTime } from '../dates'
import { __ } from '../i18n'
import { tidyName } from '../session'
import SaidBlock from './SaidBlock.vue'

const props = defineProps({ mistake: { type: Object, required: true } })
const steps = computed(() => {
  const m = props.mistake
  const person = tidyName(m.employee_name)
  const denied = m.escalation_reason === 'Denied'
  return [
    { who: __('Recorded by {0}', [tidyName(m.finder_name)]), when: dateTime(m.creation), text: m.description, voice: m.voice_note },
    m.status === 'Accepted' && { who: __('{0} accepted', [person]), when: dateTime(m.responded_on) },
    denied && { who: __('{0} denied', [person]), when: dateTime(m.responded_on), text: m.denial_reason, voice: m.denial_voice_note },
    m.escalation_reason && !denied && { who: __('{0} did not reply in time', [person]), when: dateTime(m.respond_by) },
    m.decided_on && {
      who: m.status === 'Upheld' ? __('{0} upheld it', [tidyName(m.decider_name)]) : __('{0} dismissed it', [tidyName(m.decider_name)]),
      when: dateTime(m.decided_on),
      text: m.decision_note,
      voice: m.decision_voice_note,
    },
  ].filter(Boolean)
})
</script>

<template>
  <ol class="space-y-4 border-l-2 border-slate-200 pl-4">
    <li v-for="step in steps" :key="step.who"><SaidBlock v-bind="step" /></li>
  </ol>
</template>
