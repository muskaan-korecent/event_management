<script setup lang="ts">
import {
  Alert,
  Badge,
  Button,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Spinner,
  createResource,
} from 'frappe-ui'
import { List, ListCell, ListRow, ListRows } from 'frappe-ui/list'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

// ─── Types ───────────────────────────────────────────────────────────────────

interface TicketGroupItem {
  name: string
  attendee_name: string
  ticket_type: string
  registration_status: string
  payment_status: string
  ticket_price: number
  total_amount: number
  has_qr_code: boolean
}

interface TicketGroup {
  event: string
  ticket_type: string
  total_tickets: number
  total_amount: number
  payment_status: string
  tickets: TicketGroupItem[]
}

interface RazorpayPaymentResponse {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

interface RazorpayOrder {
  order_id: string
  key_id: string
  amount: number
  currency: string
  event: string
  prefill: { name: string; email: string; contact: string }
}

interface RazorpayCheckoutOptions {
  key: string
  amount: number
  currency: string
  name: string
  description: string
  order_id: string
  prefill: RazorpayOrder['prefill']
  theme: { color: string }
  handler: (response: RazorpayPaymentResponse) => void
  modal?: { ondismiss: () => void }
}

interface RazorpayCheckout {
  open(): void
  on(event: string, handler: (response: { error?: { description?: string } }) => void): void
}

interface ResourceError {
  messages?: string[]
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayCheckoutOptions) => RazorpayCheckout
    csrf_token?: string
  }
}

// ─── API layer ───────────────────────────────────────────────────────────────

const API_BASE = 'event_management.event_management.doctype.event_registration.api'

async function callApi<T>(method: string, values: Record<string, string>): Promise<T> {
  const csrfToken = window.csrf_token
  if (!csrfToken) {
    throw new Error('Your session token is missing. Refresh the page and try again.')
  }

  const response = await fetch(`/api/method/${API_BASE}.${method}`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
      'X-Frappe-CSRF-Token': csrfToken,
    },
    body: new URLSearchParams(values),
  })

  const data = (await response.json()) as {
    message?: T | string
    exception?: string
    _server_messages?: string
  }

  if (!response.ok || data.exception) {
    throw new Error(extractErrorMessage(data))
  }
  return data.message as T
}

function extractErrorMessage(data: {
  message?: unknown
  _server_messages?: string
}): string {
  if (data._server_messages) {
    try {
      const messages = JSON.parse(data._server_messages) as string[]
      return messages
        .map((item) => {
          try {
            return (JSON.parse(item) as { message?: string }).message || item
          } catch {
            return item
          }
        })
        .join('\n')
    } catch {
      /* fall through */
    }
  }
  return typeof data.message === 'string'
    ? data.message
    : 'The payment request could not be completed.'
}

// ─── Razorpay loader ─────────────────────────────────────────────────────────

const RAZORPAY_SRC = 'https://checkout.razorpay.com/v1/checkout.js'

function loadRazorpayCheckout(): Promise<void> {
  if (window.Razorpay) return Promise.resolve()
  return new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = RAZORPAY_SRC
    script.onload = () => resolve()
    script.onerror = () =>
      reject(new Error('Could not load Razorpay Checkout. Check your connection and try again.'))
    document.head.appendChild(script)
  })
}

// ─── State ───────────────────────────────────────────────────────────────────

const route = useRoute()
const router = useRouter()
const registrationNames = String(
  Array.isArray(route.query.registration_names)
    ? route.query.registration_names[0] || ''
    : route.query.registration_names || ''
).split(',').filter(Boolean)

const isPaying = ref(false)
const paymentError = ref('')
const paymentSuccess = ref(false)

// ─── Resource ────────────────────────────────────────────────────────────────

const group = createResource({
  url: `${API_BASE}.get_ticket_group_details`,
  params: { registration_names: JSON.stringify(registrationNames) },
  auto: true,
})

// ─── Derived state ───────────────────────────────────────────────────────────

