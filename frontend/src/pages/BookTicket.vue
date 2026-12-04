<script setup lang="ts">
import { Alert, Badge, Icon, Spinner, TextInput, createResource } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const eventName = String(route.params.name)
const selectedTicket = ref('')
const ticketQuantity = ref(1)
const errorMessage = ref('')
const attendeeProfileReady = ref(false)
const purchaserName = ref('')
const purchaserEmail = ref('')
const purchaserPhone = ref('')

interface BookingAttendee {
  attendee_name: string
  attendee_email: string
  attendee_phone: string
  addons: Record<string, number>
}

interface Event {
  event_title: string
  cover_image?: string
}

interface Ticket {
  name: string
  ticket_name: string
  ticket_price: number
  available_tickets: number
}

interface Addon {
  name: string
  addon_name: string
  addon_price: number
  available_stock: number
}

interface AttendeeProfile {
  attendee_name: string
  attendee_email: string
  attendee_phone: string
}

interface RazorpayPaymentResponse {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

interface RazorpayCheckoutOptions {
  key: string
  amount: number
  currency: string
  name: string
  description: string
  order_id: string
  prefill: {
    name: string
    email: string
    contact: string
  }
  theme: { color: string }
  handler: (response: RazorpayPaymentResponse) => void
  modal?: { ondismiss: () => void }
}

interface RazorpayCheckout {
  open(): void
  on(event: string, handler: (response: { error?: { description?: string } }) => void): void
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayCheckoutOptions) => RazorpayCheckout
    csrf_token?: string
  }
}

interface RazorpayOrder {
  order_id: string
  key_id: string
  amount: number
  currency: string
  event: string
  prefill: {
    name: string
    email: string
    contact: string
  }
}

const event = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_published_event',
  params: { name: eventName },
  auto: true
})

const bookingOptions = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_public_event_booking_options',
  params: {
    name: eventName
  },
  auto: true
})

const eventData = computed(() => event.data as Event | null)
const ticketList = computed(() => (bookingOptions.data?.tickets || []) as Ticket[])
const addonList = computed(() => (bookingOptions.data?.addons || []) as Addon[])
const hasAvailableTicket = computed(() =>
  ticketList.value.some(ticket => ticket.available_tickets > 0)
)
const selectedTicketData = computed(() =>
  ticketList.value.find(item => item.name === selectedTicket.value) || null
)

function createAttendee(index: number): BookingAttendee {
  return {
    attendee_name: index === 0 ? purchaserName.value : '',
    attendee_email: index === 0 ? purchaserEmail.value : '',
    attendee_phone: index === 0 ? purchaserPhone.value : '',
    addons: {}
  }
}

const attendees = ref<BookingAttendee[]>([createAttendee(0)])
function clearAttendeeProfile() {
  attendeeProfileReady.value = false
  purchaserName.value = ''
  purchaserEmail.value = ''
  purchaserPhone.value = ''
  Object.assign(attendees.value[0], {
    attendee_name: '',
    attendee_email: '',
    attendee_phone: ''
  })
}

const attendeeProfile = createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_current_user_attendee',
  onSuccess(profile: AttendeeProfile) {
    attendeeProfileReady.value = true
    purchaserName.value = profile.attendee_name
    purchaserEmail.value = profile.attendee_email
    purchaserPhone.value = profile.attendee_phone || ''
    Object.assign(attendees.value[0], {
      attendee_name: purchaserName.value,
      attendee_email: purchaserEmail.value,
      attendee_phone: purchaserPhone.value
    })
  },
  onError(error: { messages?: string[] }) {
    clearAttendeeProfile()
    errorMessage.value =
      error.messages?.join('\n') || 'Could not load your Frappe attendee profile.'
  }
})

let lastSessionUser = ''
const sessionUser = createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_session_user',
  method: 'GET',
  auto: true,
  onSuccess(user: string) {
    if (user === 'Guest') {
      clearAttendeeProfile()
      if (lastSessionUser !== 'Guest') {
        router.replace({
          path: '/register',
          query: { returnTo: route.fullPath }
        })
      }
      lastSessionUser = user
      return
    }

    if (user !== lastSessionUser) {
      lastSessionUser = user
      clearAttendeeProfile()
      errorMessage.value = ''
      attendeeProfile.fetch()
    }
  },
  onError(error: { messages?: string[] }) {
    clearAttendeeProfile()
    errorMessage.value =
      error.messages?.join('\n') || 'Could not check your Frappe login. Please try again.'
  }
})

