<script setup lang="ts">
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { ChartCard } from 'frappe-ui/charts'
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
          label="Back to events"
          icon-left="lucide-arrow-left"
          variant="outline"
          @click="router.push('/events')"
        />
      </div>
    </header>

    <main class="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6 lg:px-8">
      <div v-if="event.loading" class="space-y-5" role="status" aria-busy="true">
        <ChartCard class="overflow-hidden !p-0">
          <div class="h-56 animate-pulse bg-surface-gray-2 sm:h-72"></div>
          <div class="space-y-4 p-6">
            <div class="h-7 w-1/2 animate-pulse rounded bg-surface-gray-2"></div>
            <div class="h-4 w-full animate-pulse rounded bg-surface-gray-2"></div>
            <div class="h-4 w-2/3 animate-pulse rounded bg-surface-gray-2"></div>
          </div>
        </ChartCard>
        <span class="sr-only">Loading event details</span>
      </div>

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

      <template v-else>
        <div class="grid items-start gap-5 lg:grid-cols-[minmax(0,1.55fr)_minmax(19rem,0.85fr)]">
          <div class="space-y-5">
            <ChartCard class="overflow-hidden rounded-6 !p-0">
              <div class="relative h-56 overflow-hidden bg-gradient-to-br from-surface-blue-8 to-surface-gray-9 sm:h-72">
                <img
                  v-if="eventData.cover_image"
                  :src="eventData.cover_image"
                  :alt="eventData.event_title"
                  class="size-full object-cover"
                />
                <div v-else class="grid size-full place-items-center text-white/70">
                  <Icon icon="lucide-sparkles" class="size-16" />
                </div>
                <div class="pointer-events-none absolute inset-0 bg-gradient-to-t from-surface-gray-9/80 via-transparent to-transparent"></div>
                <div class="absolute inset-x-5 bottom-5 flex flex-wrap items-end justify-between gap-3 sm:inset-x-7 sm:bottom-7">
                  <div>
                    <div class="mb-3 flex flex-wrap gap-2">
                      <Badge label="Published" theme="green" variant="subtle" />
                      <Badge
                        v-if="eventData.event_category"
                        :label="eventData.event_category"
                        theme="blue"
                        variant="subtle"
                      />
                    </div>
                    <h1 class="text-2xl font-semibold leading-tight text-white sm:text-4xl">
                      {{ eventData.event_title }}
                    </h1>
                  </div>
                  <Badge
                    v-if="eventData.start_date"
                    :label="formatDate(eventData.start_date)"
                    theme="gray"
                    variant="subtle"
                  />
                </div>
              </div>

              <div class="space-y-6 p-5 sm:p-7">
                <div>
                  <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                    About this event
                  </p>
                  <div
                    v-if="eventData.description"
                    class="event-description mt-3 text-sm leading-7 text-ink-gray-6"
                    v-html="eventData.description"
                  />
                  <p v-else class="mt-3 text-sm leading-6 text-ink-gray-6">
                    More information about this event will be available soon.
                  </p>
                </div>

                <div class="grid gap-3 border-t border-outline-gray-1 pt-5 sm:grid-cols-2">
                  <div class="detail-tile">
                    <Icon icon="lucide-map-pin" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Venue</p>
                      <p class="detail-value">{{ eventData.venue || 'Not announced' }}</p>
                    </div>
                  </div>
                  <div class="detail-tile">
                    <Icon icon="lucide-map" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Address</p>
                      <p class="detail-value">{{ eventData.venue_address || 'Not announced' }}</p>
                    </div>
                  </div>
                  <div class="detail-tile">
                    <Icon icon="lucide-calendar-days" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Starts</p>
                      <p class="detail-value">
                        {{ formatDate(eventData.start_date) }} · {{ formatTime(eventData.start_time) }}
                      </p>
                    </div>
                  </div>
                  <div class="detail-tile">
                    <Icon icon="lucide-calendar-check" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Ends</p>
                      <p class="detail-value">
                        {{ formatDate(eventData.end_date) }} · {{ formatTime(eventData.end_time) }}
                      </p>
                    </div>
                  </div>
                  <div class="detail-tile">
                    <Icon icon="lucide-user-round" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Organizer</p>
                      <p class="detail-value">{{ eventData.organizer || 'Not specified' }}</p>
                    </div>
                  </div>
                  <div class="detail-tile">
                    <Icon icon="lucide-users-round" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Attendee limit</p>
                      <p class="detail-value">
                        {{ eventData.maximum_attendees ?? 'Not specified' }}
                      </p>
                    </div>
                  </div>
                  <div v-if="eventData.registration_deadline" class="detail-tile sm:col-span-2">
                    <Icon icon="lucide-hourglass" class="size-4 shrink-0 text-ink-blue-6" />
                    <div class="min-w-0">
                      <p class="detail-label">Registration deadline</p>
                      <p class="detail-value">{{ formatDate(eventData.registration_deadline) }}</p>
                    </div>
                  </div>
                </div>
              </div>
            </ChartCard>

            <ChartCard class="space-y-4">
              <div class="flex items-center gap-3">
                <span class="grid size-9 place-items-center rounded-lg bg-surface-violet-2 text-ink-violet-7">
                  <Icon icon="lucide-package-plus" class="size-4" />
                </span>
                <div>
                  <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                    Extras
                  </p>
                  <h2 class="text-lg font-semibold text-ink-gray-9">Optional add-ons</h2>
                </div>
              </div>

              <div v-if="bookingOptions.loading" class="space-y-3" role="status">
                <div v-for="row in 2" :key="row" class="h-20 animate-pulse rounded-4 bg-surface-gray-1"></div>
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
              <div v-else-if="addonList.length" class="space-y-3">
                <ChartCard
                  v-for="addon in addonList"
                  :key="addon.name"
                  class="flex items-start justify-between gap-4"
                >
                  <div class="min-w-0">
                    <h3 class="font-medium text-ink-gray-9">{{ addon.addon_name }}</h3>
                    <p v-if="addon.addon_description" class="mt-1 text-sm leading-5 text-ink-gray-6">
                      {{ addon.addon_description }}
                    </p>
                    <Badge
                      class="mt-3"
                      :label="`${addon.available_stock} in stock`"
                      :theme="addon.available_stock > 0 ? 'green' : 'red'"
                      variant="subtle"
                    />
                  </div>
                  <strong class="shrink-0 text-base font-semibold text-ink-gray-9">
                    {{ formatPrice(addon.addon_price) }}
                  </strong>
                </ChartCard>
              </div>
              <p v-else class="rounded-4 bg-surface-gray-1 px-4 py-5 text-sm text-ink-gray-6">
                No optional add-ons are available for this event.
              </p>
            </ChartCard>
          </div>

          <aside class="space-y-5 lg:sticky lg:top-5">
            <ChartCard class="space-y-4">
              <div class="flex items-center gap-3">
                <span class="grid size-9 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
                  <Icon icon="lucide-ticket" class="size-4" />
                </span>
                <div>
                  <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                    Admission
                  </p>
                  <h2 class="text-lg font-semibold text-ink-gray-9">Available tickets</h2>
                </div>
              </div>

              <div v-if="bookingOptions.loading" class="space-y-3" role="status">
                <div v-for="row in 2" :key="row" class="h-24 animate-pulse rounded-4 bg-surface-gray-1"></div>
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
              <div v-else-if="ticketList.length" class="space-y-3">
                <ChartCard
                  v-for="ticket in ticketList"
                  :key="ticket.name"
                  class="space-y-3"
                >
                  <div class="flex items-start justify-between gap-3">
                    <div class="min-w-0">
                      <h3 class="font-medium text-ink-gray-9">{{ ticket.ticket_name }}</h3>
                      <p v-if="ticket.ticket_description" class="mt-1 text-sm leading-5 text-ink-gray-6">
                        {{ ticket.ticket_description }}
                      </p>
                    </div>
                    <strong class="shrink-0 text-base font-semibold text-ink-gray-9">
                      {{ formatPrice(ticket.ticket_price) }}
                    </strong>
                  </div>
                  <div class="flex flex-wrap gap-2">
                    <Badge
                      :label="`Capacity ${ticket.ticket_capacity}`"
                      theme="gray"
                      variant="subtle"
                    />
                    <Badge
                      :label="ticket.available_tickets > 0
                        ? `${ticket.available_tickets} available`
                        : 'Sold out'"
                      :theme="ticket.available_tickets > 0 ? 'green' : 'red'"
                      variant="subtle"
                    />
                  </div>
                </ChartCard>
              </div>
              <p v-else class="rounded-4 bg-surface-gray-1 px-4 py-5 text-sm text-ink-gray-6">
                No tickets are available for this event yet.
              </p>
            </ChartCard>

            <ChartCard class="!border-0 !bg-surface-gray-9 text-white">
              <div class="flex items-start gap-3">
                <span class="grid size-10 shrink-0 place-items-center rounded-lg bg-surface-gray-7">
                  <Icon icon="lucide-sparkles" class="size-5 text-ink-amber-3" />
                </span>
                <div>
                  <h2 class="text-lg font-semibold text-white">Ready to join?</h2>
                  <p class="mt-1 text-sm leading-6 text-ink-gray-3">
                    Book your ticket to reserve a place at {{ eventData.event_title }}.
                  </p>
                </div>
              </div>
              <Button
                label="Book a ticket"
                icon-right="lucide-arrow-right"
                size="lg"
                class="mt-5 w-full"
                @click="router.push(`/book-ticket/${encodeURIComponent(eventName)}`)"
              />
            </ChartCard>
          </aside>
        </div>
      </template>
    </main>
  </div>
</template>

<style scoped>
.detail-tile {
  display: flex;
  min-width: 0;
  align-items: flex-start;
  gap: 0.75rem;
  border-radius: 0.75rem;
  background: var(--surface-gray-1);
  padding: 1rem;
}

.detail-label {
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-gray-5);
}

.detail-value {
  margin-top: 0.25rem;
  overflow-wrap: anywhere;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--ink-gray-8);
}

.event-description :deep(p) {
  margin: 0 0 0.75rem;
}

.event-description :deep(p:last-child) {
  margin-bottom: 0;
}
</style>
