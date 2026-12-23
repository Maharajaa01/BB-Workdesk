<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import IconHome from '~icons/lucide/home'
import IconMistake from '~icons/lucide/alert-triangle'
import IconCheck from '~icons/lucide/clipboard-check'
import IconDecide from '~icons/lucide/scale'
import IconTeam from '~icons/lucide/users'
import IconWork from '~icons/lucide/list-todo'
import IconMore from '~icons/lucide/menu'
import IconMe from '~icons/lucide/user-circle'
import { session, tidyName } from '../session'
import AppLogo from './AppLogo.vue'

// at most five, whatever the role
const tabs = computed(() => {
  const { employee, sees_all, is_checker, is_manager, counts } = session.boot
  if (sees_all) {
    return [
      { to: '/', label: 'Home', icon: IconHome, also: ['/pending'] },
      { to: '/team', label: 'Team', icon: IconTeam },
      { to: '/worklists', label: 'Worklists', icon: IconWork },
      is_manager && { to: '/decide', label: 'Decide', icon: IconDecide, count: counts.to_decide },
      { to: '/me', label: 'More', icon: IconMore, count: counts.to_check + counts.to_review, also: ['/mistakes', '/check', '/reviews', '/carried', '/reports'] },
    ].filter(Boolean)
  }
  return [
    { to: '/', label: 'Home', icon: IconHome, also: ['/pending'] },
    employee && { to: '/mistakes', label: 'Mistakes', icon: IconMistake },
    is_checker && { to: '/check', label: 'To Check', icon: IconCheck, count: counts.to_check },
    { to: '/me', label: 'Me', icon: IconMe, also: ['/reports'] },
  ].filter(Boolean)
})

const route = useRoute()
const isOn = (tab) => [tab.to, ...(tab.also || [])].some((path) => route.path === path || (path !== '/' && route.path.startsWith(`${path}/`)))
</script>

<template>
  <div class="min-h-[100dvh]">
    <aside class="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-slate-200 bg-white lg:flex">
      <div class="flex h-16 items-center gap-3 px-5">
        <AppLogo class="h-9 w-9" />
        <span class="text-[16px] font-semibold text-slate-900">{{ __('Work Desk') }}</span>
      </div>
      <nav class="flex-1 space-y-1 px-3 py-2" :aria-label="__('Main')">
        <RouterLink v-for="tab in tabs" :key="tab.to" v-slot="{ href, navigate }" :to="tab.to" custom>
          <a :href="href" class="flex h-11 items-center gap-3 rounded-xl px-3 font-medium" :class="isOn(tab) ? 'bg-brand-50 text-brand-700' : 'text-slate-600 hover:bg-slate-50'" :aria-current="isOn(tab) ? 'page' : undefined" @click="navigate">
            <component :is="tab.icon" class="h-5 w-5" aria-hidden="true" />{{ __(tab.label) }}
            <span v-if="tab.count" class="ml-auto grid h-6 min-w-[1.5rem] place-items-center rounded-full bg-red-600 px-1.5 text-[12px] font-semibold text-white">{{ tab.count }}</span>
          </a>
        </RouterLink>
      </nav>
      <p class="truncate border-t border-slate-100 p-5 text-[14px] text-slate-600">{{ tidyName(session.boot.full_name) }}</p>
    </aside>

    <main class="px-4 pb-[calc(env(safe-area-inset-bottom)+9.5rem)] pt-[max(1rem,env(safe-area-inset-top))] lg:pb-24 lg:pl-64 lg:pr-8 lg:pt-8">
      <div class="mx-auto max-w-2xl"><slot /></div>
    </main>

    <nav class="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] lg:hidden" :aria-label="__('Main')">
      <div class="mx-auto flex h-[4.25rem] max-w-lg">
        <RouterLink v-for="tab in tabs" :key="tab.to" v-slot="{ href, navigate }" :to="tab.to" custom>
          <a :href="href" class="flex flex-1 flex-col items-center justify-center gap-0.5 text-[12px] font-medium" :class="isOn(tab) ? 'text-brand-600' : 'text-slate-600'" :aria-current="isOn(tab) ? 'page' : undefined" @click="navigate">
            <span class="relative grid h-8 w-14 place-items-center rounded-full" :class="isOn(tab) && 'bg-brand-50'">
              <component :is="tab.icon" class="h-[22px] w-[22px]" aria-hidden="true" />
              <span v-if="tab.count" class="absolute -top-0.5 right-1 grid h-5 min-w-[1.25rem] place-items-center rounded-full bg-red-600 px-1 text-[11px] font-semibold text-white">{{ tab.count }}</span>
            </span>
            {{ __(tab.label) }}
          </a>
        </RouterLink>
      </div>
    </nav>
  </div>
</template>
