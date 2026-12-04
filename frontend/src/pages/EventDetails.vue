<script setup lang="ts">
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const eventName = String(route.params.name)

interface Event {
  name: string
  event_title: string
  description?: string
  venue?: string
  venue_address?: string
  start_date?: string
  start_time?: string
  end_date?: string
  end_time?: string
  cover_image?: string
  event_category?: string
  organizer?: string
  registration_deadline?: string
  maximum_attendees?: number
}

interface Ticket {
  name: string
  ticket_name: string
  ticket_price: number
  ticket_capacity: number
  available_tickets: number
  ticket_description?: string
}

interface Addon {
  name: string
  addon_name: string
  addon_price: number
  available_stock: number
  addon_description?: string
}

const event = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_published_event',
  params: { name: eventName },
  auto: true,
})

const bookingOptions = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_public_event_booking_options',
  params: { name: eventName },
  auto: true,
})

const eventData = computed(() => event.data as Event | null)
const ticketList = computed(() => (bookingOptions.data?.tickets || []) as Ticket[])
const addonList = computed(() => (bookingOptions.data?.addons || []) as Addon[])

const isSoldOut = computed(
  () =>
    !bookingOptions.loading &&
    !bookingOptions.error &&
    ticketList.value.length > 0 &&
    ticketList.value.every((ticket) => ticket.available_tickets <= 0),
)

const detailItems = computed(() => {
  const data = eventData.value
  if (!data) return []

  const items = [
    { icon: 'lucide-map-pin', label: 'Venue', value: data.venue || 'Not announced' },
    { icon: 'lucide-map', label: 'Address', value: data.venue_address || 'Not announced' },
    {
      icon: 'lucide-calendar-days',
      label: 'Starts',
      value: `${formatDate(data.start_date)} · ${formatTime(data.start_time)}`,
    },
    {
      icon: 'lucide-calendar-check',
      label: 'Ends',
      value: `${formatDate(data.end_date)} · ${formatTime(data.end_time)}`,
    },
    { icon: 'lucide-user-round', label: 'Organizer', value: data.organizer || 'Not specified' },
    {
      icon: 'lucide-users-round',
      label: 'Attendee limit',
      value: String(data.maximum_attendees ?? 'Not specified'),
    },
  ]

  if (data.registration_deadline) {
    items.push({
      icon: 'lucide-hourglass',
      label: 'Registration deadline',
      value: formatDate(data.registration_deadline),
    })
  }

  return items
})

function formatDate(date?: string) {
  if (!date) return 'Not announced'

  const isoDate = /^\d{2}-\d{2}-\d{4}$/.test(date)
    ? date.split('-').reverse().join('-')
    : date
  const parsedDate = new Date(`${isoDate}T00:00:00`)

  if (Number.isNaN(parsedDate.getTime())) return date

  return parsedDate.toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
}

function formatTime(time?: string) {
  if (!time) return 'Not announced'

  const [hours, minutes] = time.split(':')
  if (hours === undefined || minutes === undefined) return time

  const parsedTime = new Date(2000, 0, 1, Number(hours), Number(minutes))
  if (Number.isNaN(parsedTime.getTime())) return time

  return parsedTime.toLocaleTimeString('en-IN', {
    hour: 'numeric',
    minute: '2-digit',
  })
}

