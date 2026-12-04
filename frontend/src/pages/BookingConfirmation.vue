<script setup lang="ts">
import { Alert, Badge, Icon, Spinner, createResource } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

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
  booking_reference: string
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
const bookingReference = String(route.params.reference)

const isPaying = ref(false)
const paymentError = ref('')
const paymentSuccess = ref(false)
const copied = ref(false)

// ─── Resource ────────────────────────────────────────────────────────────────

const group = createResource({
  url: `${API_BASE}.get_ticket_group_details`,
  params: { booking_reference: bookingReference },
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

async function copyReference() {
  try {
    await navigator.clipboard.writeText(data.value?.booking_reference || bookingReference)
    copied.value = true
    setTimeout(() => (copied.value = false), 1500)
  } catch {
    copied.value = false
  }
}

function openTicket(ticket: TicketGroupItem) {
  if (!ticket.has_qr_code) return
  router.push(`/ticket/${encodeURIComponent(ticket.name)}`)
}

// ─── Payment flow ────────────────────────────────────────────────────────────

async function verifyPayment(response: RazorpayPaymentResponse) {
  try {
    await callApi('verify_ticket_payment', {
      booking_reference: bookingReference,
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
      booking_reference: bookingReference,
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
  <div class="flex min-h-screen flex-col bg-[#F7F8FA]">
    <!-- Header -->
    <header class="sticky top-0 z-20 border-b border-[#E5E7EB] bg-white">
      <div class="mx-auto flex h-16 w-full max-w-6xl items-center justify-between px-4 sm:px-6">
        <button class="flex items-center gap-3" @click="router.push('/')">
          <span
            class="flex h-9 w-9 items-center justify-center rounded-[10px] bg-[#2563EB] shadow-sm"
          >
            <Icon icon="lucide-calendar-days" class="h-[18px] w-[18px] text-white" />
          </span>
          <div class="text-left leading-tight">
            <p class="text-[15px] font-semibold text-[#111827]">Event Management</p>
            <p class="text-xs text-[#6B7280]">Attendee portal</p>
          </div>
        </button>

        <div class="flex items-center gap-2">
          <button
            class="hidden h-9 items-center gap-1.5 rounded-[8px] border border-[#E5E7EB] bg-white px-3 text-sm font-medium text-[#374151] transition-colors hover:bg-[#F9FAFB] sm:inline-flex"
            @click="router.push('/my-registrations')"
          >
            <Icon icon="lucide-ticket" class="h-4 w-4" />
            My registrations
          </button>
          <button
            class="inline-flex h-9 items-center gap-1.5 rounded-[8px] border border-[#E5E7EB] bg-white px-3 text-sm font-medium text-[#374151] transition-colors hover:bg-[#F9FAFB]"
            @click="router.push('/events')"
          >
            <Icon icon="lucide-arrow-left" class="h-4 w-4" />
            Browse events
          </button>
        </div>
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-8 sm:px-6">
      <!-- Loading -->
      <section
        v-if="group.loading && !data"
        role="status"
        aria-busy="true"
        class="flex flex-col items-center justify-center gap-4 rounded-[14px] border border-[#E5E7EB] bg-white py-20"
      >
        <Spinner class="h-6 w-6" />
        <div class="text-center">
          <p class="text-base font-semibold text-[#111827]">Getting your booking ready...</p>
          <p class="mt-1 text-sm text-[#6B7280]">Loading booking details</p>
        </div>
      </section>

      <!-- Error -->
      <Alert v-else-if="group.error" title="Unable to load booking details" theme="red">
        <template #description>
          <p class="whitespace-pre-line">{{ bookingError }}</p>
        </template>
        <template #actions>
          <button
            class="inline-flex h-8 items-center gap-1.5 rounded-[7px] border border-[#E5E7EB] bg-white px-3 text-sm font-medium text-[#374151] hover:bg-[#F9FAFB]"
            @click="group.reload()"
          >
            <Icon icon="lucide-refresh-cw" class="h-3.5 w-3.5" />
            Try again
          </button>
        </template>
      </Alert>

      <!-- Not found -->
      <section
        v-else-if="!data"
        class="flex flex-col items-center rounded-[14px] border border-dashed border-[#D1D5DB] bg-white px-6 py-16 text-center"
      >
        <span class="mb-4 flex h-12 w-12 items-center justify-center rounded-[12px] bg-[#F1F5F9]">
          <Icon icon="lucide-file-question" class="h-6 w-6 text-[#2563EB]" />
        </span>
        <h3 class="text-base font-semibold text-[#111827]">Booking not found</h3>
        <p class="mt-1 max-w-sm text-sm text-[#6B7280]">
          This booking may have expired or is no longer available.
        </p>
      </section>

      <template v-else>
        <!-- Hero -->
        <section class="overflow-hidden rounded-[16px] bg-[#0F172A] text-white">
          <div class="flex flex-col gap-6 p-6 sm:p-8 md:flex-row md:items-center md:justify-between">
            <div class="flex items-start gap-5">
              <span
                class="flex h-14 w-14 shrink-0 items-center justify-center rounded-full"
                :class="isPaid ? 'bg-[#16A34A]' : 'bg-[#2563EB]'"
              >
                <Icon
                  :icon="isPaid ? 'lucide-check' : 'lucide-clock-3'"
                  class="h-7 w-7 text-white"
                />
              </span>
              <div class="min-w-0">
                <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#94A3B8]">
                  {{ isPaid ? 'Booking confirmed' : 'Payment pending' }}
                </p>
                <h1 class="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">
                  {{ isPaid ? "You're on the list!" : 'Almost there' }}
                </h1>
                <p class="mt-2 max-w-xl text-sm leading-6 text-[#94A3B8]">
                  <template v-if="isPaid">
                    Your tickets for <span class="font-medium text-white">{{ data.event }}</span>
                    are ready. Show the QR code at the entrance.
                  </template>
                  <template v-else>
                    Complete payment for <span class="font-medium text-white">{{ data.event }}</span>
                    to confirm your tickets.
                  </template>
                </p>
              </div>
            </div>

            <div class="rounded-[12px] border border-[#1E293B] bg-[#111C33] p-4 md:min-w-[240px]">
              <p class="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#64748B]">
                Booking reference
              </p>
              <div class="mt-1.5 flex items-center justify-between gap-3">
                <p class="truncate font-mono text-base font-semibold text-white">
                  {{ data.booking_reference }}
                </p>
                <button
                  class="inline-flex h-7 items-center gap-1 rounded-[6px] border border-[#334155] px-2 text-xs font-medium text-[#CBD5E1] transition-colors hover:bg-[#1E293B] hover:text-white"
                  @click="copyReference"
                >
                  <Icon
                    :icon="copied ? 'lucide-check' : 'lucide-copy'"
                    class="h-3.5 w-3.5"
                  />
                  {{ copied ? 'Copied' : 'Copy' }}
                </button>
              </div>
            </div>
          </div>
        </section>

        <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
          <!-- Tickets -->
          <section class="min-w-0 rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
            <div class="flex items-center justify-between gap-4 border-b border-[#F1F5F9] px-6 py-4">
              <div>
                <h2 class="text-base font-semibold text-[#111827]">Tickets &amp; attendees</h2>
                <p class="text-xs text-[#6B7280]">
                  {{ ticketsWithQr.length }} of {{ data.tickets.length }} ready to use
                </p>
              </div>
              <button
                class="inline-flex h-8 items-center gap-1.5 rounded-[7px] border border-[#E5E7EB] bg-white px-3 text-sm font-medium text-[#374151] transition-colors hover:bg-[#F9FAFB] disabled:opacity-50"
                :disabled="group.loading"
                @click="group.reload()"
              >
                <Spinner v-if="group.loading" class="h-3.5 w-3.5" />
                <Icon v-else icon="lucide-refresh-cw" class="h-3.5 w-3.5" />
                Refresh
              </button>
            </div>

            <div class="space-y-3 p-6">
              <article
                v-for="(ticket, index) in data.tickets"
                :key="ticket.name"
                class="flex overflow-hidden rounded-[12px] border border-[#E5E7EB] bg-white transition-colors hover:border-[#CBD5E1]"
              >
                <!-- Stub -->
                <div
                  class="flex w-16 shrink-0 flex-col items-center justify-center border-r border-dashed border-[#E5E7EB] bg-[#F8FAFC]"
                >
                  <span class="text-[10px] font-semibold uppercase tracking-wider text-[#94A3B8]">
                    No.
                  </span>
                  <span class="text-xl font-bold text-[#2563EB]">{{ index + 1 }}</span>
                </div>

                <div class="flex min-w-0 flex-1 flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div class="min-w-0 space-y-1.5">
                    <div class="flex items-center gap-2.5">
                      <span
                        class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#EFF6FF] text-sm font-semibold text-[#2563EB]"
                      >
                        {{ ticket.attendee_name.charAt(0).toUpperCase() }}
                      </span>
                      <h3 class="truncate text-sm font-semibold text-[#111827]">
                        {{ ticket.attendee_name }}
                      </h3>
                    </div>
                    <p class="text-xs text-[#6B7280]">
                      {{ ticket.ticket_type }}
                      <span class="mx-1 text-[#CBD5E1]">·</span>
                      {{ formatPrice(ticket.ticket_price) }}
                    </p>
                    <div class="flex flex-wrap gap-1.5">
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

                  <div class="shrink-0">
                    <div
                      v-if="!ticket.has_qr_code"
                      class="inline-flex items-center gap-2 rounded-[8px] bg-[#F8FAFC] px-3 py-2 text-xs font-medium text-[#6B7280]"
                    >
                      <Icon icon="lucide-clock-3" class="h-3.5 w-3.5" />
                      {{ isPaid ? 'QR code pending' : 'Available after payment' }}
                    </div>
                    <button
                      v-else
                      class="inline-flex h-9 items-center gap-1.5 rounded-[8px] bg-[#2563EB] px-4 text-sm font-medium text-white transition-colors hover:bg-[#1D4ED8]"
                      @click="openTicket(ticket)"
                    >
                      <Icon icon="lucide-qr-code" class="h-4 w-4 text-white" />
                      View ticket
                    </button>
                  </div>
                </div>
              </article>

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
            </div>
          </section>

          <!-- Sidebar -->
          <aside class="min-w-0 space-y-6 lg:sticky lg:top-24 lg:self-start">
            <!-- Payment -->
            <section
              v-if="needsPayment"
              class="overflow-hidden rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm"
            >
              <div class="bg-[#0F172A] px-6 py-5 text-white">
                <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#94A3B8]">
                  Amount due
                </p>
                <p class="mt-1 text-3xl font-bold tracking-tight">
                  {{ formatPrice(data.total_amount) }}
                </p>
              </div>
              <div class="space-y-4 p-6">
                <p class="text-sm text-[#6B7280]">
                  Your entry QR codes are issued once Razorpay verifies your payment.
                </p>
                <Alert v-if="paymentError" title="Payment needs attention" theme="red">
                  <template #description>
                    <p class="whitespace-pre-line">{{ paymentError }}</p>
                  </template>
                </Alert>
                <Alert v-else-if="paymentSuccess" title="Payment received" theme="green">
                  <template #description>
                    <p>Refreshing your confirmed ticket details...</p>
                  </template>
                </Alert>
                <button
                  class="flex h-12 w-full items-center justify-center gap-2 rounded-[10px] bg-[#2563EB] text-[15px] font-semibold text-white transition-colors hover:bg-[#1D4ED8] disabled:cursor-not-allowed disabled:bg-[#CBD5E1]"
                  :disabled="isPaying || group.loading"
                  @click="payForBooking"
                >
                  <Spinner v-if="isPaying" class="h-4 w-4 text-white" />
                  <Icon v-else icon="lucide-lock" class="h-4 w-4 text-white" />
                  Pay {{ formatPrice(data.total_amount) }}
                </button>
              </div>
            </section>

            <!-- Summary -->
            <section class="rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
              <div class="border-b border-[#F1F5F9] px-6 py-4">
                <h2 class="text-base font-semibold text-[#111827]">Booking summary</h2>
              </div>
              <dl class="divide-y divide-[#F1F5F9] px-6 text-sm">
                <div class="flex items-center justify-between gap-4 py-3.5">
                  <dt class="flex items-center gap-2 text-[#6B7280]">
                    <Icon icon="lucide-calendar-days" class="h-4 w-4 text-[#2563EB]" />
                    Event
                  </dt>
                  <dd class="truncate text-right font-medium text-[#111827]">{{ data.event }}</dd>
                </div>
                <div class="flex items-center justify-between gap-4 py-3.5">
                  <dt class="flex items-center gap-2 text-[#6B7280]">
                    <Icon icon="lucide-ticket" class="h-4 w-4 text-[#2563EB]" />
                    Ticket type
                  </dt>
                  <dd class="truncate text-right font-medium text-[#111827]">{{ data.ticket_type }}</dd>
                </div>
                <div class="flex items-center justify-between gap-4 py-3.5">
                  <dt class="flex items-center gap-2 text-[#6B7280]">
                    <Icon icon="lucide-users-round" class="h-4 w-4 text-[#2563EB]" />
                    Attendees
                  </dt>
                  <dd class="font-medium text-[#111827]">{{ data.total_tickets }}</dd>
                </div>
                <div class="flex items-center justify-between gap-4 py-3.5">
                  <dt class="flex items-center gap-2 text-[#6B7280]">
                    <Icon icon="lucide-credit-card" class="h-4 w-4 text-[#2563EB]" />
                    Payment
                  </dt>
                  <dd>
                    <Badge
                      :label="data.payment_status"
                      :theme="isPaid ? 'green' : 'amber'"
                      variant="subtle"
                      size="sm"
                    />
                  </dd>
                </div>
                <div class="flex items-center justify-between gap-4 py-4">
                  <dt class="font-semibold text-[#111827]">Total</dt>
                  <dd class="text-lg font-bold text-[#111827]">{{ formatPrice(data.total_amount) }}</dd>
                </div>
              </dl>
            </section>

            <!-- Help -->
            <section class="rounded-[14px] border border-[#E5E7EB] bg-white p-5 shadow-sm">
              <div class="space-y-3 text-sm">
                <div class="flex items-start gap-3">
                  <Icon icon="lucide-qr-code" class="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
                  <p class="text-[#6B7280]">Show each attendee's QR code at the entrance.</p>
                </div>
                <div class="flex items-start gap-3">
                  <Icon icon="lucide-shield-check" class="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
                  <p class="text-[#6B7280]">Keep your booking reference handy for support.</p>
                </div>
              </div>
            </section>
          </aside>
        </div>
      </template>
    </main>

    <footer class="border-t border-[#E5E7EB] bg-white">
      <div
        class="mx-auto flex max-w-6xl flex-col items-center justify-between gap-2 px-4 py-5 text-sm text-[#6B7280] sm:flex-row sm:px-6"
      >
        <div class="flex items-center gap-2">
          <span class="flex h-6 w-6 items-center justify-center rounded-[6px] bg-[#2563EB]">
            <Icon icon="lucide-calendar-days" class="h-3.5 w-3.5 text-white" />
          </span>
          <span class="font-medium text-[#374151]">Event Management</span>
        </div>
        <span>Find your next experience.</span>
      </div>
    </footer>
  </div>
</template>