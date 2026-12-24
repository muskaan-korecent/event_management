<script setup lang="ts">
import { DesktopShell, FrappeUIProvider, createResource, toast } from 'frappe-ui'
import { computed, provide, unref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { signOutKey } from './signOut'
import OrganizerSidebar from './components/OrganizerSidebar.vue'

const router = useRouter()
const route = useRoute()
const showOrganizerSidebar = computed(() =>
  ['/dashboard', '/checkin-report'].includes(route.path),
)
const pageClass = computed(() => {
  const path = route.path
  if (path.startsWith('/event/')) return 'page-event-details'
  if (path.startsWith('/book-ticket/')) return 'page-book-ticket'
  if (path === '/booking') return 'page-booking'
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

provide(signOutKey, {
  loading: computed(() => unref(logout.loading)),
  signOut: () => logout.fetch(),
})
</script>

<template>
  <FrappeUIProvider>
    <div :class="['app-shell', pageClass]">
      <DesktopShell>
        <template v-if="showOrganizerSidebar" #sidebar>
          <OrganizerSidebar />
        </template>
        <RouterView />
      </DesktopShell>
    </div>
  </FrappeUIProvider>
</template>

<style scoped>
.app-shell {
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  color: #1f2937;
  background: #f7f8fa;
  --event-brand: #2563eb;
  --event-brand-hover: #1d4ed8;
  --event-navy: #0f172a;
  --event-border: #e5e7eb;
  min-width: 320px;
  min-height: 100vh;
  margin: 0;
}

.app-shell :deep(:where(button, input, select, textarea)) {
  font: inherit;
}

.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) {
  min-height: 100vh;
  background: #f7f8fa;
  color: #1f2937;
  --surface-gray-1: #f7f8fa;
  --surface-gray-2: #f1f5f9;
  --surface-gray-3: #e2e8f0;
  --surface-gray-8: #374151;
  --surface-gray-9: #1f2937;
  --surface-gray-10: #111827;
  --outline-gray-2: #e5e7eb;
  --ink-gray-9: #111827;
  --ink-gray-8: #1f2937;
  --ink-gray-7: #374151;
  --ink-gray-6: #4b5563;
  --ink-gray-5: #6b7280;
}

.app-shell :deep(h1),.app-shell :deep(h2),.app-shell :deep(h3),.app-shell :deep(p) {
  margin-top: 0;
}

.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(header) {
  border-bottom: 1px solid #e5e7eb;
  background: rgba(255, 255, 255, 0.96);
}

.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(header > div) {
  width: min(1120px, calc(100% - 2rem));
  margin-inline: auto;
}

.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(main) {
  width: min(1120px, calc(100% - 2rem));
  margin-inline: auto;
  padding-block: 1.5rem 3rem;
}

.app-shell :deep([data-slot="chart-card"]) {
  border-radius: 12px !important;
}

.app-shell :deep(table) {
  width: 100%;
  border-collapse: collapse;
  background: #fff;
}

.app-shell :deep(th),.app-shell :deep(td) {
  padding: 0.75rem 1rem;
  border-bottom: 1px solid #e5e7eb;
  text-align: left;
}

.app-shell :deep(th) {
  background: #f8fafc;
  color: #64748b;
  font-size: 0.75rem;
  text-transform: uppercase;
}

.app-shell :deep(td) {
  color: #334155;
  font-size: 0.875rem;
}

.app-shell :deep(img) {
  max-width: 100%;
}

.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(:where(button, a, input, select, textarea):focus-visible) {
  outline: 2px solid var(--event-brand);
  outline-offset: 2px;
}

/* Shared page headers */
.app-shell.page-dashboard :deep(header > div),.app-shell.page-checkin-report :deep(header > div),.app-shell.page-gate-scanner :deep(header > div) {
  display: flex;
  min-height: 72px;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.app-shell.page-dashboard :deep(header > div > div:first-child),.app-shell.page-checkin-report :deep(header > div > div:first-child),.app-shell.page-gate-scanner :deep(header > div > div:first-child) {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

/* Dashboard and check-in report */
.app-shell.page-dashboard,
.app-shell.page-checkin-report,
.app-shell.page-gate-scanner {
  min-height: 100vh;
  background: #f8fafc;
  color: #1f2937;
  --surface-base: #fff;
  --surface-white: #fff;
  --surface-elevation-2: #fff;
  --surface-gray-1: #f8fafc;
  --surface-gray-2: #f1f5f9;
  --surface-gray-3: #e2e8f0;
  --surface-gray-8: #374151;
  --surface-gray-9: #1f2937;
  --surface-gray-10: #111827;
  --outline-gray-1: #e5e7eb;
  --outline-gray-2: #e2e8f0;
  --outline-gray-3: #cbd5e1;
  --ink-gray-9: #111827;
  --ink-gray-8: #1f2937;
  --ink-gray-7: #374151;
  --ink-gray-6: #4b5563;
  --ink-gray-5: #6b7280;
  --ink-gray-4: #9ca3af;
}

.app-shell.page-dashboard,
.app-shell.page-checkin-report {
  height: 100vh;
  overflow: hidden;
}

.app-shell.page-dashboard :deep(.dashboard-header) {
  border-color: var(--outline-gray-2);
  background: var(--surface-base);
}

.app-shell.page-dashboard :deep(.dashboard-header > div),.app-shell.page-checkin-report :deep(.checkin-report-page-header) {
  width: min(1280px, calc(100% - 2rem));
  min-height: 72px;
  margin-inline: auto;
  padding-right: 7rem;
  justify-content: space-between;
}

.app-shell.page-dashboard :deep(.dashboard-main),.app-shell.page-checkin-report :deep(.checkin-report-main) {
  width: min(1280px, calc(100% - 2rem));
  margin-inline: auto;
  padding-block: 2.25rem 3rem;
  gap: 1.25rem;
}

.app-shell.page-dashboard :deep([data-slot="chart-card"].organizer-chart-card),.app-shell.page-checkin-report :deep([data-slot="chart-card"].organizer-chart-card) {
  border: 1px solid var(--outline-gray-2);
  border-radius: 0.75rem !important;
  background: var(--surface-base);
  padding: 1rem 1.25rem;
  box-shadow: 0 1px 2px rgb(15 23 42 / 5%);
}

.app-shell.page-dashboard :deep([data-slot="chart-card"].organizer-metric),.app-shell.page-checkin-report :deep([data-slot="chart-card"].organizer-metric) {
  border-color: var(--outline-gray-2);
  border-radius: 0.75rem;
  background: var(--surface-base);
  padding: 1.25rem;
  box-shadow: 0 1px 2px rgb(15 23 42 / 5%);
}

.app-shell.page-dashboard :deep(.dashboard-page .mt-1) {
  margin-top: 0.25rem;
}

.app-shell.page-dashboard :deep(.dashboard-page .mt-3) {
  margin-top: 0.75rem;
}

.app-shell.page-dashboard :deep(.dashboard-registration-list) {
  --list-gap: 1rem;
  --list-row-padding-x: 1rem;
}

.app-shell.page-checkin-report :deep(.checkin-report-page) {
  min-height: 100vh;
}

.app-shell.page-checkin-report :deep(.checkin-report-header) {
  border-color: var(--outline-gray-2);
  background: var(--surface-base);
}

.app-shell.page-checkin-report :deep(.checkin-report-attendee-list) {
  --list-gap: 1rem;
  --list-row-padding-x: 1rem;
}

.app-shell.page-dashboard :deep(main),.app-shell.page-checkin-report :deep(main) {
  display: grid;
  gap: 1.25rem;
}

.app-shell.page-dashboard :deep(main [aria-label="Event statistics"]),.app-shell.page-checkin-report :deep(main [aria-label="Attendance summary"]) {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 1rem;
}

.app-shell.page-dashboard :deep(main [aria-label="Event trends"]),.app-shell.page-checkin-report :deep(main [aria-label="Attendance charts"]) {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1rem;
}

.app-shell.page-gate-scanner :deep(form) {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: end;
  gap: 0.75rem;
}

.app-shell.page-gate-scanner :deep(main section > div) {
  min-width: 0;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-page) {
  min-height: 100vh;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-page-header) {
  border-color: var(--outline-gray-2);
  background: var(--surface-base);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-page-header > div) {
  width: min(1280px, calc(100% - 2rem));
  min-height: 72px;
  margin-inline: auto;
  padding-right: 7rem;
  justify-content: space-between;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-main) {
  display: grid;
  width: min(1280px, calc(100% - 2rem));
  max-width: none;
  gap: 1.25rem;
  margin-inline: auto;
  padding-block: 2.25rem 3rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-grid) {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: start;
  gap: 1.25rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-panel) {
  min-width: 0;
  border: 1px solid var(--outline-gray-2);
  border-radius: 0.75rem;
  background: var(--surface-base);
  padding: 1.25rem;
  box-shadow: 0 1px 2px rgb(15 23 42 / 5%);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-panel-heading) {
  display: flex;
  align-items: center;
  gap: 0.875rem;
  margin-bottom: 1.25rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-panel-heading > span) {
  display: flex;
  width: 2.5rem;
  height: 2.5rem;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 0.75rem;
  background: var(--surface-blue-2);
  color: var(--ink-blue-7);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-panel h2) {
  margin: 0;
  color: var(--ink-gray-9);
  font-size: 1rem;
  font-weight: 600;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-panel p) {
  margin: 0.25rem 0 0;
  color: var(--ink-gray-6);
  font-size: 0.875rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-search) {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: end;
  gap: 0.75rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-search input) {
  min-height: 2.5rem;
  border: 1px solid var(--outline-gray-2);
  border-radius: 0.625rem;
  background: var(--surface-base);
  color: var(--ink-gray-9);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-search input::placeholder) {
  color: var(--ink-gray-5);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-results) {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-message) {
  grid-column: 1 / -1;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result) {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  border: 1px solid var(--outline-gray-1);
  border-radius: 0.75rem;
  background: var(--surface-base);
  padding: 0.875rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child) {
  display: flex;
  min-width: 0;
  align-items: center;
  gap: 0.75rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child > div) {
  min-width: 0;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child p:first-child) {
  overflow: hidden;
  color: var(--ink-gray-9);
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child p:nth-child(2)) {
  overflow: hidden;
  color: var(--ink-gray-5);
  font-size: 0.75rem;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child div div) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem;
  margin-top: 0.5rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-result > div:first-child div div > span) {
  color: var(--ink-gray-5);
  font-size: 0.75rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-search-state) {
  display: flex;
  min-height: 6rem;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  color: var(--ink-gray-6);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-camera) {
  display: grid;
  gap: 1rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-controls) {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.625rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-preview) {
  position: relative;
}

.app-shell.page-gate-scanner :deep(#qr-reader) {
  min-height: 16rem;
  overflow: hidden;
  border: 1px dashed var(--outline-gray-3);
  border-radius: 0.875rem;
  background: var(--surface-gray-1);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-placeholder) {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  color: var(--ink-gray-5);
  pointer-events: none;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-placeholder > svg) {
  width: 2rem;
  height: 2rem;
  color: var(--ink-gray-4);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee) {
  grid-column: 1 / -1;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-header) {
  display: flex;
  align-items: flex-start;
  gap: 0.875rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-header > span) {
  display: flex;
  width: 2.5rem;
  height: 2.5rem;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 0.75rem;
  background: var(--surface-blue-2);
  color: var(--ink-blue-7);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-header h2) {
  margin: 0;
  color: var(--ink-gray-9);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-header p) {
  margin-top: 0.375rem;
  color: var(--ink-gray-6);
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-details) {
  display: grid;
  gap: 1rem;
  margin-top: 1rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-details > div:first-child) {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-details > div:first-child p:first-child) {
  color: var(--ink-gray-5);
  font-size: 0.75rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-attendee-details > div:first-child p:last-child) {
  margin-top: 0.25rem;
  color: var(--ink-gray-9);
  font-weight: 600;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-details-grid) {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
  margin: 0;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-details-grid > div) {
  min-width: 0;
  border: 1px solid var(--outline-gray-1);
  border-radius: 0.75rem;
  background: var(--surface-base);
  padding: 0.875rem;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-details-grid dt) {
  color: var(--ink-gray-5);
  font-size: 0.75rem;
  font-weight: 500;
}

.app-shell.page-gate-scanner :deep(.gate-scanner-details-grid dd) {
  margin: 0.375rem 0 0;
  overflow-wrap: anywhere;
  color: var(--ink-gray-8);
  font-size: 0.875rem;
}

/* Not found */
.app-shell.page-not-found :deep(.page-not-found-view) {
  display: flex;
  min-height: 70vh;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  padding: 2rem;
  text-align: center;
}

.app-shell.page-not-found :deep(.page-not-found-view p:first-of-type) {
  margin: 0;
  color: #111827;
  font-size: 1.5rem;
  font-weight: 700;
}

.app-shell.page-not-found :deep(.page-not-found-view p:nth-of-type(2)) {
  margin: 0 0 0.75rem;
  color: #6b7280;
}

@media (max-width: 900px) {
  .app-shell.page-dashboard :deep(main [aria-label="Event trends"]),.app-shell.page-checkin-report :deep(main [aria-label="Attendance charts"]) {
    grid-template-columns: 1fr;
  }

  .app-shell.page-gate-scanner :deep(.gate-scanner-grid) {
    grid-template-columns: 1fr;
  }

  .app-shell.page-gate-scanner :deep(.gate-scanner-details-grid) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(header > div),.app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(main) {
    width: calc(100% - 1.25rem);
  }

  .app-shell:not(.page-register):not(.page-events):not(.page-event-details):not(.page-book-ticket):not(.page-booking):not(.page-ticket):not(.page-my-registrations) :deep(header > div) {
    min-height: 64px;
  }

  .app-shell.page-dashboard :deep(header > div),.app-shell.page-checkin-report :deep(header > div),.app-shell.page-gate-scanner :deep(header > div) {
    align-items: flex-start;
    flex-direction: column;
    justify-content: center;
  }

  .app-shell.page-dashboard :deep(.dashboard-header > div) {
    align-items: center;
    flex-direction: row;
    min-height: 64px;
  }

  .app-shell.page-dashboard :deep(.dashboard-header > div),.app-shell.page-checkin-report :deep(.checkin-report-page-header),.app-shell.page-gate-scanner :deep(.gate-scanner-page-header > div) {
    min-height: 64px;
    padding-right: 0;
  }

  .app-shell.page-gate-scanner :deep(.gate-scanner-page-header > div) {
    width: calc(100% - 1.25rem);
    align-items: center;
    flex-direction: row;
  }

  .app-shell.page-dashboard :deep(.dashboard-header-actions) {
    margin-right: 0;
  }

  .app-shell.page-dashboard :deep(.dashboard-main) {
    padding-top: 3rem;
  }

  .app-shell.page-checkin-report :deep(.checkin-report-header > div) {
    align-items: center;
    flex-direction: row;
  }

  .app-shell.page-dashboard :deep(.dashboard-main),.app-shell.page-checkin-report :deep(.checkin-report-main),.app-shell.page-gate-scanner :deep(.gate-scanner-main) {
    padding-top: 3rem;
  }

  .app-shell.page-gate-scanner :deep(.gate-scanner-search) {
    grid-template-columns: 1fr;
  }

  .app-shell.page-gate-scanner :deep(.gate-scanner-result) {
    align-items: flex-start;
    flex-direction: column;
  }

}
</style>
