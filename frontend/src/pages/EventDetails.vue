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
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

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
  unlimited_attendees?: boolean
}

interface Ticket {
  name: string
  ticket_name: string
  ticket_price: number
  ticket_capacity: number
  unlimited_capacity: boolean
  available_tickets: number | null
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
    ticketList.value.every(
      (ticket) => !ticket.unlimited_capacity && (ticket.available_tickets ?? 0) <= 0,
    ),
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
      value: data.unlimited_attendees
        ? 'Unlimited'
        : String(data.maximum_attendees ?? 'Not specified'),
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
  <div class="min-h-screen bg-surface-base text-ink-gray-8">
    <PageHeader>
      <PageHeaderTitle :title="eventData?.event_title || 'Event details'" />
      <div class="flex items-center gap-2">
        <Button
          label="Refresh"
          icon-left="lucide-refresh-cw"
          variant="ghost"
          theme="gray"
          :loading="event.loading"
          @click="event.reload()"
        />
        <Button
          label="Back to events"
          icon-left="lucide-arrow-left"
          variant="outline"
          theme="gray"
          @click="router.push('/events')"
        />
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-[940px] space-y-5 px-3 pb-10 pt-5 sm:px-5">
      <!-- Loading -->
      <div
        v-if="event.loading"
        role="status"
        aria-busy="true"
        class="flex items-center gap-2 py-10 text-sm text-ink-gray-5"
      >
        <Spinner class="size-4" />
        Loading event details…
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
      <div v-else class="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <!-- Left column -->
        <div class="min-w-0 space-y-6">
          <section class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base">
            <div class="relative aspect-[16/6] bg-surface-gray-1">
              <img
                v-if="eventData.cover_image"
                :src="eventData.cover_image"
                :alt="eventData.event_title"
                class="size-full object-cover"
              />
              <div v-else class="flex size-full items-center justify-center text-ink-gray-4">
                <Icon icon="lucide-image" class="size-8" />
              </div>
            </div>

            <div class="space-y-5 p-4 sm:p-5">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div class="space-y-2">
                  <div class="flex flex-wrap items-center gap-2">
                    <Badge label="Published" theme="green" variant="subtle" />
                    <Badge
                      v-if="eventData.event_category"
                      :label="eventData.event_category"
                      theme="blue"
                      variant="subtle"
                    />
                  </div>
                  <h1 class="text-2xl-semibold text-ink-gray-9">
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

              <div class="space-y-3 border-t border-outline-gray-1 pt-5">
                <h2 class="text-lg-semibold text-ink-gray-9">
                  About this event
                </h2>
                <div
                  v-if="eventData.description"
                  class="event-description text-p-sm text-ink-gray-7"
                  v-html="eventData.description"
                />
                <p v-else class="text-p-sm text-ink-gray-6">
                  More information about this event will be available soon.
                </p>
              </div>

              <div class="space-y-3 border-t border-outline-gray-1 pt-5">
                <h2 class="text-lg-semibold text-ink-gray-9">Event details</h2>
                <List :columns="['minmax(0,1fr)']" class="list-row-px-3">
                  <ListRows :items="detailItems" v-slot="{ item }">
                    <ListRow :value="item.label">
                      <ListCell class="gap-3 py-2.5">
                        <span class="flex size-8 shrink-0 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6">
                          <Icon :icon="item.icon" class="size-4" />
                        </span>
                        <div class="min-w-0">
                          <p class="text-xs text-ink-gray-5">{{ item.label }}</p>
                          <p class="mt-0.5 break-words text-sm-medium text-ink-gray-8">
                            {{ item.value }}
                          </p>
                        </div>
                      </ListCell>
                    </ListRow>
                  </ListRows>
                </List>
              </div>
            </div>
          </section>

          <!-- Add-ons -->
          <section class="space-y-3 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div class="flex items-center justify-between gap-3">
              <div class="flex items-center gap-3">
                <span class="flex size-9 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6">
                  <Icon icon="lucide-package-plus" class="size-4" />
                </span>
                <div>
                  <h2 class="text-lg-semibold text-ink-gray-9">Optional add-ons</h2>
                  <p class="mt-0.5 text-xs text-ink-gray-5">Extras available with your booking</p>
                </div>
              </div>
              <Badge
                v-if="addonList.length"
                :label="String(addonList.length)"
                theme="gray"
                variant="subtle"
                size="sm"
              />
            </div>

