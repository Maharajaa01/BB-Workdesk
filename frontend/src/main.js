import { createApp } from 'vue'
import { FrappeUI } from 'frappe-ui'
import './index.css'
import App from './App.vue'
import router from './router'
import { __ } from './i18n'
import { installNetGuard, recoverMissingScreens } from './keep-alive'
import { startPwa } from './pwa'

// The page is a template: these come through as text or real values depending on the build tool.
window.is_guest = ['true', 'True', '1', true, 1].includes(window.is_guest)

installNetGuard()
recoverMissingScreens(router, 'workdesk-screen-reload')
startPwa()
const app = createApp(App).use(router).use(FrappeUI, { socketio: false })
app.config.globalProperties.__ = __
router.isReady().then(() => app.mount('#app'))