function refreshSession() {
  if (document.visibilityState === 'visible') {
    sessionUser.fetch()
  }
}

onMounted(() => {
  window.addEventListener('focus', refreshSession)
  document.addEventListener('visibilitychange', refreshSession)
})

onBeforeUnmount(() => {
  window.removeEventListener('focus', refreshSession)
  document.removeEventListener('visibilitychange', refreshSession)
})

const totalAmount = computed(() => {
  const ticketTotal = Number(selectedTicketData.value?.ticket_price || 0)
    * attendees.value.length
  const addonTotal = attendees.value.reduce((total, attendee) =>
    total + addonList.value.reduce((attendeeTotal, addon) =>
      attendeeTotal
        + Number(attendee.addons[addon.name] || 0) * Number(addon.addon_price || 0),
    0),
  0)
  return ticketTotal + addonTotal
})

const selectedAddonLines = computed(() =>
  attendees.value.flatMap((attendee, index) =>
    addonList.value
      .filter(addon => attendee.addons[addon.name])
      .map(addon => ({
        key: `${index}-${addon.name}`,
        label: `Ticket ${index + 1} · ${addon.addon_name}`,
        quantity: Number(attendee.addons[addon.name] || 0),
        amount: Number(attendee.addons[addon.name] || 0) * Number(addon.addon_price || 0)
      }))
  )
)

const isStartingPayment = ref(false)
const createdBookingReference = ref('')

// UI-only helpers for the progress stepper
const attendeesComplete = computed(() =>
  attendees.value.every(a => a.attendee_name.trim() && a.attendee_email.trim())
)
const steps = computed(() => [
  { label: 'Ticket', done: Boolean(selectedTicket.value) },
  { label: 'Attendees', done: Boolean(selectedTicket.value) && attendeesComplete.value },
  { label: 'Add-ons', done: selectedAddonLines.value.length > 0 },
  { label: 'Payment', done: Boolean(createdBookingReference.value) }
])

async function callPaymentApi<T>(method: string, values: Record<string, string>) {
  const csrfToken = window.csrf_token
  if (!csrfToken) {
    throw new Error('Your session token is missing. Refresh the page and try again.')
  }

  const response = await fetch(`/api/method/${method}`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
      'X-Frappe-CSRF-Token': csrfToken
    },
    body: new URLSearchParams(values)
  })

  const data = await response.json() as {
    message?: T | string
    exception?: string
    _server_messages?: string
  }
  if (!response.ok || data.exception) {
    let message = typeof data.message === 'string' ? data.message : ''
    if (data._server_messages) {
      try {
        const messages = JSON.parse(data._server_messages) as string[]
        message = messages.map((item) => {
          try {
            const parsed = JSON.parse(item) as { message?: string }
            return parsed.message || item
          } catch {
            return item
          }
        }).join('\n')
      } catch {
        message = ''
      }
    }
    throw new Error(message || 'The payment request could not be completed.')
  }
  return data.message as T
}

function loadRazorpayCheckout() {
  if (window.Razorpay) return Promise.resolve()

  return new Promise<void>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = 'https://checkout.razorpay.com/v1/checkout.js'
    script.onload = () => resolve()
    script.onerror = () => reject(new Error('Could not load Razorpay Checkout. Check your connection and try again.'))
    document.head.appendChild(script)
  })
}

function showBookingConfirmation(bookingReference: string) {
  void router.push(`/booking/${encodeURIComponent(bookingReference)}`)
}

async function verifyPayment(bookingReference: string, response: RazorpayPaymentResponse) {
  try {
    await callPaymentApi(
      'event_management.event_management.doctype.event_registration.api.verify_ticket_payment',
      {
        booking_reference: bookingReference,
        razorpay_order_id: response.razorpay_order_id,
        razorpay_payment_id: response.razorpay_payment_id,
        razorpay_signature: response.razorpay_signature
      }
    )
    isStartingPayment.value = false
    showBookingConfirmation(bookingReference)
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Payment verification could not be completed. Please retry from your booking page.'
    isStartingPayment.value = false
  }
}

