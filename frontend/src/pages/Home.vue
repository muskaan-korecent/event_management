<script setup lang="ts">
import {
  Alert,
  Badge,
  Button,
  Checkbox,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Spinner,
  TabButtons,
  TextInput,
  createResource,
} from 'frappe-ui'
import type { TabButton } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

interface Event {
  name: string
  event_title: string
  description?: string
  venue?: string
  start_date?: string
  start_time?: string
  cover_image?: string
}

type Filter = 'all' | 'upcoming' | 'past'

const router = useRouter()
const searchQuery = ref('')
const activeFilter = ref<Filter>('all')
const showOnlyWithVenue = ref(false)

const events = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_published_events',
  auto: true,
})

const eventList = computed(() => (events.data || []) as Event[])
const normalizedSearch = computed(() => searchQuery.value.trim().toLowerCase())

function todayString() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

function isPast(event: Event) {
  return !!event.start_date && event.start_date < todayString()
}

const upcomingCount = computed(() => eventList.value.filter((e) => !isPast(e)).length)
const pastCount = computed(() => eventList.value.length - upcomingCount.value)
const filters = computed(() => [
  { value: 'all' as Filter, label: 'All', count: eventList.value.length },
  { value: 'upcoming' as Filter, label: 'Upcoming', count: upcomingCount.value },
  { value: 'past' as Filter, label: 'Past', count: pastCount.value },
])
const filterOptions = computed<TabButton[]>(() =>
  filters.value.map(({ value, label }) => ({ value, label })),
)

const hasActiveFilters = computed(
  () => !!normalizedSearch.value || activeFilter.value !== 'all' || showOnlyWithVenue.value,
)

const filteredEvents = computed(() => {
  return eventList.value
    .filter((event) => {
      if (activeFilter.value === 'upcoming' && isPast(event)) return false
      if (activeFilter.value === 'past' && !isPast(event)) return false
      if (showOnlyWithVenue.value && !event.venue) return false
      if (!normalizedSearch.value) return true

      const searchableText = [event.event_title, plainDescription(event.description), event.venue]
        .join(' ')
        .toLowerCase()

      return searchableText.includes(normalizedSearch.value)
    })
    .sort((a, b) => {
      const aPast = isPast(a)
      const bPast = isPast(b)
      if (aPast !== bPast) return aPast ? 1 : -1
      const aDate = a.start_date || '9999-12-31'
      const bDate = b.start_date || '9999-12-31'
      return aPast ? bDate.localeCompare(aDate) : aDate.localeCompare(bDate)
    })
})

const eventsError = computed(() => {
  const error = events.error
  return error instanceof Error ? error.message : 'Unable to load events.'
})

function plainDescription(description?: string) {
  return description?.replace(/<[^>]*>/g, '').replace(/&nbsp;/g, ' ').trim() || ''
}

function parseDate(date?: string) {
  if (!date) return null
  const parsed = new Date(`${date}T00:00:00`)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

function formatDate(date?: string) {
  const parsed = parseDate(date)
  if (!parsed) return 'Date to be announced'
  return parsed.toLocaleDateString('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function formatTime(time?: string) {
  if (!time) return ''
  const [hours, minutes] = time.split(':')
  if (hours === undefined || minutes === undefined) return time
  const parsedTime = new Date(2000, 0, 1, Number(hours), Number(minutes))
  if (Number.isNaN(parsedTime.getTime())) return time
  return parsedTime.toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })
}

function statusLabel(event: Event) {
  const parsed = parseDate(event.start_date)
  if (!parsed) return null
  const today = parseDate(todayString()) as Date
  const diff = Math.round((parsed.getTime() - today.getTime()) / 86400000)
  if (diff === 0) return { label: 'Today', theme: 'green' as const }
  if (diff === 1) return { label: 'Tomorrow', theme: 'blue' as const }
  if (diff > 1 && diff <= 7) return { label: `In ${diff} days`, theme: 'blue' as const }
  if (diff < 0) return { label: 'Ended', theme: 'gray' as const }
  return { label: 'Upcoming', theme: 'gray' as const }
}

function openEvent(event: Event) {
  window.location.assign(`/event_management/event/${encodeURIComponent(event.name)}`)
}

