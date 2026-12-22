<script setup>
// Install the app and turn on phone alerts.
import { computed, ref } from 'vue'
import IconBell from '~icons/lucide/bell'
import IconPhone from '~icons/lucide/smartphone'
import { __ } from '../i18n'
import { canInstall, install, isApple, isInstalled } from '../pwa'
import { alerts, turnAlerts } from '../push'
import { showNotice } from '../undo'
import AppButton from './AppButton.vue'

const busy = ref(false)
const showInstall = computed(() => !isInstalled() && (canInstall.value || isApple()))
const ALERTS = {
  'install-first': 'First add Work Desk to your Home Screen, then open it from there to turn on alerts.',
  blocked: 'Alerts are blocked on this phone. Allow notifications for this site in the phone settings.',
  off: 'Get an alert when a mistake is recorded or decided.',
  on: 'Alerts are on for this phone.',
}

async function change(on) {
  busy.value = true
  try {
    await turnAlerts(on)
    if (alerts.value === (on ? 'on' : 'off')) showNotice(on ? __('Alerts are on') : __('Alerts are off'))
  } catch {
    showNotice(__('Could not change the alerts. Please try again.'), { tone: 'error' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section v-if="showInstall || ALERTS[alerts]" class="card divide-y divide-slate-100" :aria-label="__('This phone')">
    <div v-if="showInstall" class="p-4">
      <h2 class="flex items-center gap-3 font-semibold text-slate-900"><IconPhone class="h-5 w-5 text-brand-600" aria-hidden="true" />{{ __('Install Work Desk') }}</h2>
      <p class="mt-1 text-[14px] text-slate-600">{{ canInstall ? __('Open it from your Home Screen like any other app.') : __('In Safari, tap the Share button, then “Add to Home Screen”.') }}</p>
      <AppButton v-if="canInstall" class="mt-3 w-full" @click="install">{{ __('Install') }}</AppButton>
    </div>
    <div v-if="ALERTS[alerts]" class="p-4">
      <h2 class="flex items-center gap-3 font-semibold text-slate-900"><IconBell class="h-5 w-5 text-brand-600" aria-hidden="true" />{{ __('Phone alerts') }}</h2>
      <p class="mt-1 text-[14px] text-slate-600">{{ __(ALERTS[alerts]) }}</p>
      <AppButton v-if="alerts === 'off'" class="mt-3 w-full" :loading="busy" @click="change(true)">{{ __('Turn on alerts') }}</AppButton>
      <AppButton v-if="alerts === 'on'" variant="light" class="mt-3 w-full" :loading="busy" @click="change(false)">{{ __('Turn off alerts') }}</AppButton>
    </div>
  </section>
</template>
