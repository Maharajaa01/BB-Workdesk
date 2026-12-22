<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { login, safeNext } from '../api'
import AppButton from '../components/AppButton.vue'
import AppLogo from '../components/AppLogo.vue'
import { __ } from '../i18n'

const route = useRoute()
const usr = ref('')
const pwd = ref('')
const show = ref(false)
const busy = ref(false)
const error = ref('')

// a full page load, so the page gets the new session's security token
const enter = () => window.location.replace(safeNext(route.query.next))
onMounted(() => !window.is_guest && enter())

async function submit() {
  error.value = usr.value.trim() && pwd.value ? '' : __('Please enter your email and password.')
  if (error.value) return
  busy.value = true
  try {
    await login(usr.value.trim(), pwd.value)
    enter()
  } catch (reason) {
    error.value = reason.message
    pwd.value = ''
    busy.value = false
  }
}
</script>

<template>
  <main class="flex min-h-[100dvh] flex-col justify-center bg-gradient-to-b from-brand-50 via-white to-slate-50 px-6 py-10">
    <div class="mx-auto w-full max-w-sm">
      <div class="mb-8 text-center">
        <AppLogo class="mx-auto h-20 w-20" />
        <h1 class="mt-4 text-[24px] font-bold text-slate-900">{{ __('BB Work Desk') }}</h1>
        <p class="mt-1 text-slate-600">{{ __('Your daily work in one place') }}</p>
      </div>
      <form class="space-y-4" novalidate @submit.prevent="submit">
        <p v-if="error" class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[14px] text-red-700" role="alert">{{ error }}</p>
        <label class="block">
          <span class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Email or username') }}</span>
          <input v-model="usr" class="field" type="text" inputmode="email" autocomplete="username" autocapitalize="none" spellcheck="false" />
        </label>
        <div>
          <label for="pwd" class="mb-1.5 block text-[14px] font-medium text-slate-700">{{ __('Password') }}</label>
          <div class="relative">
            <input id="pwd" v-model="pwd" class="field pr-20" :type="show ? 'text' : 'password'" autocomplete="current-password" />
            <button type="button" class="absolute right-1 top-0.5 min-h-[44px] px-4 text-[14px] font-semibold text-brand-700" @click="show = !show">{{ show ? __('Hide') : __('Show') }}</button>
          </div>
        </div>
        <AppButton type="submit" class="w-full" :loading="busy">{{ __('Sign in') }}</AppButton>
      </form>
      <p class="mt-6 text-center text-[14px] text-slate-600">{{ __('Use the same login as Help Desk and HR.') }}</p>
    </div>
  </main>
</template>
