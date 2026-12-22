import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('./pages/Home.vue') },
  { path: '/mistakes', name: 'mistakes', component: () => import('./pages/Mistakes.vue') },
  { path: '/check', name: 'check', component: () => import('./pages/ToCheck.vue') },
  { path: '/decide', name: 'decide', component: () => import('./pages/Decide.vue') },
  { path: '/me', name: 'me', component: () => import('./pages/Me.vue') },
  { path: '/login', name: 'login', component: () => import('./pages/Login.vue'), meta: { public: true } },
  { path: '/:rest(.*)*', redirect: '/' },
]
if (import.meta.env.DEV || import.meta.env.VITE_DEV_PAGES) {
  routes.unshift({ path: '/dev-voice', component: () => import('./pages/DevVoice.vue') })
}

const router = createRouter({
  history: createWebHistory('/workdesk/'),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to) => {
  if (window.is_guest && !to.meta.public) {
    return { name: 'login', query: to.path === '/' ? {} : { next: to.path } }
  }
})

export default router