async function startPayment(bookingReference: string) {
  isStartingPayment.value = true
  errorMessage.value = ''
  let checkoutOpened = false

  try {
    const order = await callPaymentApi<RazorpayOrder>(
      'event_management.event_management.doctype.event_registration.api.create_ticket_payment_order',
      { booking_reference: bookingReference }
    )
    await loadRazorpayCheckout()
    if (!window.Razorpay) {
      throw new Error('Razorpay Checkout did not initialize. Please try again.')
    }

    const checkout = new window.Razorpay({
      key: order.key_id,
      amount: order.amount,
      currency: order.currency,
      name: 'Event Management',
      description: `Tickets for ${order.event || eventData.value?.event_title || eventName}`,
      order_id: order.order_id,
      prefill: order.prefill,
      theme: { color: '#2563EB' },
      handler: (response) => {
        void verifyPayment(bookingReference, response)
      },
      modal: {
        ondismiss: () => {
          if (isStartingPayment.value) {
            errorMessage.value = 'Checkout was closed before payment completed. You can try again.'
            isStartingPayment.value = false
          }
        }
      }
    })
    checkout.on('payment.failed', (response) => {
      errorMessage.value = response.error?.description || 'Payment was not completed. You can try again.'
      isStartingPayment.value = false
    })
    checkout.open()
    checkoutOpened = true
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Could not start Razorpay Checkout. Please try again.'
  } finally {
    if (!checkoutOpened) isStartingPayment.value = false
  }
}

const registration = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.create_ticket_group',

  onSuccess(result: { booking_reference: string; total_amount: number }) {
    createdBookingReference.value = result.booking_reference
    if (Number(result.total_amount) > 0) {
      void startPayment(result.booking_reference)
      return
    }
    showBookingConfirmation(result.booking_reference)
  },

  onError(error: { messages?: string[] }) {
    errorMessage.value =
      error.messages?.join('\n') || 'Could not book this ticket. Please try again.'
  }
})

function setTicketQuantity(event: globalThis.Event) {
  const requested = Number((event.target as HTMLInputElement).value)
  const available = Math.min(20, Number(selectedTicketData.value?.available_tickets || 0))
  ticketQuantity.value = Math.max(1, Math.min(Math.floor(requested) || 1, available || 1))
  resizeAttendees()
}

function selectTicket(ticket: Ticket) {
  if (ticket.available_tickets > 0) {
    selectedTicket.value = ticket.name
  }
}

function resizeAttendees() {
  const quantity = Math.max(1, ticketQuantity.value)
  while (attendees.value.length < quantity) {
    attendees.value.push(createAttendee(attendees.value.length))
  }
  attendees.value.splice(quantity)
}

watch(selectedTicket, () => {
  ticketQuantity.value = 1
  attendees.value = [createAttendee(0)]
})

function addonRemaining(addonName: string, attendeeIndex: number) {
  const addon = addonList.value.find(item => item.name === addonName)
  const selectedByOthers = attendees.value.reduce((total, attendee, index) =>
    total + (index === attendeeIndex ? 0 : Number(attendee.addons[addonName] || 0)),
  0)
  return Math.max(0, Number(addon?.available_stock || 0) - selectedByOthers)
}

function toggleAddon(attendee: BookingAttendee, addonName: string, attendeeIndex: number, event: globalThis.Event) {
  const selected = (event.target as HTMLInputElement).checked

  if (selected) {
    if (addonRemaining(addonName, attendeeIndex) > 0) {
      attendee.addons[addonName] = 1
    }
  } else {
    delete attendee.addons[addonName]
  }
}

function setAddonQuantity(attendee: BookingAttendee, addonName: string, attendeeIndex: number, event: globalThis.Event) {
  const requested = Number((event.target as HTMLInputElement).value)
  const max = addonRemaining(addonName, attendeeIndex)
  attendee.addons[addonName] = Math.max(1, Math.min(Math.floor(requested) || 1, max))
}

function submitBooking() {
  errorMessage.value = ''

  if (createdBookingReference.value) {
    showBookingConfirmation(createdBookingReference.value)
    return
  }

  if (!attendeeProfileReady.value) {
    errorMessage.value = 'Your attendee profile is not ready yet. Please try again.'
    return
  }

  if (!selectedTicket.value) {
    errorMessage.value = 'Please select a ticket type.'
    return
  }

  for (const [index, attendee] of attendees.value.entries()) {
    if (!attendee.attendee_name.trim()) {
      errorMessage.value = `Please enter the name for Ticket ${index + 1}.`
      return
    }
    if (!attendee.attendee_email.trim()) {
      errorMessage.value = `Please enter the email address for Ticket ${index + 1}.`
      return
    }
  }

  registration.submit({
    event: eventName,
    ticket_type: selectedTicket.value,
    attendees: attendees.value.map(attendee => ({
      attendee_name: attendee.attendee_name,
      attendee_email: attendee.attendee_email,
      attendee_phone: attendee.attendee_phone,
      addons: Object.entries(attendee.addons).map(([addon, quantity]) => ({
        addon,
        quantity
      }))
    }))
  })
}