function formatPrice(price?: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-[#F7F8FA]">
    <!-- Header -->
    <header class="sticky top-0 z-20 border-b border-[#E5E7EB] bg-white">
      <div class="mx-auto flex h-14 w-full max-w-6xl items-center justify-between px-4 sm:px-6">
        <div class="flex items-center gap-2.5">
          <span class="flex h-9 w-9 items-center justify-center rounded-[10px] bg-[#2563EB] text-white shadow-sm">
            <Icon icon="lucide-calendar-days" class="h-[18px] w-[18px]" />
          </span>
          <div class="leading-tight">
            <p class="text-base font-semibold text-ink-gray-9">Event Management</p>
            <p class="text-xs text-ink-gray-5">Attendee portal</p>
          </div>
        </div>

        <Button
          label="Back to events"
          icon-left="lucide-arrow-left"
          variant="outline"
          theme="gray"
          @click="router.push('/events')"
        />
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6">
      <!-- Loading -->
      <div v-if="event.loading" role="status" aria-busy="true" class="animate-pulse space-y-6">
        <div class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
          <div class="aspect-[21/9] bg-surface-gray-3"></div>
          <div class="space-y-3 p-6">
            <div class="h-6 w-1/2 rounded bg-surface-gray-3"></div>
            <div class="h-3 w-full rounded bg-surface-gray-2"></div>
            <div class="h-3 w-2/3 rounded bg-surface-gray-2"></div>
          </div>
        </div>
        <span class="sr-only">Loading event details</span>
      </div>

      <!-- Error -->
      <Alert
        v-else-if="event.error"
        title="Unable to load event details"
        description="Please try again, or return to the events list."
        theme="red"
      >
        <template #actions>
          <Button
            label="Try again"
            icon-left="lucide-refresh-cw"
            size="sm"
            variant="outline"
            @click="event.reload()"
          />
        </template>
      </Alert>

      <!-- Not found -->
      <Alert
        v-else-if="!eventData"
        title="Event not found"
        description="This event may no longer be published or available."
        theme="amber"
      >
        <template #actions>
          <Button
            label="Browse events"
            icon-left="lucide-arrow-left"
            size="sm"
            variant="outline"
            @click="router.push('/events')"
          />
        </template>
      </Alert>

      <!-- Content -->
      <div v-else class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem]">
        <!-- Left column -->
        <div class="min-w-0 space-y-6">
          <!-- Event card -->
          <section class="overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-white">
            <div class="relative aspect-[21/9] bg-surface-gray-2">
              <img
                v-if="eventData.cover_image"
                :src="eventData.cover_image"
                :alt="eventData.event_title"
                class="h-full w-full object-cover"
              />
              <div v-else class="flex h-full w-full items-center justify-center text-[#2563EB]">
                <Icon icon="lucide-image" class="h-12 w-12" />
              </div>
            </div>

            <div class="space-y-6 p-6 sm:p-8">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div class="space-y-3">
                  <div class="flex flex-wrap items-center gap-2">
                    <Badge label="Published" theme="green" variant="subtle" />
                    <Badge
                      v-if="eventData.event_category"
                      :label="eventData.event_category"
                      theme="blue"
                      variant="subtle"
                    />
                  </div>
                  <h1 class="text-2xl font-bold tracking-tight text-ink-gray-9 sm:text-3xl">
                    {{ eventData.event_title }}
                  </h1>
                </div>
                <Badge
                  v-if="eventData.start_date"
                  :label="formatDate(eventData.start_date)"
                  theme="blue"
                  variant="subtle"
                  size="lg"
                />
              </div>

              <div class="space-y-2 border-t border-outline-gray-1 pt-6">
                <p class="text-xs font-semibold uppercase tracking-wider text-ink-gray-5">
                  About this event
                </p>
                <div
                  v-if="eventData.description"
                  class="event-description text-sm leading-relaxed text-ink-gray-7"
                  v-html="eventData.description"
                />
                <p v-else class="text-sm text-ink-gray-6">
                  More information about this event will be available soon.
                </p>
              </div>

              <div class="grid gap-3 sm:grid-cols-2">
                <div
                  v-for="item in detailItems"
                  :key="item.label"
                  class="flex min-w-0 items-start gap-3 rounded-lg bg-[#F8FAFC] p-4"
                >
                  <Icon :icon="item.icon" class="mt-0.5 h-4 w-4 shrink-0 text-[#2563EB]" />
                  <div class="min-w-0">
                    <p class="text-[11px] font-semibold uppercase tracking-wider text-ink-gray-5">
                      {{ item.label }}
                    </p>
                    <p class="mt-1 break-words text-sm font-medium text-ink-gray-8">
                      {{ item.value }}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <!-- Add-ons -->
          <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-6">
            <div class="mb-5 flex items-center gap-3">
              <span class="flex h-9 w-9 items-center justify-center rounded-md bg-[#EFF6FF] text-[#2563EB]">
                <Icon icon="lucide-package-plus" class="h-4 w-4" />
              </span>
              <div>
                <p class="text-xs font-semibold uppercase tracking-wider text-ink-gray-5">Extras</p>
                <h2 class="text-lg font-semibold text-ink-gray-9">Optional add-ons</h2>
              </div>
            </div>

            <div v-if="bookingOptions.loading" role="status" class="animate-pulse space-y-3">
              <div v-for="row in 2" :key="row" class="h-16 rounded-lg bg-surface-gray-2"></div>
              <span class="sr-only">Loading add-ons</span>
            </div>

            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load add-ons"
              description="Please try again to view available extras."
              theme="red"
            >
              <template #actions>
                <Button
                  label="Try again"
                  icon-left="lucide-refresh-cw"
                  size="sm"
                  variant="outline"
                  @click="bookingOptions.reload()"
                />
              </template>
            </Alert>

            <ul v-else-if="addonList.length" class="space-y-3">
              <li
                v-for="addon in addonList"
                :key="addon.name"
                class="flex items-start justify-between gap-4 rounded-lg border border-outline-gray-2 p-4"
              >
                <div class="min-w-0 space-y-1.5">
                  <h3 class="text-sm font-semibold text-ink-gray-9">{{ addon.addon_name }}</h3>
                  <p v-if="addon.addon_description" class="text-sm text-ink-gray-6">
                    {{ addon.addon_description }}
                  </p>
                  <Badge
                    :label="addon.available_stock > 0 ? `${addon.available_stock} in stock` : 'Out of stock'"
                    :theme="addon.available_stock > 0 ? 'green' : 'red'"
                    variant="subtle"
                  />
                </div>
                <strong class="shrink-0 text-base font-semibold text-ink-gray-9">
                  {{ formatPrice(addon.addon_price) }}
                </strong>
              </li>
            </ul>

            <p v-else class="text-sm text-ink-gray-6">
              No optional add-ons are available for this event.
            </p>
          </section>
        </div>

        <!-- Right column -->
        <aside class="min-w-0 space-y-6 lg:sticky lg:top-20 lg:self-start">
          <!-- Tickets -->
          <section class="rounded-xl border border-outline-gray-2 bg-surface-white p-6">
            <div class="mb-5 flex items-center gap-3">
              <span class="flex h-9 w-9 items-center justify-center rounded-md bg-[#EFF6FF] text-[#2563EB]">
                <Icon icon="lucide-ticket" class="h-4 w-4" />
              </span>
              <div>
                <p class="text-xs font-semibold uppercase tracking-wider text-ink-gray-5">Admission</p>
                <h2 class="text-lg font-semibold text-ink-gray-9">Available tickets</h2>
              </div>
            </div>

            <div v-if="bookingOptions.loading" role="status" class="animate-pulse space-y-3">
              <div v-for="row in 2" :key="row" class="h-24 rounded-lg bg-surface-gray-2"></div>
              <span class="sr-only">Loading tickets</span>
            </div>

            <Alert
              v-else-if="bookingOptions.error"
              title="Unable to load tickets"
              description="Please try again to view ticket availability."
              theme="red"
            >
              <template #actions>
                <Button
                  label="Try again"
                  icon-left="lucide-refresh-cw"
                  size="sm"
                  variant="outline"
                  @click="bookingOptions.reload()"
                />
              </template>
            </Alert>

            <ul v-else-if="ticketList.length" class="space-y-3">
              <li
                v-for="ticket in ticketList"
                :key="ticket.name"
                class="space-y-3 rounded-lg border border-outline-gray-2 p-4"
              >
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0 space-y-1">
                    <h3 class="text-sm font-semibold text-ink-gray-9">{{ ticket.ticket_name }}</h3>
                    <p v-if="ticket.ticket_description" class="text-sm text-ink-gray-6">
                      {{ ticket.ticket_description }}
                    </p>
                  </div>
                  <strong class="shrink-0 text-base font-semibold text-ink-gray-9">
                    {{ formatPrice(ticket.ticket_price) }}
                  </strong>
                </div>
                <div class="flex flex-wrap gap-2">
                  <Badge :label="`Capacity ${ticket.ticket_capacity}`" theme="blue" variant="subtle" />
                  <Badge
                    :label="ticket.available_tickets > 0 ? `${ticket.available_tickets} available` : 'Sold out'"
                    :theme="ticket.available_tickets > 0 ? 'green' : 'red'"
                    variant="subtle"
                  />
                </div>
              </li>
            </ul>

            <p v-else class="text-sm text-ink-gray-6">
              No tickets are available for this event yet.
            </p>
          </section>

          <!-- Booking CTA -->
          <section class="space-y-4 rounded-xl border border-outline-gray-2 bg-surface-white p-6">
            <div class="flex items-start gap-3">
              <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-surface-gray-9 text-ink-white">
                <Icon icon="lucide-sparkles" class="h-4 w-4" />
              </span>
              <div>
                <h2 class="text-lg font-semibold text-ink-gray-9">Ready to join?</h2>
                <p class="mt-1 text-sm text-ink-gray-6">
                  Book your ticket to reserve a place at {{ eventData.event_title }}.
                </p>
              </div>
            </div>
            <Button
              class="w-full"
              :label="isSoldOut ? 'Sold out' : 'Book a ticket'"
              icon-right="lucide-arrow-right"
              variant="solid"
              theme="gray"
              size="lg"
              :disabled="isSoldOut"
              @click="router.push(`/book-ticket/${encodeURIComponent(eventName)}`)"
            />
          </section>
        </aside>
      </div>
    </main>
  </div>
</template>

<style scoped>
.event-description :deep(p) {
  margin: 0 0 0.75rem;
}

.event-description :deep(p:last-child) {
  margin-bottom: 0;
}

.event-description :deep(ul),
.event-description :deep(ol) {
  margin: 0 0 0.75rem;
  padding-left: 1.25rem;
}

.event-description :deep(ul) {
  list-style: disc;
}

.event-description :deep(ol) {
  list-style: decimal;
}

.event-description :deep(a) {
  color: var(--ink-blue-3);
  text-decoration: underline;
}
</style>