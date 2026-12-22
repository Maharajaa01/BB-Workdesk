<script setup>
import VoicePlayer from './VoicePlayer.vue'

// one step of the story: who, when, and what they wrote or recorded
defineProps({ who: String, when: String, text: String, voice: String })
</script>

<template>
  <div>
    <p class="text-[13px] text-slate-600"><b class="font-semibold text-slate-800">{{ who }}</b><template v-if="when"> · {{ when }}</template></p>
    <p v-if="text" class="mt-0.5 whitespace-pre-line break-words text-[15px] text-slate-900">{{ text }}</p>
    <VoicePlayer v-if="voice" :src="voice" class="mt-1.5" />
  </div>
</template>
