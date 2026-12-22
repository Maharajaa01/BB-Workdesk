<script setup>
import { onBeforeUnmount, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import IconOff from '~icons/lucide/wifi-off'
import IconLock from '~icons/lucide/lock'
import { signOut, startPush } from './push'
import { loadSession, refreshToAnswer, session } from './session'
import AnswerGate from './components/AnswerGate.vue'
import AppButton from './components/AppButton.vue'
import AppShell from './components/AppShell.vue'
import EmptyState from './components/EmptyState.vue'
import NoticeBar from './components/NoticeBar.vue'
import SkeletonCards from './components/SkeletonCards.vue'

const route = useRoute()

// Coming back after a while counts as opening the app again. A short switch to another app does
// not, so nobody loses a form they are filling in.
const AWAY = 5 * 60 * 1000
let leftAt = 0
function onVisibility() {
  if (document.visibilityState === 'hidden') leftAt = Date.now()
  else if (leftAt && Date.now() - leftAt > AWAY && session.boot) refreshToAnswer()
}

watch(
  () => session.boot,
  (boot) => boot?.has_access && startPush(boot.push?.app_id, boot.user),
)

onMounted(() => {
  if (!route.meta.public) loadSession()
  document.addEventListener('visibilitychange', onVisibility)
})
onBeforeUnmount(() => document.removeEventListener('visibilitychange', onVisibility))
</script>

<template>
  <RouterView v-if="route.meta.public" />
  <div v-else-if="session.error" class="mx-auto max-w-md p-4 pt-20">
    <EmptyState :icon="IconOff" :title="__('Could not open Work Desk')" :body="session.error">
      <AppButton @click="loadSession">{{ __('Try again') }}</AppButton>
    </EmptyState>
  </div>
  <div v-else-if="!session.boot" class="mx-auto max-w-2xl p-4"><SkeletonCards hero /></div>
  <div v-else-if="!session.boot.has_access" class="mx-auto max-w-md p-4 pt-20">
    <EmptyState
      :icon="IconLock"
      :title="__('Your login is not ready yet')"
      :body="__('It is not linked to a staff record. Please ask HR to set it up.')"
    >
      <AppButton variant="light" @click="signOut">{{ __('Use another account') }}</AppButton>
    </EmptyState>
  </div>
  <AnswerGate v-else-if="session.boot.to_answer.length" />
  <AppShell v-else><RouterView /></AppShell>
  <NoticeBar />
</template>