function formatPrice(price: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-[#F5F6F8]">
    <!-- Header -->
    <header class="sticky top-0 z-20 border-b border-[#E5E7EB] bg-white">
      <div class="mx-auto flex h-16 w-full max-w-6xl items-center justify-between px-4 sm:px-6">
        <button class="flex items-center gap-3" @click="router.push('/')">
          <span class="flex h-9 w-9 items-center justify-center rounded-[10px] bg-[#2563EB] shadow-sm">
            <Icon icon="lucide-calendar-days" class="h-[18px] w-[18px] text-white" />
          </span>
          <div class="text-left leading-tight">
            <p class="text-[15px] font-semibold text-[#111827]">Event Management</p>
            <p class="text-xs text-[#6B7280]">Attendee portal</p>
          </div>
        </button>

        <div class="flex items-center gap-3">
          <span
            class="hidden items-center gap-1.5 rounded-full border border-[#E5E7EB] bg-white px-3 py-1 text-xs font-semibold text-[#374151] sm:inline-flex"
          >
            <Icon icon="lucide-lock" class="h-3.5 w-3.5 text-[#2563EB]" />
            Secure checkout
          </span>
          <button
            class="inline-flex h-9 items-center gap-1.5 rounded-[8px] border border-[#E5E7EB] bg-white px-3 text-sm font-medium text-[#374151] transition-colors hover:bg-[#F9FAFB]"
            @click="router.push(`/event/${encodeURIComponent(eventName)}`)"
          >
            <Icon icon="lucide-arrow-left" class="h-4 w-4" />
            Back to event
          </button>
        </div>
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-8 sm:px-6">
      <!-- Event banner + stepper -->
      <section class="overflow-hidden rounded-[16px] bg-[#0F172A] text-white">
        <div class="flex flex-col gap-6 p-6 sm:p-8 md:flex-row md:items-center md:justify-between">
          <div class="flex items-center gap-5">
            <div
              class="h-20 w-20 shrink-0 overflow-hidden rounded-[12px] border border-[#1E293B] bg-[#1E293B]"
            >
              <img
                v-if="eventData?.cover_image"
                :src="eventData.cover_image"
                :alt="eventData.event_title"
                class="h-full w-full object-cover"
              />
              <div v-else class="flex h-full w-full items-center justify-center">
                <Icon icon="lucide-ticket" class="h-8 w-8 text-[#60A5FA]" />
              </div>
            </div>
            <div class="min-w-0">
              <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#94A3B8]">
                Book tickets
              </p>
              <h1 class="mt-1 truncate text-2xl font-semibold tracking-tight sm:text-3xl">
                {{ eventData?.event_title || eventName }}
              </h1>
              <p class="mt-1 text-sm text-[#94A3B8]">
                Reserve your place in just a few steps.
              </p>
            </div>
          </div>

          <!-- Stepper -->
          <ol class="flex items-center gap-2">
            <li v-for="(step, i) in steps" :key="step.label" class="flex items-center gap-2">
              <div class="flex flex-col items-center gap-1.5">
                <span
                  class="flex h-8 w-8 items-center justify-center rounded-full text-xs font-semibold transition-colors"
                  :class="step.done ? 'bg-[#2563EB] text-white' : 'bg-[#1E293B] text-[#94A3B8]'"
                >
                  <Icon v-if="step.done" icon="lucide-check" class="h-4 w-4 text-white" />
                  <template v-else>{{ i + 1 }}</template>
                </span>
                <span
                  class="text-[11px] font-medium"
                  :class="step.done ? 'text-white' : 'text-[#64748B]'"
                >
                  {{ step.label }}
                </span>
              </div>
              <span
                v-if="i < steps.length - 1"
                class="mb-5 h-px w-6 sm:w-10"
                :class="step.done ? 'bg-[#2563EB]' : 'bg-[#334155]'"
              />
            </li>
          </ol>
        </div>
      </section>

      <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_360px]">
        <!-- Left column -->
        <div class="min-w-0 space-y-6">
          <!-- Step 1 -->
          <section class="rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
            <div class="flex items-center gap-3 border-b border-[#F1F5F9] px-6 py-4">
              <span
                class="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold"
                :class="selectedTicket ? 'bg-[#2563EB] text-white' : 'bg-[#F1F5F9] text-[#475569]'"
              >
                <Icon v-if="selectedTicket" icon="lucide-check" class="h-4 w-4 text-white" />
                <template v-else>1</template>
              </span>
              <div>
                <h2 class="text-base font-semibold text-[#111827]">Choose your ticket</h2>
                <p class="text-xs text-[#6B7280]">Select the ticket type that suits you.</p>
              </div>
            </div>

            <div class="p-6">
              <div
                v-if="bookingOptions.loading"
                role="status"
                class="flex items-center gap-3 rounded-[10px] bg-[#F8FAFC] p-4 text-sm text-[#6B7280]"
              >
                <Spinner class="h-4 w-4" />
                Loading tickets...
              </div>
              <Alert
                v-else-if="bookingOptions.error"
                title="Unable to load tickets"
                description="Please return to the event page and try again."
                theme="red"
              />
              <p v-else-if="ticketList.length === 0" class="text-sm text-[#6B7280]">
                No tickets are currently available.
              </p>
              <p v-else-if="!hasAvailableTicket" class="text-sm text-[#6B7280]">
                All tickets for this event are sold out.
              </p>
              <div v-else class="grid gap-3 sm:grid-cols-2">
                <label
                  v-for="ticket in ticketList"
                  :key="ticket.name"
                  class="relative flex flex-col gap-3 rounded-[12px] border-2 bg-white p-4 transition-all"
                  :class="[
                    selectedTicket === ticket.name
                      ? 'border-[#2563EB] shadow-md'
                      : 'border-[#E5E7EB] hover:border-[#94A3B8]',
                    ticket.available_tickets < 1 ? 'cursor-not-allowed opacity-50' : 'cursor-pointer'
                  ]"
                  @click="selectTicket(ticket)"
                >
                  <input
                    v-model="selectedTicket"
                    type="radio"
                    name="ticket-type"
                    class="sr-only"
                    :value="ticket.name"
                    :disabled="ticket.available_tickets < 1"
                  />
                  <div class="flex items-start justify-between gap-3">
                    <span
                      class="flex h-9 w-9 items-center justify-center rounded-[9px]"
                      :class="selectedTicket === ticket.name ? 'bg-[#2563EB]' : 'bg-[#F1F5F9]'"
                    >
                      <Icon
                        icon="lucide-ticket"
                        class="h-4 w-4"
                        :class="selectedTicket === ticket.name ? 'text-white' : 'text-[#2563EB]'"
                      />
                    </span>
                    <span
                      class="flex h-5 w-5 items-center justify-center rounded-full border-2"
                      :class="selectedTicket === ticket.name ? 'border-[#2563EB] bg-[#2563EB]' : 'border-[#CBD5E1]'"
                    >
                      <Icon
                        v-if="selectedTicket === ticket.name"
                        icon="lucide-check"
                        class="h-3 w-3 text-white"
                      />
                    </span>
                  </div>
                  <div>
                    <p class="text-sm font-semibold text-[#111827]">{{ ticket.ticket_name }}</p>
                    <p
                      class="mt-0.5 text-xs"
                      :class="ticket.available_tickets < 1
                        ? 'font-medium text-[#DC2626]'
                        : ticket.available_tickets <= 10 ? 'font-medium text-[#D97706]' : 'text-[#6B7280]'"
                    >
                      {{ ticket.available_tickets < 1
                        ? 'Sold out'
                        : ticket.available_tickets <= 10
                          ? `Only ${ticket.available_tickets} left`
                          : `${ticket.available_tickets} available` }}
                    </p>
                  </div>
                  <p class="text-xl font-bold tracking-tight text-[#111827]">
                    {{ Number(ticket.ticket_price) > 0 ? formatPrice(ticket.ticket_price) : 'Free' }}
                  </p>
                </label>
              </div>
            </div>
          </section>

          <!-- Step 2 -->
          <section class="rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
            <div class="flex flex-wrap items-center justify-between gap-3 border-b border-[#F1F5F9] px-6 py-4">
              <div class="flex items-center gap-3">
                <span
                  class="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold"
                  :class="steps[1].done ? 'bg-[#2563EB] text-white' : 'bg-[#F1F5F9] text-[#475569]'"
                >
                  <Icon v-if="steps[1].done" icon="lucide-check" class="h-4 w-4 text-white" />
                  <template v-else>2</template>
                </span>
                <div>
                  <h2 class="text-base font-semibold text-[#111827]">Who's attending?</h2>
                  <p class="text-xs text-[#6B7280]">Each ticket needs a name and email.</p>
                </div>
              </div>

              <div class="flex items-center gap-2 rounded-[10px] bg-[#F8FAFC] px-3 py-1.5">
                <label for="ticket-quantity" class="text-sm font-medium text-[#374151]">Tickets</label>
                <input
                  id="ticket-quantity"
                  :value="ticketQuantity"
                  type="number"
                  min="1"
                  :max="Math.min(20, selectedTicketData?.available_tickets || 1)"
                  :disabled="!selectedTicket"
                  class="h-8 w-16 rounded-[7px] border border-[#E5E7EB] bg-white px-2 text-center text-sm font-semibold text-[#111827] focus:border-[#2563EB] focus:outline-none disabled:cursor-not-allowed disabled:opacity-50"
                  @change="setTicketQuantity"
                />
              </div>
            </div>

            <div class="space-y-4 p-6">
              <div
                v-for="(attendee, index) in attendees"
                :key="index"
                class="rounded-[12px] border border-[#E5E7EB] bg-white p-5"
              >
                <div class="mb-4 flex items-center gap-3">
                  <span
                    class="flex h-8 w-8 items-center justify-center rounded-full text-sm font-semibold"
                    :class="index === 0 ? 'bg-[#0F172A] text-white' : 'bg-[#F1F5F9] text-[#475569]'"
                  >
                    {{ (attendee.attendee_name || `${index + 1}`).charAt(0).toUpperCase() }}
                  </span>
                  <div class="flex items-center gap-2">
                    <h3 class="text-sm font-semibold text-[#111827]">Ticket {{ index + 1 }}</h3>
                    <Badge
                      :label="index === 0 ? 'You' : 'Guest'"
                      :theme="index === 0 ? 'blue' : 'violet'"
                      variant="subtle"
                      size="sm"
                    />
                  </div>
                </div>
                <div class="grid gap-4 sm:grid-cols-2">
                  <TextInput
                    v-model="attendee.attendee_name"
                    label="Full name"
                    placeholder="Enter attendee name"
                    variant="outline"
                  />
                  <TextInput
                    v-model="attendee.attendee_email"
                    label="Email address"
                    type="email"
                    placeholder="attendee@example.com"
                    variant="outline"
                  />
                  <div class="sm:col-span-2">
                    <TextInput
                      v-model="attendee.attendee_phone"
                      label="Phone number (optional)"
                      type="tel"
                      placeholder="Enter phone number"
                      variant="outline"
                    />
                  </div>
                </div>
              </div>
            </div>
          </section>

          <!-- Step 3 -->
          <section class="rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
            <div class="flex items-center gap-3 border-b border-[#F1F5F9] px-6 py-4">
              <span
                class="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold"
                :class="steps[2].done ? 'bg-[#2563EB] text-white' : 'bg-[#F1F5F9] text-[#475569]'"
              >
                <Icon v-if="steps[2].done" icon="lucide-check" class="h-4 w-4 text-white" />
                <template v-else>3</template>
              </span>
              <div>
                <h2 class="text-base font-semibold text-[#111827]">Make it extra special</h2>
                <p class="text-xs text-[#6B7280]">Optional add-ons for each ticket.</p>
              </div>
            </div>

            <div class="p-6">
              <div
                v-if="bookingOptions.loading"
                role="status"
                class="flex items-center gap-3 rounded-[10px] bg-[#F8FAFC] p-4 text-sm text-[#6B7280]"
              >
                <Spinner class="h-4 w-4" />
                Loading add-ons...
              </div>
              <Alert
                v-else-if="bookingOptions.error"
                title="Unable to load add-ons"
                description="Please return to the event page and try again."
                theme="red"
              />
              <p v-else-if="addonList.length === 0" class="text-sm text-[#6B7280]">
                No add-ons are available for this event.
              </p>
              <div v-else class="space-y-5">
                <div
                  v-for="(attendee, attendeeIndex) in attendees"
                  :key="attendeeIndex"
                  class="space-y-2.5"
                >
                  <h3 class="text-xs font-semibold uppercase tracking-wider text-[#6B7280]">
                    Ticket {{ attendeeIndex + 1 }}
                    <span v-if="attendee.attendee_name" class="normal-case tracking-normal text-[#9CA3AF]">
                      · {{ attendee.attendee_name }}
                    </span>
                  </h3>
                  <div class="space-y-2">
                    <div
                      v-for="addon in addonList"
                      :key="addon.name"
                      class="flex items-center justify-between gap-4 rounded-[10px] border bg-white px-4 py-3 transition-colors"
                      :class="attendee.addons[addon.name]
                        ? 'border-[#2563EB]'
                        : 'border-[#E5E7EB] hover:border-[#CBD5E1]'"
                    >
                      <label class="flex min-w-0 cursor-pointer items-center gap-3">
                        <input
                          type="checkbox"
                          class="h-4 w-4 rounded accent-[#2563EB]"
                          :disabled="addonRemaining(addon.name, attendeeIndex) < 1 && !attendee.addons[addon.name]"
                          :checked="Boolean(attendee.addons[addon.name])"
                          @change="toggleAddon(attendee, addon.name, attendeeIndex, $event)"
                        />
                        <span
                          class="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px]"
                          :class="attendee.addons[addon.name] ? 'bg-[#2563EB]' : 'bg-[#F1F5F9]'"
                        >
                          <Icon
                            icon="lucide-package-plus"
                            class="h-4 w-4"
                            :class="attendee.addons[addon.name] ? 'text-white' : 'text-[#2563EB]'"
                          />
                        </span>
                        <span class="flex min-w-0 flex-col">
                          <span class="truncate text-sm font-medium text-[#111827]">
                            {{ addon.addon_name }}
                          </span>
                          <span
                            class="text-xs"
                            :class="addonRemaining(addon.name, attendeeIndex) < 1 ? 'text-[#DC2626]' : 'text-[#6B7280]'"
                          >
                            {{ addonRemaining(addon.name, attendeeIndex) < 1
                              ? 'Out of stock'
                              : `${addonRemaining(addon.name, attendeeIndex)} available` }}
                          </span>
                        </span>
                      </label>
                      <div class="flex shrink-0 items-center gap-3">
                        <input
                          v-if="attendee.addons[addon.name]"
                          :value="attendee.addons[addon.name]"
                          type="number"
                          min="1"
                          :max="addonRemaining(addon.name, attendeeIndex)"
                          aria-label="Add-on quantity"
                          class="h-8 w-14 rounded-[7px] border border-[#E5E7EB] bg-white px-2 text-center text-sm font-semibold text-[#111827] focus:border-[#2563EB] focus:outline-none"
                          @change="setAddonQuantity(attendee, addon.name, attendeeIndex, $event)"
                        />
                        <span class="w-20 text-right text-sm font-semibold text-[#111827]">
                          {{ formatPrice(addon.addon_price) }}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>
        </div>

        <!-- Order summary -->
        <aside class="min-w-0 lg:sticky lg:top-24 lg:self-start">
          <section class="overflow-hidden rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm">
            <!-- Total header -->
            <div class="bg-[#0F172A] px-6 py-5 text-white">
              <p class="text-xs font-semibold uppercase tracking-[0.14em] text-[#94A3B8]">
                Order total
              </p>
              <p class="mt-1 text-3xl font-bold tracking-tight">{{ formatPrice(totalAmount) }}</p>
              <p class="mt-1 text-sm text-[#94A3B8]">
                {{ attendees.length }} {{ attendees.length === 1 ? 'ticket' : 'tickets' }}
                <template v-if="selectedAddonLines.length">
                  · {{ selectedAddonLines.length }} add-on{{ selectedAddonLines.length === 1 ? '' : 's' }}
                </template>
              </p>
            </div>

            <div class="space-y-5 p-6">
              <!-- Booking as -->
              <div class="flex items-center gap-3 rounded-[10px] border border-[#F1F5F9] bg-[#F8FAFC] p-3">
                <span
                  class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#0F172A] text-sm font-semibold text-white"
                >
                  <template v-if="purchaserName">{{ purchaserName.charAt(0).toUpperCase() }}</template>
                  <Icon v-else icon="lucide-user" class="h-4 w-4 text-white" />
                </span>
                <div class="min-w-0">
                  <p class="text-[11px] font-semibold uppercase tracking-wider text-[#6B7280]">
                    Booking as
                  </p>
                  <p class="truncate text-sm font-semibold text-[#111827]">
                    {{ purchaserName || 'Loading profile...' }}
                  </p>
                  <p v-if="purchaserEmail" class="truncate text-xs text-[#6B7280]">
                    {{ purchaserEmail }}
                  </p>
                </div>
              </div>

              <!-- Lines -->
              <div class="space-y-3 text-sm">
                <div class="flex items-start justify-between gap-3">
                  <span class="text-[#374151]">
                    {{ selectedTicketData ? `${selectedTicketData.ticket_name} × ${attendees.length}` : 'No ticket selected' }}
                  </span>
                  <span class="shrink-0 font-semibold text-[#111827]">
                    {{ selectedTicketData ? formatPrice(Number(selectedTicketData.ticket_price) * attendees.length) : '—' }}
                  </span>
                </div>

                <div
                  v-for="line in selectedAddonLines"
                  :key="line.key"
                  class="flex items-start justify-between gap-3"
                >
                  <span class="text-[#6B7280]">{{ line.label }} × {{ line.quantity }}</span>
                  <span class="shrink-0 font-medium text-[#111827]">{{ formatPrice(line.amount) }}</span>
                </div>

                <div class="flex items-center justify-between border-t border-dashed border-[#E5E7EB] pt-3">
                  <span class="font-semibold text-[#111827]">Total payable</span>
                  <span class="text-lg font-bold text-[#111827]">{{ formatPrice(totalAmount) }}</span>
                </div>
              </div>

              <Alert v-if="errorMessage" title="Booking needs attention" theme="red">
                <template #description>
                  <p class="whitespace-pre-line">{{ errorMessage }}</p>
                </template>
              </Alert>

              <!-- Pay button -->
              <button
                class="flex h-12 w-full items-center justify-center gap-2 rounded-[10px] bg-[#111827] text-[15px] font-semibold text-white shadow-sm transition-colors hover:bg-[#1F2937] disabled:cursor-not-allowed disabled:bg-[#CBD5E1] disabled:shadow-none"
                :disabled="registration.loading || Boolean(createdBookingReference) || isStartingPayment || bookingOptions.loading || !hasAvailableTicket || !selectedTicket"
                @click="submitBooking"
              >
                <Spinner v-if="registration.loading || isStartingPayment" class="h-4 w-4 text-white" />
                <Icon
                  v-else
                  :icon="totalAmount > 0 ? 'lucide-credit-card' : 'lucide-check-circle'"
                  class="h-4 w-4 text-white"
                />
                {{ createdBookingReference
                  ? 'Booking created'
                  : totalAmount > 0 ? `Pay ${formatPrice(totalAmount)}` : 'Confirm free booking' }}
              </button>

              <button
                v-if="createdBookingReference && !isStartingPayment"
                class="flex h-10 w-full items-center justify-center rounded-[10px] border border-[#E5E7EB] bg-white text-sm font-medium text-[#374151] transition-colors hover:bg-[#F9FAFB]"
                @click="showBookingConfirmation(createdBookingReference)"
              >
                Return to booking and retry payment
              </button>

              <!-- Trust row -->
              <div class="grid grid-cols-3 gap-2 border-t border-[#F1F5F9] pt-4 text-center">
                <div class="flex flex-col items-center gap-1">
                  <Icon icon="lucide-shield-check" class="h-4 w-4 text-[#2563EB]" />
                  <span class="text-[11px] text-[#6B7280]">Secure payment</span>
                </div>
                <div class="flex flex-col items-center gap-1">
                  <Icon icon="lucide-qr-code" class="h-4 w-4 text-[#2563EB]" />
                  <span class="text-[11px] text-[#6B7280]">Instant QR ticket</span>
                </div>
                <div class="flex flex-col items-center gap-1">
                  <Icon icon="lucide-mail-check" class="h-4 w-4 text-[#2563EB]" />
                  <span class="text-[11px] text-[#6B7280]">Email confirmation</span>
                </div>
              </div>

              <p class="text-center text-xs leading-relaxed text-[#9CA3AF]">
                Paid tickets are confirmed after Razorpay verifies your payment.
              </p>
            </div>
          </section>
        </aside>
      </div>
    </main>
  </div>
</template>