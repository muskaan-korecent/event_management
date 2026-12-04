<script setup lang="ts">
import { Button, DesktopShell, FrappeUIProvider, createResource, toast } from 'frappe-ui'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const router = useRouter()
const route = useRoute()
const pageClass = computed(() => {
  const path = route.path
  if (path.startsWith('/event/')) return 'page-event-details'
  if (path.startsWith('/book-ticket/')) return 'page-book-ticket'
  if (path.startsWith('/booking/')) return 'page-booking'
  if (path.startsWith('/ticket/')) return 'page-ticket'
  if (path === '/dashboard') return 'page-dashboard'
  if (path === '/gate-scanner') return 'page-gate-scanner'
  if (path === '/checkin-report') return 'page-checkin-report'
  if (path === '/my-registrations') return 'page-my-registrations'
  if (path === '/register') return 'page-register'
  if (path === '/events') return 'page-events'
  return 'page-not-found'
})

const logout = createResource({
  url: 'logout',
  onSuccess() {
    window.location.assign(router.resolve('/register').href)
  },
  onError(error: { messages?: string[] }) {
    toast.error(error.messages?.join('\n') || 'Could not sign out. Please try again.')
  }
})
</script>

<template>
  <FrappeUIProvider>
    <div :class="['app-shell', pageClass]">
      <DesktopShell>
        <RouterView />
      </DesktopShell>
      <Button
        class="app-signout-button"
        label="Sign out"
        icon-left="lucide-log-out"
        variant="outline"
        theme="gray"
        :loading="logout.loading"
        @click="logout.fetch()"
      />
    </div>
  </FrappeUIProvider>
</template>