const data = computed(() => group.data as TicketGroup | null)
const isPaid = computed(() => data.value?.payment_status === 'Paid')
const needsPayment = computed(
  () => !!data.value && !isPaid.value && data.value.total_amount > 0
)
const ticketsWithQr = computed(
  () => data.value?.tickets.filter((t) => t.has_qr_code) ?? []
)
const ticketsNotConfirmed = computed(
  () => data.value?.tickets.filter((t) => !['Confirmed', 'Checked In'].includes(t.registration_status)) ?? []
)
const bookingError = computed(() => {
  const error = group.error as ResourceError | null
  return (
    error?.messages?.join('\n') ||
    'The booking service could not load this booking. Please refresh or contact the event organizer.'
  )
})

// ─── UI actions ──────────────────────────────────────────────────────────────

function openTicket(ticket: TicketGroupItem) {
  if (!ticket.has_qr_code) return
  router.push(`/ticket/${encodeURIComponent(ticket.name)}`)
}

// ─── Payment flow ────────────────────────────────────────────────────────────

async function verifyPayment(response: RazorpayPaymentResponse) {
  try {
    await callApi('verify_ticket_payment', {
      registration_names: JSON.stringify(registrationNames),
      razorpay_order_id: response.razorpay_order_id,
      razorpay_payment_id: response.razorpay_payment_id,
      razorpay_signature: response.razorpay_signature,
    })
    paymentSuccess.value = true
    paymentError.value = ''
    await group.reload()
  } catch (error) {
    paymentError.value =
      error instanceof Error
        ? error.message
        : 'Payment verification could not be completed. Refresh the booking status before trying again.'
  }
}

async function payForBooking() {
  if (isPaying.value || !data.value || data.value.payment_status === 'Paid') return

  const booking = data.value
  isPaying.value = true
  paymentError.value = ''
  paymentSuccess.value = false

  try {
    const order = await callApi<RazorpayOrder>('create_ticket_payment_order', {
      registration_names: JSON.stringify(registrationNames),
    })
    await loadRazorpayCheckout()

    if (!window.Razorpay) {
      throw new Error('Razorpay Checkout did not initialize. Please try again.')
    }

    const checkout = new window.Razorpay({
      key: order.key_id,
      amount: order.amount,
      currency: order.currency,
      name: 'Event Management',
      description: `Tickets for ${order.event || booking.event}`,
      order_id: order.order_id,
      prefill: order.prefill,
      theme: { color: '#2563EB' },
      handler: (response) => void verifyPayment(response),
    })

    checkout.on('payment.failed', (response) => {
      paymentError.value =
        response.error?.description || 'Payment was not completed. You can try again.'
    })
    checkout.open()
  } catch (error) {
    paymentError.value =
      error instanceof Error
        ? error.message
        : 'Could not start Razorpay Checkout. Please try again.'
  } finally {
    isPaying.value = false
  }
}

// ─── Formatting helpers ──────────────────────────────────────────────────────

function formatPrice(price: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}

