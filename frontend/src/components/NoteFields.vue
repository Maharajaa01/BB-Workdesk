<script setup>
import { useId } from 'vue'
import VoiceRecorder from './VoiceRecorder.vue'

// a typed note, a voice note, or both
defineProps({ label: { type: String, required: true } })
const text = defineModel('text', { type: String, default: '' })
const voice = defineModel('voice', { type: String, default: '' })
defineEmits(['busy'])
const id = useId()
</script>

<template>
  <div class="space-y-3">
    <div>
      <label :for="id" class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ label }}</label>
      <textarea :id="id" v-model="text" rows="3" class="field h-auto min-h-[88px] py-3" />
    </div>
    <VoiceRecorder v-model="voice" @busy="$emit('busy', $event)" />
  </div>
</template>
