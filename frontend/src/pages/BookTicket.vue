<script setup lang="ts">
import {
  Alert,
  Badge,
  Button,
  Checkbox,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Radio,
  RadioGroup,
  Spinner,
  TextInput,
  createResource,
} from 'frappe-ui'
import { List, ListCell, ListRow, ListRows } from 'frappe-ui/list'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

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

const orderLines = computed(() => [
  {
    key: 'ticket',
    label: selectedTicketData.value?.ticket_name || 'No ticket selected',
    quantity: attendees.value.length,
    amount: Number(selectedTicketData.value?.ticket_price || 0) * attendees.value.length
  },
  ...selectedAddonLines.value
])

const isStartingPayment = ref(false)
const createdRegistrationNames = ref<string[]>([])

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

function showBookingConfirmation(registrationNames: string[]) {
  void router.push({
    path: '/booking',
    query: { registration_names: registrationNames.join(',') }
  })
}

async function verifyPayment(registrationNames: string[], response: RazorpayPaymentResponse) {
  try {
    await callPaymentApi(
      'event_management.event_management.doctype.event_registration.api.verify_ticket_payment',
      {
        registration_names: JSON.stringify(registrationNames),
        razorpay_order_id: response.razorpay_order_id,
        razorpay_payment_id: response.razorpay_payment_id,
        razorpay_signature: response.razorpay_signature
      }
    )
    isStartingPayment.value = false
    showBookingConfirmation(registrationNames)
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Payment verification could not be completed. Please retry from your booking page.'
    isStartingPayment.value = false
  }
}

