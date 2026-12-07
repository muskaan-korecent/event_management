<script setup lang="ts">
import { computed } from 'vue'
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { useRoute } from 'vue-router'

const route = useRoute()
const registrationName = String(route.params.name)

const registration = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.get_ticket_details',
  params: { registration_name: registrationName },
  auto: true
})

interface TicketDetails {
  name: string
  event: string
  attendee_name: string
  attendee_email: string
  attendee_phone: string
  ticket_type: string
  ticket_price: number
  total_amount: number
  payment_status: string
  registration_status: string
  qr_code_data: string
}

const data = computed(() => registration.data as TicketDetails | null)
const hasQrCode = computed(() => Boolean(data.value?.qr_code_data))
const isConfirmed = computed(() =>
  Boolean(data.value && ['Confirmed', 'Checked In'].includes(data.value.registration_status))
)
const isCancelled = computed(() => data.value?.registration_status === 'Cancelled')
const qrImage = computed(() => data.value?.qr_code_data || '')

const statusTheme = computed(() => {
  if (isConfirmed.value) return 'green'
  if (isCancelled.value) return 'red'
  return 'amber'
})

const details = computed(() => {
  if (!data.value) return []
  return [
    { label: 'Attendee name', value: data.value.attendee_name, icon: 'lucide-user-round' },
    { label: 'Email address', value: data.value.attendee_email, icon: 'lucide-mail' },
    { label: 'Phone number', value: data.value.attendee_phone, icon: 'lucide-phone' },
    { label: 'Ticket type', value: data.value.ticket_type, icon: 'lucide-ticket' },
    { label: 'Ticket price', value: formatPrice(data.value.ticket_price), icon: 'lucide-tag' },
    { label: 'Total amount', value: formatPrice(data.value.total_amount), icon: 'lucide-credit-card' },
    { label: 'Registration ID', value: data.value.name, icon: 'lucide-hash' },
    { label: 'Payment status', value: data.value.payment_status, icon: 'lucide-shield-check' }
  ]
})

function formatPrice(price: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}

