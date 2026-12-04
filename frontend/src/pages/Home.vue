<script setup lang="ts">
import { Alert, Button, Checkbox, Icon, TextInput, createResource } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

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

function initials(title: string) {
  return (
    title
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((w) => w[0]?.toUpperCase())
      .join('') || 'EV'
  )
}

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
const venueCount = computed(
  () => new Set(eventList.value.map((e) => e.venue).filter(Boolean)).size,
)

const filters = computed(() => [
  { value: 'all' as Filter, label: 'All', count: eventList.value.length },
  { value: 'upcoming' as Filter, label: 'Upcoming', count: upcomingCount.value },
  { value: 'past' as Filter, label: 'Past', count: pastCount.value },
])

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

const nextEvent = computed(() =>
  eventList.value
    .filter((e) => e.start_date && !isPast(e))
    .sort((a, b) => (a.start_date as string).localeCompare(b.start_date as string))[0],
)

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

function dateChip(date?: string) {
  const parsed = parseDate(date)
  if (!parsed) return null
  return {
    month: parsed.toLocaleDateString('en-IN', { month: 'short' }).toUpperCase(),
    day: parsed.getDate(),
  }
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
  if (diff === 0) return { label: 'Today', cls: 'bg-[#16A34A] text-white' }
  if (diff === 1) return { label: 'Tomorrow', cls: 'bg-[#2563EB] text-white' }
  if (diff > 1 && diff <= 7) return { label: `In ${diff} days`, cls: 'bg-[#2563EB] text-white' }
  if (diff < 0) return { label: 'Ended', cls: 'bg-[#E5E7EB] text-[#4B5563]' }
  return { label: 'Upcoming', cls: 'bg-white text-[#1F2937] border border-[#E5E7EB]' }
}

function openEvent(event: Event) {
  router.push(`/event/${encodeURIComponent(event.name)}`)
}

function scrollToEvents() {
  document.getElementById('events')?.scrollIntoView({ behavior: 'smooth' })
}

