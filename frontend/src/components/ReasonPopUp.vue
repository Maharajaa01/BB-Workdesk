<script setup>
// Asks for a reason before something is cancelled, stopped or deleted.
import { ref, useId, watch } from 'vue'
import { __ } from '../i18n'
import AppButton from './AppButton.vue'
import PopUp from './PopUp.vue'

const open = defineModel({ type: Boolean, default: false })
const props = defineProps({
  title: { type: String, required: true },
  hint: { type: String, default: '' },
  button: { type: String, required: true },
  action: { type: Function, required: true }, // async (reason); the pop-up closes when it succeeds
})
const reason = ref('')
const error = ref('')
const busy = ref(false)
const id = useId()
watch(open, (value) => value && ((reason.value = ''), (error.value = '')))

async function submit() {
  if (!reason.value.trim()) return (error.value = __('Please give a reason.'))
  busy.value = true
  error.value = ''
  try {
    await props.action(reason.value)
    open.value = false
  } catch (problem) {
    error.value = problem.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PopUp v-model="open" :title="title" :hint="hint">
    <form class="space-y-4" @submit.prevent="submit">
      <div>
        <label :for="id" class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Reason') }}</label>
        <textarea :id="id" v-model="reason" rows="2" class="field h-auto min-h-[64px] py-3" />
      </div>
      <slot />
      <p v-if="error" class="rounded-xl bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ error }}</p>
      <div class="grid grid-cols-2 gap-3">
        <AppButton variant="light" :disabled="busy" @click="open = false">{{ __('Back') }}</AppButton>
        <AppButton type="submit" variant="danger" :loading="busy">{{ button }}</AppButton>
      </div>
    </form>
  </PopUp>
</template>
