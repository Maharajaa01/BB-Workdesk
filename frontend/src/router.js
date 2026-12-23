import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'home', component: () => import('./pages/Home.vue') },
  { path: '/pending', component: () => import('./pages/Pending.vue') },
  { path: '/mistakes', name: 'mistakes', component: () => import('./pages/Mistakes.vue') },
  { path: '/check', name: 'check', component: () => import('./pages/ToCheck.vue') },
  { path: '/decide', name: 'decide', component: () => import('./pages/Decide.vue') },
  { path: '/team', component: () => import('./pages/Team.vue') },
  { path: '/team/list/:kind(done|pending|awaiting|escalated)', component: () => import('./pages/TeamList.vue') },
  { path: '/team/:employee', component: () => import('./pages/Employee.vue') },
  { path: '/worklists', component: () => import('./pages/Worklists.vue') },
  { path: '/worklists/new', component: () => import('./pages/WorklistForm.vue') },
  { path: '/worklists/:name', component: () => import('./pages/WorklistForm.vue') },
  { path: '/reviews', component: () => import('./pages/Reviews.vue') },
  { path: '/reviews/:name', component: () => import('./pages/Review.vue') },
  { path: '/reports', component: () => import('./pages/Reports.vue') },
  { path: '/reports/:key', component: () => import('./pages/Report.vue') },
  { path: '/carried', component: () => import('./pages/Carried.vue') },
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
  // going back returns to the same place in the list; changing a filter does not jump
  scrollBehavior: (to, from, saved) => saved || (to.path === from.path ? false : { top: 0 }),
})

router.beforeEach((to) => {
  if (window.is_guest && !to.meta.public) {
    return { name: 'login', query: to.path === '/' ? {} : { next: to.path } }
  }
})

export default router