function resetFilters() {
  searchQuery.value = ''
  activeFilter.value = 'all'
  showOnlyWithVenue.value = false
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
          <Button
            variant="ghost"
            theme="gray"
            icon="lucide-refresh-cw"
            :loading="events.loading"
            @click="events.reload()"
          />
          <Button
            label="My registrations"
            icon-left="lucide-ticket-check"
            variant="solid"
            theme="gray"
            @click="router.push('/my-registrations')"
          />
        </div>
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 space-y-10 px-4 py-8 sm:px-6">
      <!-- Hero -->
      <section class="overflow-hidden rounded-[16px] bg-[#0F172A] text-white">
        <div class="grid gap-8 p-7 sm:p-10 lg:grid-cols-[1.4fr_1fr] lg:items-center">
          <div class="space-y-5">
            <span
              class="inline-flex items-center gap-1.5 rounded-full bg-[#1E293B] px-3 py-1 text-xs font-medium text-[#93C5FD]"
            >
              <span class="h-1.5 w-1.5 rounded-full bg-[#60A5FA]" />
              {{ upcomingCount }} upcoming {{ upcomingCount === 1 ? 'event' : 'events' }}
            </span>
            <h1 class="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
              Make room for your next
              <span class="text-[#60A5FA]">great experience.</span>
            </h1>
            <p class="max-w-lg text-[15px] leading-7 text-[#94A3B8]">
              Find inspiring gatherings, meet your people, and make the moments worth
              remembering.
            </p>
            <div class="flex flex-wrap items-center gap-3 pt-1">
              <button
                class="inline-flex h-10 items-center gap-2 rounded-[8px] bg-white px-4 text-sm font-medium text-[#0F172A] transition-colors hover:bg-[#E2E8F0]"
                @click="scrollToEvents"
              >
                Explore events
                <Icon icon="lucide-arrow-down" class="h-4 w-4" />
              </button>
              <button
                class="inline-flex h-10 items-center gap-2 rounded-[8px] border border-[#334155] px-4 text-sm font-medium text-white transition-colors hover:bg-[#1E293B]"
                @click="router.push('/my-registrations')"
              >
                <Icon icon="lucide-ticket-check" class="h-4 w-4" />
                My registrations
              </button>
            </div>
          </div>

          <!-- Next up -->
          <div class="rounded-[12px] border border-[#1E293B] bg-[#111C33] p-5">
            <p class="mb-4 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#64748B]">
              Next up
            </p>

            <div v-if="events.loading && !eventList.length" class="animate-pulse space-y-3">
              <div class="h-5 w-3/4 rounded bg-[#1E293B]" />
              <div class="h-3 w-1/2 rounded bg-[#1E293B]" />
            </div>

            <button
              v-else-if="nextEvent"
              class="group -m-2 flex w-full items-center gap-4 rounded-[10px] p-2 text-left transition-colors hover:bg-[#1E293B]"
              @click="openEvent(nextEvent)"
            >
              <div
                class="flex h-14 w-14 shrink-0 flex-col items-center justify-center rounded-[10px] bg-[#2563EB]"
              >
                <span class="text-[10px] font-semibold tracking-wider text-[#BFDBFE]">
                  {{ dateChip(nextEvent.start_date)?.month }}
                </span>
                <span class="text-xl font-bold leading-none">
                  {{ dateChip(nextEvent.start_date)?.day }}
                </span>
              </div>
              <div class="min-w-0 flex-1">
                <p class="truncate font-semibold">{{ nextEvent.event_title }}</p>
                <p class="mt-0.5 truncate text-sm text-[#94A3B8]">
                  {{ nextEvent.venue || 'Venue to be announced' }}
                  <template v-if="formatTime(nextEvent.start_time)">
                    · {{ formatTime(nextEvent.start_time) }}
                  </template>
                </p>
              </div>
              <Icon
                icon="lucide-arrow-right"
                class="h-4 w-4 text-[#64748B] transition-transform group-hover:translate-x-0.5 group-hover:text-white"
              />
            </button>

            <p v-else class="text-sm text-[#94A3B8]">No upcoming events scheduled yet.</p>

            <div class="mt-5 grid grid-cols-3 gap-3 border-t border-[#1E293B] pt-5">
              <div>
                <p class="text-2xl font-semibold">{{ eventList.length }}</p>
                <p class="text-xs text-[#64748B]">Published</p>
              </div>
              <div>
                <p class="text-2xl font-semibold text-[#60A5FA]">{{ upcomingCount }}</p>
                <p class="text-xs text-[#64748B]">Upcoming</p>
              </div>
              <div>
                <p class="text-2xl font-semibold">{{ venueCount }}</p>
                <p class="text-xs text-[#64748B]">Venues</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div id="events" class="scroll-mt-20 space-y-5">
        <!-- Section heading -->
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 class="text-xl font-semibold text-[#111827]">Browse events</h2>
            <p class="mt-0.5 text-sm text-[#6B7280]">
              Showing {{ filteredEvents.length }} of {{ eventList.length }}
              {{ eventList.length === 1 ? 'event' : 'events' }}
            </p>
          </div>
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

        <!-- Toolbar -->
        <section
          class="flex flex-col gap-3 rounded-[12px] border border-[#E5E7EB] bg-white p-3 shadow-sm lg:flex-row lg:items-center"
        >
          <div class="flex-1">
            <TextInput
              v-model="searchQuery"
              placeholder="Search by name, venue, or details"
              type="search"
              size="md"
              variant="subtle"
            >
              <template #prefix>
                <Icon icon="lucide-search" class="h-4 w-4 text-[#9CA3AF]" />
              </template>
            </TextInput>
          </div>

          <div class="flex flex-wrap items-center gap-3">
            <div class="inline-flex rounded-[8px] bg-[#F3F4F6] p-1">
              <button
                v-for="f in filters"
                :key="f.value"
                class="flex items-center gap-1.5 rounded-[6px] px-3 py-1.5 text-sm font-medium transition-colors"
                :class="
                  activeFilter === f.value
                    ? 'bg-white text-[#111827] shadow-sm'
                    : 'text-[#6B7280] hover:text-[#111827]'
                "
                @click="activeFilter = f.value"
              >
                {{ f.label }}
                <span
                  class="min-w-[20px] rounded-full px-1.5 text-center text-xs"
                  :class="
                    activeFilter === f.value
                      ? 'bg-[#2563EB] text-white'
                      : 'bg-[#E5E7EB] text-[#6B7280]'
                  "
                >
                  {{ f.count }}
                </span>
              </button>
            </div>

            <div class="hidden h-6 w-px bg-[#E5E7EB] sm:block" />
            <Checkbox v-model="showOnlyWithVenue" label="With venue only" size="sm" padded />
          </div>
        </section>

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

        <!-- Loading -->
        <template v-else-if="events.loading && eventList.length === 0">
          <section
            aria-label="Loading events"
            aria-busy="true"
            class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"
          >
            <div
              v-for="card in 6"
              :key="card"
              class="animate-pulse overflow-hidden rounded-[14px] border border-[#E5E7EB] bg-white"
            >
              <div class="aspect-[16/9] bg-[#F3F4F6]" />
              <div class="space-y-3 p-5">
                <div class="h-4 w-3/4 rounded bg-[#E5E7EB]" />
                <div class="h-3 w-full rounded bg-[#F3F4F6]" />
                <div class="h-3 w-2/3 rounded bg-[#F3F4F6]" />
                <div class="h-9 w-full rounded bg-[#F3F4F6]" />
              </div>
            </div>
          </section>
          <span class="sr-only">Loading published events</span>
        </template>

        <!-- No events published -->
        <div
          v-else-if="eventList.length === 0"
          class="flex flex-col items-center rounded-[14px] border border-dashed border-[#D1D5DB] bg-white px-6 py-16 text-center"
        >
          <span
            class="mb-4 flex h-14 w-14 items-center justify-center rounded-[12px] bg-[#EFF6FF]"
          >
            <Icon icon="lucide-calendar-x" class="h-7 w-7 text-[#2563EB]" />
          </span>
          <h3 class="text-base font-semibold text-[#111827]">No events published yet</h3>
          <p class="mb-5 mt-1 max-w-sm text-sm text-[#6B7280]">
            There are no published events at the moment. Check back soon to see what's coming
            up.
          </p>
          <Button
            label="Check again"
            icon-left="lucide-refresh-cw"
            variant="solid"
            theme="gray"
            :loading="events.loading"
            @click="events.reload()"
          />
        </div>

        <!-- No matches -->
        <div
          v-else-if="filteredEvents.length === 0"
          class="flex flex-col items-center rounded-[14px] border border-dashed border-[#D1D5DB] bg-white px-6 py-16 text-center"
        >
          <span
            class="mb-4 flex h-14 w-14 items-center justify-center rounded-[12px] bg-[#F1F5F9]"
          >
            <Icon icon="lucide-search-x" class="h-7 w-7 text-[#2563EB]" />
          </span>
          <h3 class="text-base font-semibold text-[#111827]">No events match your filters</h3>
          <p class="mb-5 mt-1 max-w-sm text-sm text-[#6B7280]">
            Try a different event name, venue, or keyword.
          </p>
          <Button label="Clear filters" variant="outline" theme="gray" @click="resetFilters" />
        </div>

        <!-- Event grid -->
        <section
          v-else
          aria-label="Published events"
          class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"
        >
          <article
            v-for="event in filteredEvents"
            :key="event.name"
            tabindex="0"
            class="group flex cursor-pointer flex-col overflow-hidden rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[#CBD5E1] hover:shadow-md focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
            @click="openEvent(event)"
            @keydown.enter="openEvent(event)"
          >
            <!-- Accent strip -->
            <div class="h-1 w-full" :class="isPast(event) ? 'bg-[#CBD5E1]' : 'bg-[#2563EB]'" />

            <!-- Cover -->
            <div class="relative aspect-[16/9] overflow-hidden border-b border-[#F1F5F9]">
              <img
                v-if="event.cover_image"
                :src="event.cover_image"
                :alt="event.event_title"
                class="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
                :class="{ 'opacity-60': isPast(event) }"
                loading="lazy"
              />
              <div
                v-else
                class="flex h-full w-full flex-col items-center justify-center gap-3 bg-[#F8FAFC]"
              >
                <span
                  class="flex h-16 w-16 items-center justify-center rounded-[14px] border border-[#E2E8F0] bg-white text-2xl font-semibold tracking-tight text-[#334155] shadow-sm"
                >
                  {{ initials(event.event_title) }}
                </span>
                <span
                  class="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#94A3B8]"
                >
                  {{ event.venue || 'Event' }}
                </span>
              </div>

              <span
                v-if="statusLabel(event)"
                class="absolute right-3 top-3 rounded-full px-2.5 py-1 text-xs font-semibold shadow-sm"
                :class="statusLabel(event)!.cls"
              >
                {{ statusLabel(event)!.label }}
              </span>
            </div>

            <!-- Body -->
            <div class="flex flex-1 flex-col gap-4 p-5">
              <div class="flex gap-3.5">
                <div
                  v-if="dateChip(event.start_date)"
                  class="flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-[10px] text-white"
                  :class="isPast(event) ? 'bg-[#9CA3AF]' : 'bg-[#2563EB]'"
                >
                  <span class="text-[10px] font-semibold tracking-wider opacity-80">
                    {{ dateChip(event.start_date)?.month }}
                  </span>
                  <span class="text-lg font-bold leading-none">
                    {{ dateChip(event.start_date)?.day }}
                  </span>
                </div>
                <div class="min-w-0 space-y-1">
                  <h3
                    class="line-clamp-1 text-base font-semibold text-[#111827] group-hover:text-[#2563EB]"
                  >
                    {{ event.event_title }}
                  </h3>
                  <p class="line-clamp-2 text-sm leading-5 text-[#6B7280]">
                    {{
                      plainDescription(event.description) ||
                      'Explore the event details and plan your visit.'
                    }}
                  </p>
                </div>
              </div>

              <div class="space-y-2.5 text-sm text-[#374151]">
                <div class="flex items-center gap-2.5">
                  <span
                    class="flex h-7 w-7 shrink-0 items-center justify-center rounded-[8px] bg-[#EFF6FF]"
                  >
                    <Icon icon="lucide-clock" class="h-3.5 w-3.5 text-[#2563EB]" />
                  </span>
                  <span class="truncate">
                    {{ formatDate(event.start_date) }}
                    <template v-if="formatTime(event.start_time)">
                      · {{ formatTime(event.start_time) }}
                    </template>
                  </span>
                </div>
                <div class="flex items-center gap-2.5">
                  <span
                    class="flex h-7 w-7 shrink-0 items-center justify-center rounded-[8px] bg-[#F1F5F9]"
                  >
                    <Icon icon="lucide-map-pin" class="h-3.5 w-3.5 text-[#2563EB]" />
                  </span>
                  <span class="truncate" :class="{ 'text-[#9CA3AF]': !event.venue }">
                    {{ event.venue || 'Venue to be announced' }}
                  </span>
                </div>
              </div>

              <div class="mt-auto pt-1">
                <button
                  class="flex h-10 w-full items-center justify-center gap-2 rounded-[8px] text-sm font-medium transition-colors"
                  :class="
                    isPast(event)
                      ? 'bg-[#F3F4F6] text-[#374151] hover:bg-[#E5E7EB]'
                      : 'bg-[#111827] text-white hover:bg-[#1F2937]'
                  "
                  @click.stop="openEvent(event)"
                >
                  {{ isPast(event) ? 'View details' : 'View event' }}
                  <Icon
                    icon="lucide-arrow-right"
                    class="h-4 w-4 transition-transform group-hover:translate-x-0.5"
                  />
                </button>
              </div>
            </div>
          </article>
        </section>
      </div>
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