<script setup>
// Development only: this page is left out of the real build.
import { ref } from 'vue'
import VoiceRecorder from '../components/VoiceRecorder.vue'
const saved = ref('')
</script>

<template>
  <VoiceRecorder v-model="saved" />
  <output id="saved">{{ saved }}</output>
</template>
