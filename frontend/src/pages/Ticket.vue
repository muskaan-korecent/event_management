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
  <div>
    <header class="ticket-page-header">
      <div>
        <span>
          <Icon icon="lucide-calendar-days" />
        </span>
        <div>
          <p>
            Event Management
          </p>
          <p>Attendee portal</p>
        </div>
      </div>
    </header>

    <main class="ticket-page-main">
      <!-- Loading -->
      <div
        v-if="registration.loading"
        role="status"
        aria-busy="true"
        class="ticket-loading"
      >
        <span>
          <span></span>
        </span>
        <p>Loading your ticket...</p>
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
        class="ticket-card"
      >
        <!-- Header -->
        <header class="ticket-card-header">
          <div>
            <span>
              <Icon icon="lucide-ticket" />
            </span>
            <div>
              <Badge label="Your event pass" theme="blue" variant="subtle" />
              <h1>
                Your Event Pass
              </h1>
              <p>Your ticket and entry details.</p>
            </div>
          </div>
        </header>

        <!-- Body -->
        <section class="ticket-card-body">
          <!-- Status row -->
          <div class="ticket-status">
            <span>
              Admission ticket
            </span>
            <Badge :label="data.registration_status" :theme="statusTheme" variant="subtle" size="lg" />
          </div>

          <!-- Event -->
          <div class="ticket-event">
            <p>Event</p>
            <h2>{{ data.event }}</h2>
          </div>

          <!-- Details -->
          <dl class="ticket-details">
            <div v-for="item in details" :key="item.label">
              <span>
                <Icon :icon="item.icon" />
              </span>
              <div>
                <dt>
                  {{ item.label }}
                </dt>
                <dd>
                  {{ item.value }}
                </dd>
              </div>
            </div>
          </dl>

          <!-- QR -->
          <section class="ticket-qr">
            <template v-if="hasQrCode">
              <h3>Your Entry QR Code</h3>

              <p v-if="isConfirmed">
                Present this QR code at the event entrance.
              </p>
              <div v-else-if="isCancelled">
                <Alert
                  title="Registration cancelled"
                  description="Its QR code will not be accepted for entry."
                  theme="red"
                />
              </div>
              <div v-else>
                <Alert
                  title="Entry subject to approval"
                  description="This QR code is displayed regardless of status. Entry is subject to registration approval."
                  theme="amber"
                />
              </div>

              <div
                v-if="qrImage"
              >
                <img :src="qrImage" alt="Event entry QR code" />
              </div>

              <div v-else>
                <Alert
                  title="QR code not available"
                  description="Please contact the organizer."
                  theme="amber"
                />
              </div>

              <p>
                <Icon icon="lucide-shield-check" />
                Keep this ticket safe
              </p>
            </template>

            <template v-else>
              <span>
                <Icon icon="lucide-clock-3" />
              </span>
              <h3>QR Code Unavailable</h3>
              <p>
                The QR image could not be loaded. Refresh this page or contact the event organizer.
              </p>
              <Button
                label="Refresh ticket status"
                icon-left="lucide-refresh-cw"
                variant="outline"
                :loading="registration.loading"
                @click="registration.reload()"
              />
            </template>
          </section>

          <!-- Footer -->
          <div class="ticket-footer">
            <p>Registration ID</p>
            <p>{{ data.name }}</p>
            <p>
              Thank you for registering. We look forward to seeing you!
            </p>
          </div>

          <Button
            v-if="qrImage"
            label="Download / Print Ticket"
            icon-left="lucide-download"
            variant="solid"
            theme="gray"
            size="lg"
            @click="downloadTicket"
          />
        </section>
      </article>

      <p class="ticket-footer-note">
        Please keep your ticket ready when arriving at the event.
      </p>
    </main>
  </div>
</template>