function downloadTicket() {
  window.print()
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-surface-gray-2 pb-12">
    <!-- Header -->
    <header class="border-b border-outline-gray-2 bg-surface-white">
      <div class="mx-auto flex h-16 max-w-4xl items-center gap-3 px-4 sm:px-6">
        <span class="flex h-9 w-9 items-center justify-center rounded-xl bg-surface-gray-9 text-ink-white shadow-sm">
          <Icon icon="lucide-calendar-days" class="h-4 w-4" />
        </span>
        <div class="leading-tight">
          <p class="text-sm font-semibold text-ink-gray-9">Event Management</p>
          <p class="text-xs text-ink-gray-5">Attendee portal</p>
        </div>
      </div>
    </header>

    <!-- Main Content -->
    <main class="mx-auto mt-8 w-full max-w-3xl px-4 sm:px-6">
      <!-- Loading -->
      <div v-if="registration.loading" class="flex flex-col items-center justify-center gap-4 py-24 text-ink-gray-5">
        <Icon icon="lucide-loader-2" class="h-8 w-8 animate-spin text-ink-blue-3" />
        <p class="text-sm">Loading your ticket...</p>
      </div>

      <!-- Error -->
      <Alert v-else-if="registration.error" title="Unable to load your ticket" theme="red">
        <template #description>
          <p>Please try again or contact the organizer.</p>
        </template>
        <template #actions>
          <Button label="Try again" icon-left="lucide-refresh-cw" size="sm" variant="outline" @click="registration.reload()" />
        </template>
      </Alert>

      <!-- Ticket -->
      <article v-else-if="data" class="overflow-hidden rounded-2xl border border-outline-gray-2 bg-surface-white shadow-sm">
        
        <!-- Ticket Header -->
        <header class="border-b border-outline-gray-2 bg-surface-gray-9 p-6 sm:p-8 text-ink-white">
          <div class="flex items-center gap-4">
            <span class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-surface-blue-4 text-ink-white">
              <Icon icon="lucide-ticket" class="h-6 w-6" />
            </span>
            <div>
              <Badge label="Your event pass" theme="blue" variant="subtle" />
              <h1 class="mt-1 text-2xl font-bold tracking-tight">Your Event Pass</h1>
              <p class="text-sm text-ink-gray-4">Present this ticket at the entrance.</p>
            </div>
          </div>
        </header>

        <!-- Ticket Body -->
        <section class="space-y-6 p-6 sm:p-8">
          
          <!-- Status & Event -->
          <div class="flex flex-col gap-4 border-b border-outline-gray-2 pb-6 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p class="text-xs font-semibold uppercase tracking-wider text-ink-gray-5">Event</p>
              <h2 class="text-xl font-bold text-ink-gray-9">{{ data.event }}</h2>
            </div>
            <Badge :label="data.registration_status" :theme="statusTheme" variant="subtle" size="lg" />
          </div>

          <!-- Details Grid -->
          <dl class="grid gap-3 sm:grid-cols-2">
            <div v-for="item in details" :key="item.label" class="flex gap-3 rounded-lg border border-outline-gray-2 bg-surface-gray-1 p-3">
              <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-surface-blue-1 text-ink-blue-3">
                <Icon :icon="item.icon" class="h-4 w-4" />
              </span>
              <div class="min-w-0">
                <dt class="text-xs font-medium text-ink-gray-5">{{ item.label }}</dt>
                <dd class="mt-0.5 truncate text-sm font-semibold text-ink-gray-9">{{ item.value }}</dd>
              </div>
            </div>
          </dl>

          <!-- QR Code -->
          <section class="flex flex-col items-center rounded-xl border border-outline-gray-2 bg-surface-gray-1 p-6 text-center">
            <template v-if="hasQrCode">
              <h3 class="text-lg font-bold text-ink-gray-9">Entry QR Code</h3>
              <p class="mt-1 text-sm text-ink-gray-5" v-if="isConfirmed">Present this at the event entrance.</p>
              
              <div class="my-4 flex justify-center" v-if="isConfirmed">
                <img v-if="qrImage" :src="qrImage" alt="Event entry QR code" class="h-48 w-48 rounded-lg bg-surface-white p-2 shadow-sm" />
                <Alert v-else title="QR code unavailable" description="Please contact the organizer." theme="amber" class="w-full text-left" />
              </div>
              
              <Alert v-else-if="isCancelled" title="Registration cancelled" description="This QR code will not be accepted for entry." theme="red" class="w-full text-left" />
              <Alert v-else title="Entry subject to approval" description="This QR code is displayed regardless of status. Entry is subject to approval." theme="amber" class="w-full text-left" />

              <p class="mt-4 flex items-center justify-center gap-1.5 text-xs font-medium text-ink-gray-5">
                <Icon icon="lucide-shield-check" class="h-3.5 w-3.5" /> Keep this ticket safe.
              </p>
            </template>

            <template v-else>
              <Icon icon="lucide-clock-3" class="mb-2 h-8 w-8 text-ink-gray-4" />
              <h3 class="text-lg font-bold text-ink-gray-9">QR Code Unavailable</h3>
              <p class="mt-1 text-sm text-ink-gray-5">The QR image could not be loaded. Refresh or contact the organizer.</p>
              <Button label="Refresh ticket" icon-left="lucide-refresh-cw" variant="outline" class="mt-4" @click="registration.reload()" />
            </template>
          </section>

          <!-- Footer Action -->
          <div class="border-t border-outline-gray-2 pt-6 text-center">
            <p class="mb-4 text-sm text-ink-gray-5">Registration ID: <span class="font-mono font-semibold text-ink-gray-9">{{ data.name }}</span></p>
            <Button v-if="qrImage" label="Download / Print Ticket" icon-left="lucide-download" variant="solid" theme="gray" size="lg" class="w-full sm:w-auto" @click="downloadTicket" />
          </div>

        </section>
      </article>

      <p class="mt-8 text-center text-sm text-ink-gray-5">
        Please keep your ticket ready when arriving at the event.
      </p>
    </main>
  </div>
</template>