            <div v-if="bookingOptions.loading" role="status" aria-busy="true" class="flex items-center gap-2 py-4 text-sm text-ink-gray-5">
              <Spinner class="size-4" />
              Loading add-ons…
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

            <List v-else-if="addonList.length" :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
              <ListRows :items="addonList" v-slot="{ item: addon }">
                <ListRow :value="addon.name">
                  <ListCell>
                    <div class="min-w-0 space-y-1 py-2">
                      <p class="text-sm-medium text-ink-gray-9">{{ addon.addon_name }}</p>
                      <p v-if="addon.addon_description" class="text-sm text-ink-gray-6">
                        {{ addon.addon_description }}
                      </p>
                      <Badge
                        :label="addon.available_stock > 0 ? `${addon.available_stock} in stock` : 'Out of stock'"
                        :theme="addon.available_stock > 0 ? 'green' : 'red'"
                        variant="subtle"
                      />
                    </div>
                  </ListCell>
                  <ListCell class="justify-end">
                    <span class="text-sm-medium text-ink-gray-9">
                      {{ formatPrice(addon.addon_price) }}
                    </span>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>

            <p v-else class="text-sm text-ink-gray-6">
              No optional add-ons are available for this event.
            </p>
          </section>
        </div>

        <!-- Right column -->
        <aside class="min-w-0 space-y-5 lg:sticky lg:top-20 lg:self-start">
          <!-- Tickets -->
          <section class="space-y-3 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
            <div class="flex items-center justify-between gap-3">
              <div class="flex items-center gap-3">
                <span class="flex size-9 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6">
                  <Icon icon="lucide-ticket" class="size-4" />
                </span>
                <div>
                  <h2 class="text-lg-semibold text-ink-gray-9">Available tickets</h2>
                  <p class="mt-0.5 text-xs text-ink-gray-5">Choose a ticket to continue</p>
                </div>
              </div>
              <Badge
                v-if="ticketList.length"
                :label="String(ticketList.length)"
                theme="gray"
                variant="subtle"
                size="sm"
              />
            </div>

            <div v-if="bookingOptions.loading" role="status" aria-busy="true" class="flex items-center gap-2 py-4 text-sm text-ink-gray-5">
              <Spinner class="size-4" />
              Loading tickets…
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

            <List v-else-if="ticketList.length" :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
              <ListRows :items="ticketList" v-slot="{ item: ticket }">
                <ListRow :value="ticket.name">
                  <ListCell>
                    <div class="min-w-0 space-y-2 py-2">
                      <div class="space-y-1">
                        <p class="text-sm-medium text-ink-gray-9">{{ ticket.ticket_name }}</p>
                        <p v-if="ticket.ticket_description" class="text-sm text-ink-gray-6">
                          {{ ticket.ticket_description }}
                        </p>
                      </div>
                      <div class="flex flex-wrap gap-2">
                        <Badge
                          :label="ticket.unlimited_capacity ? 'Unlimited capacity' : `Capacity ${ticket.ticket_capacity}`"
                          theme="gray"
                          variant="subtle"
                        />
                        <Badge
                          :label="ticket.unlimited_capacity
                            ? 'Unlimited availability'
                            : (ticket.available_tickets ?? 0) > 0
                              ? `${ticket.available_tickets} available`
                              : 'Sold out'"
                          :theme="ticket.unlimited_capacity || (ticket.available_tickets ?? 0) > 0 ? 'green' : 'red'"
                          variant="subtle"
                        />
                      </div>
                    </div>
                  </ListCell>
                  <ListCell class="justify-end">
                    <span class="text-sm-medium text-ink-gray-9">
                      {{ formatPrice(ticket.ticket_price) }}
                    </span>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>

            <p v-else class="text-sm text-ink-gray-6">
              No tickets are available for this event yet.
            </p>
          </section>

          <!-- Booking CTA -->
          <section class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4">
            <div class="flex items-start gap-3">
              <span class="flex size-9 shrink-0 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6">
                <Icon icon="lucide-sparkles" class="size-4" />
              </span>
              <div>
                <h2 class="text-lg-semibold text-ink-gray-9">Ready to join?</h2>
                <p class="mt-1.5 text-p-sm text-ink-gray-6">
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
  color: var(--ink-blue-link);
  text-decoration: underline;
}
</style>