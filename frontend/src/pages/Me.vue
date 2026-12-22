<script setup>
import { computed, ref } from 'vue'
import { Dialog } from 'frappe-ui'
import IconRight from '~icons/lucide/chevron-right'
import IconMistake from '~icons/lucide/alert-triangle'
import IconCheck from '~icons/lucide/clipboard-check'
import IconReview from '~icons/lucide/calendar-check'
import IconReport from '~icons/lucide/bar-chart-3'
import IconCarried from '~icons/lucide/history'
import IconOut from '~icons/lucide/log-out'
import { signOut } from '../push'
import AppButton from '../components/AppButton.vue'
import PhoneSetup from '../components/PhoneSetup.vue'
import { session, tidyName } from '../session'

const asking = ref(false)
const leaving = ref(false)
function leave() {
  leaving.value = true
  signOut()
}
const name = tidyName(session.boot.full_name)

// HR and managers have more screens than fit on the bottom bar
const links = computed(() => {
  const { employee, sees_all, is_manager, is_checker, counts } = session.boot
  if (!sees_all) return [{ to: '/reports', label: 'My reports', icon: IconReport }]
  return [
    { to: '/reviews', label: 'Weekly review', icon: IconReview, count: counts.to_review },
    { to: '/reports', label: 'Reports', icon: IconReport },
    is_manager && { to: '/carried', label: 'Carried forward', icon: IconCarried },
    is_checker && { to: '/check', label: 'To check', icon: IconCheck, count: counts.to_check },
    employee && { to: '/mistakes', label: 'My mistakes', icon: IconMistake },
  ].filter(Boolean)
})
</script>

<template>
  <div class="space-y-4">
    <h1 class="text-[22px] font-bold text-slate-900">{{ session.boot.sees_all ? __('More') : __('Me') }}</h1>
    <div class="card flex items-center gap-4 p-4">
      <span class="grid h-14 w-14 shrink-0 place-items-center rounded-full bg-brand-100 text-[20px] font-bold text-brand-800" aria-hidden="true">{{ name.replace(/[^\p{L}]/gu, '').charAt(0) }}</span>
      <div class="min-w-0">
        <p class="break-words text-[17px] font-semibold text-slate-900">{{ name }}</p>
        <p class="text-[14px] text-slate-600">{{ tidyName(session.boot.employee?.designation) }}</p>
      </div>
    </div>
    <nav v-if="links.length" class="card divide-y divide-slate-100 overflow-hidden" :aria-label="__('More')">
      <RouterLink v-for="link in links" :key="link.to" :to="link.to" class="flex min-h-[56px] items-center gap-3 px-4 font-medium text-slate-900 hover:bg-slate-50">
        <component :is="link.icon" class="h-5 w-5 text-brand-600" aria-hidden="true" />{{ __(link.label) }}
        <span v-if="link.count" class="ml-auto grid h-6 min-w-[1.5rem] place-items-center rounded-full bg-red-600 px-1.5 text-[12px] font-semibold text-white">{{ link.count }}</span>
        <IconRight class="h-5 w-5 text-slate-400" :class="!link.count && 'ml-auto'" aria-hidden="true" />
      </RouterLink>
    </nav>
    <PhoneSetup />
    <AppButton variant="light" class="w-full" @click="asking = true"><IconOut class="h-5 w-5" aria-hidden="true" />{{ __('Sign out') }}</AppButton>
    <Dialog v-model="asking" :options="{ size: 'sm' }">
      <template #body>
        <h2 class="px-5 pt-5 text-[18px] font-bold text-slate-900">{{ __('Sign out?') }}</h2>
        <div class="grid grid-cols-2 gap-3 p-5">
          <AppButton variant="light" @click="asking = false">{{ __('Stay') }}</AppButton>
          <AppButton variant="danger" :loading="leaving" @click="leave">{{ __('Sign out') }}</AppButton>
        </div>
      </template>
    </Dialog>
  </div>
</template>
