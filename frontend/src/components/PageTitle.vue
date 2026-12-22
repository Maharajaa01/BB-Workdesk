<script setup>
import { useRouter } from 'vue-router'
import IconBack from '~icons/lucide/arrow-left'

const props = defineProps({ title: { type: String, required: true }, sub: { type: String, default: '' }, back: { type: String, default: '' } })
const router = useRouter()
// back to where the person came from; `back` is for when this page was opened directly
const goBack = () => (window.history.state?.back ? router.back() : router.replace(props.back))
</script>

<template>
  <div class="flex items-center gap-2">
    <button v-if="back" type="button" class="-ml-2 grid h-11 w-11 shrink-0 place-items-center rounded-full text-slate-700 hover:bg-slate-200/60" :aria-label="__('Back')" @click="goBack"><IconBack class="h-6 w-6" aria-hidden="true" /></button>
    <div class="min-w-0 flex-1">
      <h1 class="break-words text-[22px] font-bold leading-tight text-slate-900">{{ title }}</h1>
      <p v-if="sub" class="text-[14px] text-slate-600">{{ sub }}</p>
    </div>
    <slot />
  </div>
</template>
