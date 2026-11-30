<script setup lang="ts">
import { Alert, Badge, Button, Icon, TextInput, createResource } from 'frappe-ui'
import { computed, ref, watch } from 'vue'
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
createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_current_user_attendee',
  auto: true,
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
    attendeeProfileReady.value = false
    errorMessage.value =
      error.messages?.join('\n') || 'Could not load your Frappe attendee profile.'
  }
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

const registration = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.create_ticket_group',

  onSuccess(result: { booking_reference: string }) {
    router.push(`/booking/${encodeURIComponent(result.booking_reference)}`)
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
  <div class="min-h-full bg-surface-gray-1">
    <header class="border-b border-outline-gray-1 bg-surface-base">
      <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
        <div class="flex items-center gap-3">
          <span class="grid size-10 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-calendar-days" class="size-5" />
          </span>
          <div>
            <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
              Event Management
            </p>
            <p class="text-sm font-semibold text-ink-gray-8">Attendee portal</p>
          </div>
        </div>

        <Button
          label="Back to event"
          icon-left="lucide-arrow-left"
          variant="outline"
          @click="router.push(`/event/${encodeURIComponent(eventName)}`)"
        />
      </div>
    </header>

    <main class="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6 sm:py-8 lg:px-8">
      <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 shadow-sm sm:p-7">
        <div class="flex flex-wrap items-start justify-between gap-4">
          <div>
            <Badge label="Secure checkout" theme="blue" variant="subtle" />
            <h1 class="mt-3 text-2xl font-semibold tracking-tight text-ink-gray-9 sm:text-3xl">
              Book your tickets
            </h1>
            <p class="mt-2 text-sm leading-6 text-ink-gray-6 sm:text-base">
              {{ eventData?.event_title || eventName }}
            </p>
          </div>
          <div class="flex items-center gap-3 rounded-5 bg-surface-gray-1 px-4 py-3">
            <span class="grid size-10 shrink-0 place-items-center rounded-full bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-user-round" class="size-5" />
            </span>
            <div class="min-w-0">
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Booking as</p>
              <p class="mt-0.5 truncate text-sm font-semibold text-ink-gray-8">
                {{ purchaserName || 'Your attendee profile' }}
              </p>
              <p v-if="purchaserEmail" class="max-w-56 truncate text-xs text-ink-gray-5">
                {{ purchaserEmail }}
              </p>
            </div>
          </div>
        </div>
      </section>

      <div class="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] xl:grid-cols-[minmax(0,1fr)_22rem]">
        <div class="space-y-5">
          <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 shadow-sm sm:p-6">
            <div class="mb-5 flex items-center gap-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-blue-2 text-sm font-semibold text-ink-blue-7">1</span>
              <div>
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Step one</p>
                <h2 class="mt-0.5 text-lg font-semibold text-ink-gray-9">Choose a ticket</h2>
              </div>
            </div>

            <div v-if="bookingOptions.loading" class="flex items-center gap-3 py-5 text-sm text-ink-gray-6" role="status">
              <span class="size-5 animate-spin rounded-full border-2 border-outline-gray-2 border-t-ink-blue-6"></span>
              Loading tickets...
            </div>
            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load tickets"
              description="Please return to the event page and try again."
              theme="red"
            />
            <p v-else-if="ticketList.length === 0" class="rounded-5 bg-surface-gray-1 px-4 py-5 text-sm text-ink-gray-6">
              No tickets are currently available.
            </p>
            <p v-else-if="!hasAvailableTicket" class="rounded-5 bg-surface-gray-1 px-4 py-5 text-sm text-ink-gray-6">
              All tickets for this event are sold out.
            </p>
            <div v-else class="space-y-3">
              <label
                v-for="ticket in ticketList"
                :key="ticket.name"
                class="flex cursor-pointer items-center justify-between gap-4 rounded-5 border p-4 transition-colors"
                :class="[
                  selectedTicket === ticket.name
                    ? 'border-outline-blue-3 bg-surface-blue-1'
                    : 'border-outline-gray-1 hover:border-outline-gray-2',
                  ticket.available_tickets < 1 ? 'cursor-not-allowed opacity-60' : ''
                ]"
                @click="selectTicket(ticket)"
              >
                <span class="flex min-w-0 items-center gap-3">
                  <input
                    v-model="selectedTicket"
                    type="radio"
                    name="ticket-type"
                    :value="ticket.name"
                    :disabled="ticket.available_tickets < 1"
                    class="size-4 shrink-0 accent-ink-blue-6"
                  />
                  <span class="min-w-0">
                    <span class="block font-medium text-ink-gray-9">{{ ticket.ticket_name }}</span>
                    <span
                      class="mt-1 block text-xs"
                      :class="ticket.available_tickets < 1 ? 'text-ink-red-6' : 'text-ink-gray-5'"
                    >
                      {{ ticket.available_tickets < 1
                        ? 'Sold out'
                        : `${ticket.available_tickets} tickets available` }}
                    </span>
                  </span>
                </span>
                <span class="shrink-0 text-base font-semibold text-ink-gray-9">
                  {{ formatPrice(ticket.ticket_price) }}
                </span>
              </label>
            </div>
          </section>

          <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 shadow-sm sm:p-6">
            <div class="mb-5 flex items-center gap-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-blue-2 text-sm font-semibold text-ink-blue-7">2</span>
              <div>
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Step two · attendee details</p>
                <h2 class="mt-0.5 text-lg font-semibold text-ink-gray-9">Who’s attending?</h2>
              </div>
            </div>

            <div class="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-5 bg-surface-gray-1 p-4">
              <label for="ticket-quantity" class="text-sm font-medium text-ink-gray-7">
                Tickets of the selected type
              </label>
              <input
                id="ticket-quantity"
                :value="ticketQuantity"
                type="number"
                min="1"
                :max="Math.min(20, selectedTicketData?.available_tickets || 1)"
                :disabled="!selectedTicket"
                class="w-20 rounded border border-outline-gray-2 bg-surface-base px-3 py-2 text-center text-sm text-ink-gray-8 outline-none focus:border-outline-blue-3 focus:ring-2 focus:ring-surface-blue-2 disabled:cursor-not-allowed disabled:opacity-50"
                @change="setTicketQuantity"
              />
            </div>

            <div class="space-y-4">
              <article
                v-for="(attendee, index) in attendees"
                :key="index"
                class="rounded-5 border border-outline-gray-1 p-4 sm:p-5"
              >
                <div class="mb-4 flex items-center justify-between gap-3">
                  <h3 class="font-semibold text-ink-gray-9">Ticket {{ index + 1 }}</h3>
                  <Badge :label="index === 0 ? 'You' : 'Guest'" theme="gray" variant="subtle" />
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
                  <TextInput
                    v-model="attendee.attendee_phone"
                    label="Phone number (optional)"
                    type="tel"
                    placeholder="Enter phone number"
                    variant="outline"
                    class="sm:col-span-2"
                  />
                </div>
              </article>
            </div>
          </section>

          <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 shadow-sm sm:p-6">
            <div class="mb-5 flex items-center gap-3">
              <span class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-amber-1 text-sm font-semibold text-ink-amber-7">3</span>
              <div>
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Step three · optional</p>
                <h2 class="mt-0.5 text-lg font-semibold text-ink-gray-9">Make it extra special</h2>
              </div>
            </div>

            <div v-if="bookingOptions.loading" class="flex items-center gap-3 py-4 text-sm text-ink-gray-6" role="status">
              <span class="size-5 animate-spin rounded-full border-2 border-outline-gray-2 border-t-ink-blue-6"></span>
              Loading add-ons...
            </div>
            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load add-ons"
              description="Please return to the event page and try again."
              theme="red"
            />
            <p v-else-if="addonList.length === 0" class="rounded-5 bg-surface-gray-1 px-4 py-5 text-sm text-ink-gray-6">
              No add-ons are available for this event.
            </p>
            <div v-else class="space-y-4">
              <article
                v-for="(attendee, attendeeIndex) in attendees"
                :key="attendeeIndex"
                class="rounded-5 border border-outline-gray-1 p-4 sm:p-5"
              >
                <h3 class="mb-3 text-sm font-semibold text-ink-gray-8">Ticket {{ attendeeIndex + 1 }} add-ons</h3>
                <div class="space-y-2">
                  <div
                    v-for="addon in addonList"
                    :key="addon.name"
                    class="flex items-center justify-between gap-4 rounded-5 border border-outline-gray-1 px-3 py-3"
                    :class="addonRemaining(addon.name, attendeeIndex) < 1 && !attendee.addons[addon.name] ? 'opacity-60' : ''"
                  >
                    <label class="flex min-w-0 cursor-pointer items-start gap-3">
                      <input
                        type="checkbox"
                        :disabled="addonRemaining(addon.name, attendeeIndex) < 1 && !attendee.addons[addon.name]"
                        :checked="Boolean(attendee.addons[addon.name])"
                        class="mt-0.5 size-4 shrink-0 accent-ink-blue-6"
                        @change="toggleAddon(attendee, addon.name, attendeeIndex, $event)"
                      />
                      <span class="min-w-0">
                        <span class="block text-sm font-medium text-ink-gray-8">{{ addon.addon_name }}</span>
                        <span class="mt-1 block text-xs text-ink-gray-5">
                          {{ addonRemaining(addon.name, attendeeIndex) < 1
                            ? 'Out of stock'
                            : `${addonRemaining(addon.name, attendeeIndex)} available` }}
                        </span>
                      </span>
                    </label>
                    <div class="flex shrink-0 items-center gap-3">
                      <span class="text-sm font-semibold text-ink-gray-8">{{ formatPrice(addon.addon_price) }}</span>
                      <input
                        v-if="attendee.addons[addon.name]"
                        :value="attendee.addons[addon.name]"
                        type="number"
                        min="1"
                        :max="addonRemaining(addon.name, attendeeIndex)"
                        aria-label="Add-on quantity"
                        class="w-16 rounded border border-outline-gray-2 bg-surface-base px-2 py-1.5 text-center text-sm text-ink-gray-8 outline-none focus:border-outline-blue-3"
                        @change="setAddonQuantity(attendee, addon.name, attendeeIndex, $event)"
                      />
                    </div>
                  </div>
                </div>
              </article>
            </div>
          </section>
        </div>

        <aside class="lg:sticky lg:top-6">
          <section class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base shadow-sm">
            <div class="border-b border-outline-gray-1 bg-surface-gray-1 px-5 py-4">
              <h2 class="font-semibold text-ink-gray-9">Order summary</h2>
              <p class="mt-1 text-xs text-ink-gray-5">Review your booking before confirming.</p>
            </div>
            <div class="space-y-4 p-5">
              <div class="flex items-start justify-between gap-3 text-sm">
                <span class="text-ink-gray-6">
                  {{ selectedTicketData ? `${selectedTicketData.ticket_name} × ${attendees.length}` : 'No ticket selected' }}
                </span>
                <span class="shrink-0 font-medium text-ink-gray-8">
                  {{ selectedTicketData ? formatPrice(Number(selectedTicketData.ticket_price) * attendees.length) : '—' }}
                </span>
              </div>
              <div
                v-for="line in selectedAddonLines"
                :key="line.key"
                class="flex items-start justify-between gap-3 text-sm"
              >
                <span class="text-ink-gray-6">{{ line.label }} × {{ line.quantity }}</span>
                <span class="shrink-0 font-medium text-ink-gray-8">{{ formatPrice(line.amount) }}</span>
              </div>

              <div class="flex items-center justify-between border-t border-outline-gray-1 pt-4 text-sm">
                <span class="text-ink-gray-6">Total tickets</span>
                <span class="font-semibold text-ink-gray-8">{{ attendees.length }}</span>
              </div>
              <div class="flex items-end justify-between border-t border-outline-gray-1 pt-4">
                <span class="text-sm font-medium text-ink-gray-7">Total</span>
                <span class="text-2xl font-semibold tracking-tight text-ink-gray-9">{{ formatPrice(totalAmount) }}</span>
              </div>

              <Alert
                v-if="errorMessage"
                title="Booking needs attention"
                theme="red"
              >
                <template #description>
                  <p class="whitespace-pre-line">{{ errorMessage }}</p>
                </template>
              </Alert>

              <Button
                label="Confirm booking"
                icon-right="lucide-arrow-right"
                size="lg"
                variant="solid"
                theme="blue"
                class="w-full"
                :loading="registration.loading"
                :disabled="registration.loading || bookingOptions.loading || !hasAvailableTicket || !selectedTicket"
                @click="submitBooking"
              />
              <p class="flex items-start gap-2 text-xs leading-5 text-ink-gray-5">
                <Icon icon="lucide-shield-check" class="mt-0.5 size-4 shrink-0 text-ink-green-6" />
                Your ticket and QR code will be available immediately after booking.
              </p>
            </div>
          </section>
        </aside>
      </div>
    </main>
  </div>
</template>
