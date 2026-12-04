import { createApp, h } from 'vue'
import { frappeRequest, setConfig } from 'frappe-ui'
import App from './App.vue'
import { router } from './router'
import './style.css'

setConfig('resourceFetcher', frappeRequest)

async function initializeApp() {
  const response = await fetch(
    '/api/method/event_management.event_management.doctype.event_attendee.api.get_session_context',
    { headers: { Accept: 'application/json' } }
  )
  if (!response.ok) {
    throw new Error(`Frappe session setup failed (${response.status}).`)
  }

  const result = await response.json() as {
    message?: { csrf_token?: string }
  }
  const csrfToken = result.message?.csrf_token
  if (!csrfToken) {
    throw new Error('Frappe did not provide a CSRF token.')
  }
  window.csrf_token = csrfToken
  createApp(App).use(router).mount('#app')
}

initializeApp().catch((error: unknown) => {
  console.error('Unable to initialize the Event Management app.', error)
  createApp({
    render: () => h('p', 'Unable to connect to Frappe. Please refresh the page and try again.'),
  }).mount('#app')
})