async function startPayment(registrationNames: string[]) {
  isStartingPayment.value = true
  errorMessage.value = ''
  let checkoutOpened = false

  try {
    const order = await callPaymentApi<RazorpayOrder>(
      'event_management.event_management.doctype.event_registration.api.create_ticket_payment_order',
      { registration_names: JSON.stringify(registrationNames) }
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
        void verifyPayment(registrationNames, response)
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

  onSuccess(result: { registration_names: string[]; total_amount: number }) {
    createdRegistrationNames.value = result.registration_names
    if (Number(result.total_amount) > 0) {
      void startPayment(result.registration_names)
      return
    }
    showBookingConfirmation(result.registration_names)
  },

  onError(error: { messages?: string[] }) {
    errorMessage.value =
      error.messages?.join('\n') || 'Could not book this ticket. Please try again.'
  }
})

function setTicketQuantity(value: string | number) {
  const requested = Number(value)
  const available = Math.min(20, Number(selectedTicketData.value?.available_tickets || 0))
  ticketQuantity.value = Math.max(1, Math.min(Math.floor(requested) || 1, available || 1))
  resizeAttendees()
}

function setSelectedTicket(value: string | number | boolean | undefined) {
  selectedTicket.value = typeof value === 'string' ? value : ''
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

function toggleAddon(
  attendee: BookingAttendee,
  addonName: string,
  attendeeIndex: number,
  selected: boolean | 0 | 1 | undefined,
) {
  if (selected) {
    if (addonRemaining(addonName, attendeeIndex) > 0) {
      attendee.addons[addonName] = 1
    }
  } else {
    delete attendee.addons[addonName]
  }
}

function setAddonQuantity(attendee: BookingAttendee, addonName: string, attendeeIndex: number, value: string | number) {
  const requested = Number(value)
  const max = addonRemaining(addonName, attendeeIndex)
  attendee.addons[addonName] = Math.max(1, Math.min(Math.floor(requested) || 1, max))
}

function submitBooking() {
  errorMessage.value = ''

  if (createdRegistrationNames.value.length) {
    void startPayment(createdRegistrationNames.value)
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
  <div class="min-h-screen bg-surface-base text-ink-gray-8">
    <PageHeader>
      <PageHeaderTitle title="Book tickets" />
      <div class="flex items-center gap-2">
        <Button
          label="Back to event"
          icon-left="lucide-arrow-left"
          variant="ghost"
          theme="gray"
          @click="router.push(`/event/${encodeURIComponent(eventName)}`)"
        />
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-[1100px] space-y-6 px-3 pb-10 pt-5 sm:px-5">
      <div class="flex items-center gap-3">
        <img
          v-if="eventData?.cover_image"
          :src="eventData.cover_image"
          :alt="eventData.event_title"
          class="size-12 shrink-0 rounded-5 object-cover"
        />
        <Icon v-else icon="lucide-ticket" class="size-8 text-ink-gray-5" />
        <div class="min-w-0">
          <h1 class="truncate text-xl-semibold text-ink-gray-9">
            {{ eventData?.event_title || eventName }}
          </h1>
          <p class="text-sm text-ink-gray-5">Reserve your place in a few steps.</p>
        </div>
      </div>

      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div class="min-w-0 space-y-6">
          <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div>
              <h2 class="text-lg-semibold text-ink-gray-9">Choose your ticket</h2>
              <p class="mt-1 text-sm text-ink-gray-5">Select the ticket type that suits you.</p>
            </div>

            <div
              v-if="bookingOptions.loading"
              role="status"
              aria-busy="true"
              class="flex items-center gap-2 py-4 text-sm text-ink-gray-5"
            >
              <Spinner class="size-4" />
              Loading tickets…
            </div>
            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load tickets"
              description="Please return to the event page and try again."
              theme="red"
            />
            <p v-else-if="ticketList.length === 0" class="text-sm text-ink-gray-5">
              No tickets are currently available.
            </p>
            <p v-else-if="!hasAvailableTicket" class="text-sm text-ink-gray-5">
              All tickets for this event are sold out.
            </p>
            <RadioGroup
              v-else
              :model-value="selectedTicket"
              aria-label="Ticket type"
              orientation="vertical"
              padded
              class="divide-y divide-outline-gray-1"
              @update:model-value="setSelectedTicket"
            >
              <Radio
                v-for="ticket in ticketList"
                :key="ticket.name"
                :value="ticket.name"
                :disabled="ticket.available_tickets < 1"
              >
                <template #label>
                  <span class="flex w-full flex-wrap items-center justify-between gap-2">
                    <span>{{ ticket.ticket_name }}</span>
                    <span class="text-sm-medium text-ink-gray-9">
                      {{ formatPrice(ticket.ticket_price) }}
                    </span>
                  </span>
                </template>
                <template #description>
                  <Badge
                    :label="ticket.available_tickets < 1
                      ? 'Sold out'
                      : ticket.available_tickets <= 10
                        ? `Only ${ticket.available_tickets} left`
                        : `${ticket.available_tickets} available`"
                    :theme="ticket.available_tickets < 1
                      ? 'red'
                      : ticket.available_tickets <= 10 ? 'amber' : 'gray'"
                    variant="subtle"
                    size="sm"
                  />
                </template>
              </Radio>
            </RadioGroup>
          </section>

          <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div class="flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 class="text-lg-semibold text-ink-gray-9">Attendee details</h2>
                <p class="mt-1 text-sm text-ink-gray-5">Each ticket needs a name and email address.</p>
              </div>
              <TextInput
                :model-value="ticketQuantity"
                label="Tickets"
                type="number"
                min="1"
                :max="Math.min(20, selectedTicketData?.available_tickets || 1)"
                :disabled="!selectedTicket"
                class="w-28"
                @update:model-value="setTicketQuantity"
              />
            </div>

            <List :columns="['minmax(0,1fr)']">
              <ListRows :items="attendees" v-slot="{ item: attendee, index }">
                <ListRow :value="String(index)">
                  <ListCell class="flex-col items-stretch gap-4 py-4">
                    <div class="flex items-center gap-2">
                      <h3 class="text-sm-medium text-ink-gray-9">Ticket {{ index + 1 }}</h3>
                      <Badge
                        :label="index === 0 ? 'You' : 'Guest'"
                        :theme="index === 0 ? 'blue' : 'gray'"
                        variant="subtle"
                        size="sm"
                      />
                    </div>
                    <div class="grid gap-4 sm:grid-cols-2">
                      <TextInput
                        v-model="attendee.attendee_name"
                        label="Full name"
                        placeholder="Enter attendee name"
                        autocomplete="name"
                        variant="outline"
                        required
                      />
                      <TextInput
                        v-model="attendee.attendee_email"
                        label="Email address"
                        type="email"
                        placeholder="attendee@example.com"
                        autocomplete="email"
                        variant="outline"
                        required
                      />
                      <TextInput
                        v-model="attendee.attendee_phone"
                        label="Phone number (optional)"
                        type="tel"
                        placeholder="Enter phone number"
                        autocomplete="tel"
                        variant="outline"
                        class="sm:col-span-2"
                      />
                    </div>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>
          </section>

          <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div>
              <h2 class="text-lg-semibold text-ink-gray-9">Optional add-ons</h2>
              <p class="mt-1 text-sm text-ink-gray-5">Choose any extras for each ticket.</p>
            </div>

            <div
              v-if="bookingOptions.loading"
              role="status"
              aria-busy="true"
              class="flex items-center gap-2 py-4 text-sm text-ink-gray-5"
            >
              <Spinner class="size-4" />
              Loading add-ons…
            </div>
            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load add-ons"
              description="Please return to the event page and try again."
              theme="red"
            />
            <p v-else-if="addonList.length === 0" class="text-sm text-ink-gray-5">
              No add-ons are available for this event.
            </p>
            <div v-else class="space-y-5">
              <div v-for="(attendee, attendeeIndex) in attendees" :key="attendeeIndex">
                <h3 class="mb-2 text-sm-medium text-ink-gray-7">
                  Ticket {{ attendeeIndex + 1 }}
                  <span v-if="attendee.attendee_name" class="text-ink-gray-5">
                    · {{ attendee.attendee_name }}
                  </span>
                </h3>
                <List :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
                  <ListRows :items="addonList" v-slot="{ item: addon }">
                    <ListRow :value="`${attendeeIndex}-${addon.name}`">
                      <ListCell>
                        <Checkbox
                          :model-value="Boolean(attendee.addons[addon.name])"
                          :label="addon.addon_name"
                          :description="addonRemaining(addon.name, attendeeIndex) < 1
                            ? 'Out of stock'
                            : `${addonRemaining(addon.name, attendeeIndex)} available`"
                          :disabled="addonRemaining(addon.name, attendeeIndex) < 1
                            && !attendee.addons[addon.name]"
                          size="sm"
                          padded
                          @update:model-value="toggleAddon(attendee, addon.name, attendeeIndex, $event)"
                        />
                      </ListCell>
                      <ListCell class="justify-end gap-3">
                        <TextInput
                          v-if="attendee.addons[addon.name]"
                          :model-value="attendee.addons[addon.name]"
                          type="number"
                          min="1"
                          :max="addonRemaining(addon.name, attendeeIndex)"
                          :aria-label="`${addon.addon_name} quantity for ticket ${attendeeIndex + 1}`"
                          class="w-24"
                          @update:model-value="setAddonQuantity(attendee, addon.name, attendeeIndex, $event)"
                        />
                        <span class="text-sm-medium text-ink-gray-9">
                          {{ formatPrice(addon.addon_price) }}
                        </span>
                      </ListCell>
                    </ListRow>
                  </ListRows>
                </List>
              </div>
            </div>
          </section>
        </div>

        <aside class="min-w-0 lg:sticky lg:top-24">
          <section class="space-y-5 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div>
              <h2 class="text-lg-semibold text-ink-gray-9">Order summary</h2>
              <p class="mt-1 text-sm text-ink-gray-5">
                Booking as {{ purchaserName || 'Loading profile…' }}
              </p>
              <p v-if="purchaserEmail" class="text-sm text-ink-gray-5">{{ purchaserEmail }}</p>
            </div>

            <List :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
              <ListRows :items="orderLines" v-slot="{ item: line }">
                <ListRow :value="line.key">
                  <ListCell class="py-2">
                    <span class="text-sm text-ink-gray-7">
                      {{ line.label }} × {{ line.quantity }}
                    </span>
                  </ListCell>
                  <ListCell class="justify-end py-2">
                    <span class="text-sm-medium text-ink-gray-9">
                      {{ selectedTicketData || line.key !== 'ticket' ? formatPrice(line.amount) : '—' }}
                    </span>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>

            <div class="flex items-center justify-between border-t border-outline-gray-1 pt-4">
              <span class="text-sm-medium text-ink-gray-8">Total payable</span>
              <span class="text-lg-semibold text-ink-gray-9">{{ formatPrice(totalAmount) }}</span>
            </div>

            <div v-if="errorMessage" class="space-y-3">
              <Alert title="Booking needs attention" theme="red">
                <template #description>
                  <p class="whitespace-pre-line">{{ errorMessage }}</p>
                </template>
              </Alert>
            </div>

            <Button
              class="w-full"
              :label="createdRegistrationNames.length
                ? 'Booking created'
                : `Pay ${formatPrice(totalAmount)}`"
              :loading-text="`Processing ${formatPrice(totalAmount)}`"
              :icon-left="isStartingPayment || registration.loading
                ? undefined
                : 'lucide-credit-card'"
              variant="solid"
              theme="blue"
              size="lg"
              :loading="registration.loading || isStartingPayment"
              :disabled="createdRegistrationNames.length > 0
                || bookingOptions.loading
                || !hasAvailableTicket
                || !selectedTicket"
              @click="submitBooking"
            />

            <Button
              v-if="createdRegistrationNames.length && !isStartingPayment"
              class="w-full"
              label="Retry payment"
              variant="outline"
              theme="gray"
              @click="startPayment(createdRegistrationNames)"
            />

            <div class="flex flex-wrap gap-2 border-t border-outline-gray-1 pt-4">
              <Badge label="Secure payment" theme="gray" variant="subtle">
                <template #prefix><Icon icon="lucide-shield-check" class="size-3.5" /></template>
              </Badge>
              <Badge label="Instant QR ticket" theme="gray" variant="subtle">
                <template #prefix><Icon icon="lucide-qr-code" class="size-3.5" /></template>
              </Badge>
              <Badge label="Email confirmation" theme="gray" variant="subtle">
                <template #prefix><Icon icon="lucide-mail-check" class="size-3.5" /></template>
              </Badge>
            </div>
            <p class="text-xs text-ink-gray-5">
              Paid tickets are confirmed after Razorpay verifies your payment.
            </p>
          </section>
        </aside>
      </div>
    </main>
  </div>
</template>