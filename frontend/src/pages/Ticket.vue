<script setup lang="ts">
import { computed } from 'vue'
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { useRoute } from 'vue-router'

const route = useRoute()
const registrationName = String(route.params.name)

const registration = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.get_ticket_details',
  params: {
    registration_name: registrationName
  },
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
  <main class="min-h-screen bg-surface-gray-1 px-3 py-6 sm:px-4 sm:py-12">
    <div class="mx-auto max-w-2xl">
      <!-- Loading -->
      <div
        v-if="registration.loading"
        class="rounded-6 border border-outline-gray-1 bg-surface-base p-10 text-center shadow-sm"
        role="status"
        aria-busy="true"
      >
        <span class="mx-auto grid size-12 place-items-center rounded-full bg-surface-blue-1 text-ink-blue-7">
          <span class="size-6 animate-spin rounded-full border-2 border-outline-gray-2 border-t-ink-blue-6"></span>
        </span>
        <p class="mt-4 text-sm font-medium text-ink-gray-7">Loading your ticket...</p>
      </div>

      <!-- Error -->
      <Alert
        v-else-if="registration.error"
        title="Unable to load your ticket"
        description="Please try again."
        theme="red"
      >
        <template #actions>
          <Button
            label="Try again"
            icon-left="lucide-refresh-cw"
            size="sm"
            variant="outline"
            @click="registration.reload()"
          />
        </template>
      </Alert>

      <!-- Ticket -->
      <article
        v-else-if="data"
        class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base shadow-md"
      >
        <!-- Header -->
        <header class="relative isolate overflow-hidden bg-gradient-to-br from-surface-gray-9 via-surface-gray-8 to-surface-gray-7 px-6 py-9 text-white sm:px-10 sm:py-11">
          <div class="pointer-events-none absolute -right-20 -top-24 size-64 rounded-full border border-white/10 shadow-[0_0_0_28px_rgba(255,255,255,0.03),0_0_0_58px_rgba(255,255,255,0.02)]"></div>
          <div class="pointer-events-none absolute -bottom-28 left-1/3 size-60 rounded-full bg-white/5 blur-3xl"></div>

          <div class="relative">
            <p class="text-xs font-semibold uppercase tracking-[0.25em] text-white/60">
              Event Management
            </p>
            <span class="mt-6 grid size-12 place-items-center rounded-full bg-white/10 text-white ring-4 ring-white/10">
              <Icon icon="lucide-ticket" class="size-6" />
            </span>
            <h1 class="mt-4 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
              Your Event Pass
            </h1>
            <p class="mt-2 text-sm text-white/70">Your experience starts here.</p>
          </div>
        </header>

        <!-- Body -->
        <section class="px-6 py-8 sm:px-10">
          <!-- Status row -->
          <div class="flex flex-wrap items-center justify-between gap-3">
            <span class="text-xs font-semibold uppercase tracking-[0.15em] text-ink-gray-5">
              Admission ticket
            </span>
            <Badge :label="data.registration_status" :theme="statusTheme" variant="subtle" size="lg" />
          </div>

          <!-- Event -->
          <div class="my-7 rounded-5 border border-outline-blue-1 bg-surface-blue-1 px-5 py-4">
            <p class="text-xs font-semibold uppercase tracking-[0.15em] text-ink-blue-6">Event</p>
            <h2 class="mt-1 text-2xl font-semibold text-ink-gray-9">{{ data.event }}</h2>
          </div>

          <!-- Details -->
          <dl class="grid grid-cols-1 gap-x-6 gap-y-5 sm:grid-cols-2">
            <div v-for="item in details" :key="item.label" class="flex min-w-0 items-start gap-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-5 bg-surface-gray-2 text-ink-gray-6">
                <Icon :icon="item.icon" class="size-4" />
              </span>
              <div class="min-w-0">
                <dt class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">
                  {{ item.label }}
                </dt>
                <dd class="mt-0.5 break-words text-sm font-semibold text-ink-gray-9">
                  {{ item.value }}
                </dd>
              </div>
            </div>
          </dl>

          <div class="my-8 border-t-2 border-dashed border-outline-gray-2"></div>

          <!-- QR -->
          <section class="text-center">
            <template v-if="hasQrCode">
              <h3 class="text-xl font-semibold text-ink-gray-9">Your Entry QR Code</h3>

              <p v-if="isConfirmed" class="mt-2 text-sm text-ink-gray-6">
                Present this QR code at the event entrance.
              </p>
              <div v-else-if="isCancelled" class="mt-3 text-left">
                <Alert
                  title="Registration cancelled"
                  description="Its QR code will not be accepted for entry."
                  theme="red"
                />
              </div>
              <div v-else class="mt-3 text-left">
                <Alert
                  title="Entry subject to approval"
                  description="This QR code is displayed regardless of status. Entry is subject to registration approval."
                  theme="amber"
                />
              </div>

              <div
                v-if="qrImage"
                class="mx-auto mt-5 inline-flex rounded-6 border border-outline-gray-2 bg-white p-4 shadow-sm"
              >
                <img :src="qrImage" alt="Event entry QR code" class="size-52 object-contain" />
              </div>

              <div v-else class="mt-3 text-left">
                <Alert
                  title="QR code not available"
                  description="Please contact the organizer."
                  theme="amber"
                />
              </div>

              <p class="mt-4 flex items-center justify-center gap-2 text-xs font-semibold uppercase tracking-[0.2em] text-ink-gray-5">
                <Icon icon="lucide-shield-check" class="size-4 text-ink-green-6" />
                Keep this ticket safe
              </p>
            </template>

            <template v-else>
              <span class="mx-auto grid size-14 place-items-center rounded-full bg-surface-amber-2 text-ink-amber-7">
                <Icon icon="lucide-clock-3" class="size-7" />
              </span>
              <h3 class="mt-4 text-xl font-semibold text-ink-gray-9">QR Code Unavailable</h3>
              <p class="mt-2 text-sm text-ink-gray-6">
                The QR image could not be loaded. Refresh this page or contact the event organizer.
              </p>
              <Button
                class="mt-5"
                label="Refresh ticket status"
                icon-left="lucide-refresh-cw"
                variant="outline"
                :loading="registration.loading"
                @click="registration.reload()"
              />
            </template>
          </section>

          <!-- Footer -->
          <div class="mt-8 border-t-2 border-dashed border-outline-gray-2 pt-6 text-center">
            <p class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">Registration ID</p>
            <p class="mt-1 break-all font-mono text-sm font-semibold text-ink-gray-9">{{ data.name }}</p>
            <p class="mt-4 text-xs text-ink-gray-5">
              Thank you for registering. We look forward to seeing you!
            </p>
          </div>

          <Button
            v-if="qrImage"
            class="mt-6 w-full print:hidden"
            label="Download / Print Ticket"
            icon-left="lucide-download"
            variant="solid"
            theme="gray"
            size="lg"
            @click="downloadTicket"
          />
        </section>
      </article>

      <p class="mt-5 text-center text-xs text-ink-gray-5 print:hidden">
        Please keep your ticket ready when arriving at the event.
      </p>
    </div>
  </main>
</template>