function resetFilters() {
  searchQuery.value = ''
  activeFilter.value = 'all'
  showOnlyWithVenue.value = false
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-8">
    <PageHeader>
      <PageHeaderTitle title="Events" />
      <div class="flex items-center gap-2">
        <Button
          variant="ghost"
          theme="gray"
          icon="lucide-refresh-cw"
          aria-label="Refresh events"
          :loading="events.loading"
          @click="events.reload()"
        />
        <Button
          label="My registrations"
          icon-left="lucide-ticket-check"
          variant="outline"
          theme="gray"
          @click="router.push('/my-registrations')"
        />
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-[940px] space-y-5 px-3 pb-10 pt-5 sm:px-5">
      <section>
        <h2 class="text-lg-semibold text-ink-gray-9">Browse events</h2>
        <p class="mt-1.5 text-sm text-ink-gray-5">
          Showing {{ filteredEvents.length }} of {{ eventList.length }}
          {{ eventList.length === 1 ? 'event' : 'events' }}
        </p>
      </section>

      <section class="space-y-3 rounded-6 border border-outline-gray-1 bg-surface-base p-4">
        <div class="flex flex-col gap-4 lg:flex-row lg:items-center">
          <div class="min-w-0 flex-1">
            <TextInput
              v-model="searchQuery"
              placeholder="Search events"
              type="search"
              size="md"
              variant="subtle"
            >
              <template #prefix>
                <Icon icon="lucide-search" class="size-4 text-ink-gray-4" />
              </template>
            </TextInput>
          </div>
          <Checkbox v-model="showOnlyWithVenue" label="With venue only" size="sm" padded />
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3">
          <TabButtons
            v-model="activeFilter"
            :options="filterOptions"
            variant="underline"
            size="sm"
            aria-label="Filter events"
          >
            <template #suffix="{ button }">
              <span class="text-xs text-ink-gray-5">
                {{ filters.find((filter) => filter.value === button.value)?.count ?? 0 }}
              </span>
            </template>
          </TabButtons>
          <Button
            v-if="hasActiveFilters"
            label="Clear filters"
            icon-left="lucide-x"
            variant="ghost"
            theme="gray"
            size="sm"
            @click="resetFilters"
          />
        </div>
      </section>

      <section aria-label="Published events" class="space-y-4">
        <!-- Error -->
        <Alert
          v-if="events.error"
          title="We couldn't load events"
          :description="eventsError"
          theme="red"
        >
          <template #actions>
            <Button
              label="Try again"
              icon-left="lucide-refresh-cw"
              size="sm"
              variant="outline"
              @click="events.reload()"
            />
          </template>
        </Alert>

        <div
          v-else-if="events.loading && eventList.length === 0"
          role="status"
          aria-busy="true"
          class="flex items-center gap-2 py-8 text-sm text-ink-gray-5"
        >
          <Spinner class="size-4" />
          Loading published events…
        </div>

        <Alert
          v-else-if="eventList.length === 0"
          title="No events published yet"
          description="There are no published events at the moment. Check back soon."
        >
          <template #actions>
            <Button
              label="Refresh"
              icon-left="lucide-refresh-cw"
              size="sm"
              variant="outline"
              :loading="events.loading"
              @click="events.reload()"
            />
          </template>
        </Alert>

        <Alert
          v-else-if="filteredEvents.length === 0"
          title="No events match your filters"
          description="Try a different search, or clear the selected filters."
        >
          <template #actions>
            <Button label="Clear filters" variant="outline" size="sm" @click="resetFilters" />
          </template>
        </Alert>

        <div v-else class="grid grid-cols-1 gap-5 md:grid-cols-2">
          <article
            v-for="event in filteredEvents"
            :key="event.name"
            class="group min-w-0 cursor-pointer overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base transition-shadow hover:shadow-sm"
            @click="openEvent(event)"
          >
            <div class="relative aspect-[16/6] bg-surface-gray-1">
              <img
                v-if="event.cover_image"
                :src="event.cover_image"
                :alt="event.event_title"
                loading="lazy"
                class="size-full object-cover"
              />
              <div v-else class="flex size-full items-center justify-center text-ink-gray-4">
                <Icon icon="lucide-image" class="size-8" />
              </div>
            </div>

            <div class="space-y-5 p-4 sm:p-5">
              <div class="space-y-2">
                <div class="flex flex-wrap items-center gap-2">
                  <Badge
                    v-if="statusLabel(event)"
                    :label="statusLabel(event)!.label"
                    :theme="statusLabel(event)!.theme"
                    variant="subtle"
                  />
                </div>
                <h3 class="text-lg-semibold text-ink-gray-9">{{ event.event_title }}</h3>
                <p v-if="plainDescription(event.description)" class="text-p-sm text-ink-gray-7">
                  {{ plainDescription(event.description) }}
                </p>
                <p v-else class="text-p-sm text-ink-gray-6">
                  More information about this event will be available soon.
                </p>
              </div>

              <div class="space-y-3 border-t border-outline-gray-1 pt-4">
                <div class="flex items-center gap-3">
                  <span
                    class="flex size-8 shrink-0 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6"
                  >
                    <Icon icon="lucide-calendar-days" class="size-4" />
                  </span>
                  <div class="min-w-0">
                    <p class="text-xs text-ink-gray-5">Date and time</p>
                    <p class="mt-0.5 text-sm-medium text-ink-gray-8">
                      {{ formatDate(event.start_date) }}
                      <template v-if="formatTime(event.start_time)">
                        · {{ formatTime(event.start_time) }}
                      </template>
                    </p>
                  </div>
                </div>
                <div class="flex items-center gap-3">
                  <span
                    class="flex size-8 shrink-0 items-center justify-center rounded-4 bg-surface-gray-2 text-ink-gray-6"
                  >
                    <Icon icon="lucide-map-pin" class="size-4" />
                  </span>
                  <div class="min-w-0">
                    <p class="text-xs text-ink-gray-5">Venue</p>
                    <p class="mt-0.5 truncate text-sm-medium text-ink-gray-8">
                      {{ event.venue || 'Venue to be announced' }}
                    </p>
                  </div>
                </div>
                <div class="flex justify-end border-t border-outline-gray-1 pt-4">
                  <Button
                    label="View details"
                    icon-right="lucide-arrow-right"
                    variant="outline"
                    theme="gray"
                    size="sm"
                    @click.stop="openEvent(event)"
                  />
                </div>
              </div>
            </div>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>