function registrationTheme(status: string) {
  if (status === 'Cancelled') return 'red'
  if (['Confirmed', 'Checked In'].includes(status)) return 'green'
  return 'amber'
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-8">
    <PageHeader>
      <PageHeaderTitle title="Booking confirmation" />
      <div class="flex items-center gap-2">
        <Button
          label="My registrations"
          icon-left="lucide-ticket"
          variant="ghost"
          theme="gray"
          class="hidden sm:inline-flex"
          @click="router.push('/my-registrations')"
        />
        <Button
          label="Browse events"
          icon-left="lucide-arrow-left"
          variant="outline"
          theme="gray"
          @click="router.push('/events')"
        />
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-[1100px] space-y-6 px-3 pb-10 pt-5 sm:px-5">
      <div
        v-if="group.loading && !data"
        role="status"
        aria-busy="true"
        class="flex flex-col items-center justify-center gap-3 rounded-6 border border-outline-gray-1 bg-surface-base py-16"
      >
        <Spinner class="size-5" />
        <p class="text-sm-medium text-ink-gray-8">Getting your booking ready…</p>
        <p class="text-sm text-ink-gray-5">Loading booking details</p>
      </div>

      <Alert v-else-if="group.error" title="Unable to load booking details" theme="red">
        <template #description>
          <p class="whitespace-pre-line">{{ bookingError }}</p>
        </template>
        <template #actions>
          <Button
            label="Try again"
            icon-left="lucide-refresh-cw"
            size="sm"
            variant="outline"
            @click="group.reload()"
          />
        </template>
      </Alert>

      <section
        v-else-if="!data"
        class="flex flex-col items-center rounded-6 border border-dashed border-outline-gray-3 bg-surface-base px-6 py-16 text-center"
      >
        <span class="mb-4 flex size-12 items-center justify-center rounded-5 bg-surface-gray-2 text-ink-gray-6">
          <Icon icon="lucide-file-question" class="size-6" />
        </span>
        <h2 class="text-lg-semibold text-ink-gray-9">Booking not found</h2>
        <p class="mt-1 max-w-sm text-p-sm text-ink-gray-6">
          This booking may have expired or is no longer available.
        </p>
      </section>

      <template v-else>
        <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 sm:p-6">
          <div class="flex items-start gap-4">
            <span
              class="flex size-12 shrink-0 items-center justify-center rounded-5"
              :class="isPaid ? 'bg-surface-green-3 text-ink-green-3' : 'bg-surface-blue-2 text-ink-blue-3'"
            >
              <Icon :icon="isPaid ? 'lucide-check' : 'lucide-clock-3'" class="size-6" />
            </span>
            <div class="min-w-0">
              <Badge
                :label="isPaid ? 'Booking confirmed' : 'Payment pending'"
                :theme="isPaid ? 'green' : 'amber'"
                variant="subtle"
                size="sm"
              />
              <h1 class="mt-2 text-2xl-semibold text-ink-gray-9">
                {{ isPaid ? "You're on the list!" : 'Almost there' }}
              </h1>
              <p class="mt-2 max-w-xl text-p-sm text-ink-gray-6">
                <template v-if="isPaid">
                  Your tickets for <span class="text-ink-gray-8">{{ data.event }}</span> are ready.
                  Show the QR code at the entrance.
                </template>
                <template v-else>
                  Complete payment for <span class="text-ink-gray-8">{{ data.event }}</span>
                  to confirm your tickets.
                </template>
              </p>
            </div>
          </div>
        </section>

        <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
          <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div class="flex items-center justify-between gap-4">
              <div>
                <h2 class="text-lg-semibold text-ink-gray-9">Tickets &amp; attendees</h2>
                <p class="mt-1 text-sm text-ink-gray-5">
                  {{ ticketsWithQr.length }} of {{ data.tickets.length }} ready to use
                </p>
              </div>
              <Button
                label="Refresh"
                icon-left="lucide-refresh-cw"
                variant="outline"
                theme="gray"
                size="sm"
                :loading="group.loading"
                :disabled="group.loading"
                @click="group.reload()"
              />
            </div>

            <List :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
              <ListRows :items="data.tickets" v-slot="{ item: ticket, index }">
                <ListRow :value="ticket.name">
                  <ListCell>
                    <div class="min-w-0 space-y-2 py-3">
                      <div class="flex items-center gap-2.5">
                        <span class="flex size-8 shrink-0 items-center justify-center rounded-full bg-surface-gray-2 text-sm-medium text-ink-gray-8">
                          {{ ticket.attendee_name.charAt(0).toUpperCase() }}
                        </span>
                        <h3 class="truncate text-sm-medium text-ink-gray-9">
                          {{ ticket.attendee_name }}
                        </h3>
                        <Badge :label="String(index + 1)" theme="gray" variant="subtle" size="sm" />
                      </div>
                      <p class="text-sm text-ink-gray-6">
                        {{ ticket.ticket_type }} · {{ formatPrice(ticket.ticket_price) }}
                      </p>
                      <div class="flex flex-wrap gap-2">
                        <Badge
                          :label="ticket.registration_status"
                          :theme="registrationTheme(ticket.registration_status)"
                          variant="subtle"
                          size="sm"
                        />
                        <Badge
                          :label="ticket.payment_status"
                          :theme="ticket.payment_status === 'Paid' ? 'green' : 'amber'"
                          variant="subtle"
                          size="sm"
                        />
                      </div>
                    </div>
                  </ListCell>
                  <ListCell class="justify-end py-3">
                    <Badge
                      v-if="!ticket.has_qr_code"
                      :label="isPaid ? 'QR code pending' : 'Available after payment'"
                      theme="gray"
                      variant="subtle"
                      size="sm"
                    />
                    <Button
                      v-else
                      label="View ticket"
                      icon-left="lucide-qr-code"
                      variant="solid"
                      theme="gray"
                      size="sm"
                      @click="openTicket(ticket)"
                    />
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>

            <Alert
              v-if="isPaid && ticketsWithQr.length < data.total_tickets"
              title="Some QR codes are not available yet"
              description="Refresh the booking status to retry."
              theme="amber"
            />
            <Alert
              v-else-if="isPaid && ticketsNotConfirmed.length"
              title="Some registrations are not confirmed"
              description="Cancelled registrations cannot be used for entry."
              theme="amber"
            />
          </section>

          <aside class="min-w-0 space-y-6 lg:sticky lg:top-24 lg:self-start">
            <section
              v-if="needsPayment"
              class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5"
            >
              <div>
                <p class="text-sm text-ink-gray-5">Amount due</p>
                <p class="mt-1 text-2xl-semibold text-ink-gray-9">
                  {{ formatPrice(data.total_amount) }}
                </p>
              </div>
              <p class="text-p-sm text-ink-gray-6">
                Your entry QR codes are issued once Razorpay verifies your payment.
              </p>
              <Alert v-if="paymentError" title="Payment needs attention" theme="red">
                <template #description>
                  <p class="whitespace-pre-line">{{ paymentError }}</p>
                </template>
              </Alert>
              <Alert v-else-if="paymentSuccess" title="Payment received" theme="green">
                <template #description>
                  <p>Refreshing your confirmed ticket details…</p>
                </template>
              </Alert>
              <Button
                class="w-full"
                :label="`Pay ${formatPrice(data.total_amount)}`"
                :icon-left="isPaying ? undefined : 'lucide-lock'"
                variant="solid"
                theme="gray"
                size="lg"
                :loading="isPaying"
                :disabled="isPaying || group.loading"
                @click="payForBooking"
              />
            </section>

            <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
              <h2 class="text-lg-semibold text-ink-gray-9">Booking summary</h2>
              <List :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
                <ListRows
                  :items="[
                    { name: 'event', label: 'Event', value: data.event, icon: 'lucide-calendar-days' },
                    { name: 'ticket', label: 'Ticket type', value: data.ticket_type, icon: 'lucide-ticket' },
                    { name: 'attendees', label: 'Attendees', value: String(data.total_tickets), icon: 'lucide-users-round' },
                    { name: 'payment', label: 'Payment', value: data.payment_status, icon: 'lucide-credit-card' },
                    { name: 'total', label: 'Total', value: formatPrice(data.total_amount), icon: 'lucide-credit-card' }
                  ]"
                  v-slot="{ item: line }"
                >
                  <ListRow :value="line.name">
                    <ListCell class="gap-2 py-2">
                      <Icon :icon="line.icon" class="size-4 shrink-0 text-ink-gray-5" />
                      <span class="text-sm text-ink-gray-6">{{ line.label }}</span>
                    </ListCell>
                    <ListCell class="justify-end py-2">
                      <Badge
                        v-if="line.name === 'payment'"
                        :label="data.payment_status"
                        :theme="isPaid ? 'green' : 'amber'"
                        variant="subtle"
                        size="sm"
                      />
                      <span v-else class="text-sm-medium text-ink-gray-9">{{ line.value }}</span>
                    </ListCell>
                  </ListRow>
                </ListRows>
              </List>
            </section>

            <section class="space-y-3 rounded-6 border border-outline-gray-1 bg-surface-base p-4">
              <div class="flex items-start gap-3">
                <Icon icon="lucide-qr-code" class="mt-0.5 size-4 shrink-0 text-ink-gray-5" />
                <p class="text-p-sm text-ink-gray-6">Show each attendee's QR code at the entrance.</p>
              </div>
              <div class="flex items-start gap-3">
                <Icon icon="lucide-shield-check" class="mt-0.5 size-4 shrink-0 text-ink-gray-5" />
                <p class="text-p-sm text-ink-gray-6">Keep your booking reference handy for support.</p>
              </div>
            </section>
          </aside>
        </div>
      </template>
    </main>
  </div>
</template>