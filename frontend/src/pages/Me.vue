<script setup>
import { ref } from 'vue'
import { Dialog } from 'frappe-ui'
import IconOut from '~icons/lucide/log-out'
import { logout } from '../api'
import AppButton from '../components/AppButton.vue'
import { session, tidyName } from '../session'

const asking = ref(false)
const name = tidyName(session.boot.full_name)
</script>

<template>
  <div class="space-y-4">
    <h1 class="text-[22px] font-bold text-slate-900">{{ __('Me') }}</h1>
    <div class="card flex items-center gap-4 p-4">
      <span class="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-brand-100 text-[20px] font-bold text-brand-800" aria-hidden="true">{{ name.replace(/[^\p{L}]/gu, '').charAt(0) }}</span>
      <div class="min-w-0">
        <p class="break-words text-[17px] font-semibold text-slate-900">{{ name }}</p>
        <p class="text-[14px] text-slate-600">{{ tidyName(session.boot.employee?.designation) }}</p>
      </div>
    </div>
    <AppButton variant="light" class="w-full" @click="asking = true"><IconOut class="h-5 w-5" aria-hidden="true" />{{ __('Sign out') }}</AppButton>
    <Dialog v-model="asking" :options="{ size: 'sm' }">
      <template #body>
        <h2 class="px-5 pt-5 text-[18px] font-bold text-slate-900">{{ __('Sign out?') }}</h2>
        <div class="grid grid-cols-2 gap-3 p-5">
          <AppButton variant="light" @click="asking = false">{{ __('Stay') }}</AppButton>
          <AppButton variant="danger" @click="logout">{{ __('Sign out') }}</AppButton>
        </div>
      </template>
    </Dialog>
  </div>
</template>
