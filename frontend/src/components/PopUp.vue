<script setup>
import { watch } from 'vue'
import { Dialog } from 'frappe-ui'
import { hideNotice } from '../undo'

// A tap outside does not close it, so a half-written note or recording is never lost.
const open = defineModel({ type: Boolean, default: false })
watch(open, (value) => value && hideNotice()) // it would cover the buttons
defineProps({ title: { type: String, required: true }, hint: { type: String, default: '' } })
</script>

<template>
  <Dialog v-model="open" :options="{ size: 'md' }" :disable-outside-click-to-close="true">
    <template #body>
      <div class="space-y-4 p-5">
        <div>
          <h2 class="break-words text-[18px] font-bold text-slate-900">{{ title }}</h2>
          <p v-if="hint" class="mt-0.5 text-[14px] text-slate-600">{{ hint }}</p>
        </div>
        <slot />
      </div>
    </template>
  </Dialog>
</template>