<style scoped>
.ticket-page-header {
  border-bottom: 1px solid var(--event-border, #e5e7eb);
  background: #fff;
}

.ticket-page-header > div {
  display: flex;
  min-height: 4rem;
  align-items: center;
  gap: 0.75rem;
}

.ticket-page-header > div > span {
  display: flex;
  width: 2.25rem;
  height: 2.25rem;
  align-items: center;
  justify-content: center;
  border-radius: 0.625rem;
  background: var(--event-brand, #2563eb);
  color: #fff;
}

.ticket-page-header p {
  margin: 0;
  line-height: 1.4;
}

.ticket-page-header p:first-child {
  color: #111827;
  font-size: 0.9375rem;
  font-weight: 600;
}

.ticket-page-header p:last-child {
  color: #6b7280;
  font-size: 0.75rem;
}

.ticket-page-main {
  display: grid;
  justify-items: center;
  gap: 1rem;
}

.ticket-card {
  width: 100%;
  max-width: 760px;
  overflow: hidden;
  border: 1px solid var(--event-border, #e5e7eb);
  border-radius: 1rem;
  background: #fff;
  box-shadow: 0 12px 36px rgb(15 23 42 / 8%);
}

.ticket-card-header {
  border: 0;
  background: #0f172a;
  color: #fff;
  padding: 1.5rem;
}

.ticket-card-header > div {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.ticket-card-header > div > span {
  display: flex;
  width: 2.75rem;
  height: 2.75rem;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  border-radius: 0.75rem;
  background: var(--event-brand, #2563eb);
  color: #fff;
  font-size: 1.25rem;
}

.ticket-card-header h1 {
  margin: 0.375rem 0 0.25rem;
  color: #fff;
  font-size: 1.5rem;
  font-weight: 700;
}

.ticket-card-header p {
  margin: 0;
  color: #cbd5e1;
}

.ticket-card-body {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding: 1.5rem;
}

.ticket-status {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  border-bottom: 1px solid #e5e7eb;
  padding-bottom: 1rem;
  color: #6b7280;
  font-size: 0.8125rem;
  font-weight: 600;
}

.ticket-event {
  border-left: 4px solid var(--event-brand, #2563eb);
  border-radius: 0.5rem;
  background: #eff6ff;
  padding: 1rem 1.25rem;
}

.ticket-event p {
  margin: 0 0 0.25rem;
  color: #6b7280;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.ticket-event h2 {
  margin: 0;
  color: #111827;
  font-size: 1.125rem;
  font-weight: 700;
}

.ticket-details {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin: 0;
}

.ticket-details > div {
  min-width: 0;
  border: 1px solid #e5e7eb;
  border-radius: 0.625rem;
  background: #f7f8fa;
  padding: 0.875rem;
}

.ticket-details > div > span {
  display: inline-flex;
  width: 2rem;
  height: 2rem;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.5rem;
  border-radius: 0.5rem;
  background: #eff6ff;
  color: var(--event-brand, #2563eb);
}

.ticket-details dt {
  color: #6b7280;
  font-size: 0.75rem;
  font-weight: 600;
}

.ticket-details dd {
  margin: 0.25rem 0 0;
  overflow-wrap: anywhere;
  color: #111827;
  font-size: 0.875rem;
  font-weight: 500;
}

.ticket-qr {
  border: 1px solid #e5e7eb;
  border-radius: 0.75rem;
  background: #f8fafc;
  padding: 1.25rem;
  text-align: center;
}

.ticket-qr h3 {
  margin: 0;
  color: #111827;
  font-size: 1rem;
  font-weight: 700;
}

.ticket-qr p {
  color: #6b7280;
  font-size: 0.875rem;
}

.ticket-qr > div > img {
  width: 220px;
  height: 220px;
  display: block;
  margin: 1rem auto;
  object-fit: contain;
  border-radius: 0.5rem;
  background: #fff;
  padding: 0.5rem;
}

.ticket-footer {
  border-top: 1px solid #e5e7eb;
  padding-top: 1rem;
}

.ticket-footer p {
  margin: 0.25rem 0;
  color: #6b7280;
  font-size: 0.8125rem;
}

.ticket-footer p:nth-child(2) {
  color: #111827;
  font-family: ui-monospace, monospace;
  font-weight: 600;
}

.ticket-footer-note {
  color: #6b7280;
  text-align: center;
  font-size: 0.8125rem;
}

.ticket-loading {
  display: flex;
  min-height: 12rem;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: #6b7280;
}

.ticket-loading > span {
  display: block;
  width: 2rem;
  height: 2rem;
  border: 3px solid #dbeafe;
  border-top-color: var(--event-brand, #2563eb);
  border-radius: 50%;
  animation: ticket-spin 0.8s linear infinite;
}

@keyframes ticket-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 640px) {
  .ticket-card-header,
  .ticket-card-body {
    padding: 1.125rem;
  }

  .ticket-details {
    grid-template-columns: 1fr;
  }
}

@media print {
  :global(.app-shell > button:last-child),
  .ticket-page-header,
  .ticket-footer-note,
  .ticket-card-body > button {
    display: none !important;
  }

  .ticket-card {
    max-width: none;
    border: 0;
    box-shadow: none;
  }
}
</style>