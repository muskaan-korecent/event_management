<script setup lang="ts">
import { Alert, Badge, Button, Icon, TextInput, createResource } from 'frappe-ui'
import { ChartCard } from 'frappe-ui/charts'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const searchQuery = ref('')

interface Event {
  name: string
  event_title: string
  description?: string
  venue?: string
  start_date?: string
  start_time?: string
  cover_image?: string
}

const events = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_published_events',
  auto: true,
})

const eventList = computed(() => (events.data || []) as Event[])
const normalizedSearch = computed(() => searchQuery.value.trim().toLowerCase())
const filteredEvents = computed(() => {
  if (!normalizedSearch.value) return eventList.value

  return eventList.value.filter((event) => {
    const searchableText = [
      event.event_title,
      plainDescription(event.description),
      event.venue,
    ].join(' ').toLowerCase()

    return searchableText.includes(normalizedSearch.value)
  })
})
const eventsError = computed(() => {
  const error = events.error
  return error instanceof Error ? error.message : 'Unable to load events.'
})

function plainDescription(description?: string) {
  return description?.replace(/<[^>]*>/g, '').trim() || ''
}

function formatDate(date?: string) {
  if (!date) return 'Date to be announced'

  const parsedDate = new Date(`${date}T00:00:00`)
  if (Number.isNaN(parsedDate.getTime())) return 'Date to be announced'

  return parsedDate.toLocaleDateString('en-IN', {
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

  return parsedTime.toLocaleTimeString('en-IN', {
    hour: 'numeric',
    minute: '2-digit',
  })
}

function openEvent(event: Event) {
  router.push(`/event/${encodeURIComponent(event.name)}`)
}

function scrollToEvents() {
  document.getElementById('events')?.scrollIntoView({ behavior: 'smooth' })
}
</script>

<template>
  <div class="min-h-full bg-surface-gray-1">
    <header class="relative overflow-hidden bg-surface-gray-9 text-white">
      <div class="pointer-events-none absolute -right-24 -top-56 size-[34rem] rounded-full border border-outline-gray-7/40 shadow-[0_0_0_52px_rgba(255,255,255,0.025),0_0_0_104px_rgba(255,255,255,0.02)]"></div>
      <div class="pointer-events-none absolute -bottom-48 left-1/3 size-96 rounded-full bg-surface-blue-7/20 blur-3xl"></div>

      <div class="relative mx-auto max-w-7xl px-4 pb-14 pt-5 sm:px-6 sm:pb-20 lg:px-8">
        <nav class="flex flex-wrap items-center justify-between gap-4">
          <div class="flex items-center gap-3">
            <span class="grid size-10 place-items-center rounded-xl bg-surface-gray-7 text-white">
              <Icon icon="lucide-calendar-days" class="size-5" />
            </span>
            <div>
              <p class="text-xs font-medium uppercase tracking-[0.16em] text-ink-gray-4">
                Event Management
              </p>
              <p class="text-sm font-semibold text-white">Attendee portal</p>
            </div>
          </div>

          <div class="flex items-center gap-2">
            <Button
              label="My registrations"
              icon-left="lucide-ticket-check"
              variant="outline"
              theme="gray"
              @click="router.push('/my-registrations')"
            />
            <Button
              label="Refresh"
              icon-left="lucide-refresh-cw"
              variant="ghost"
              theme="gray"
              :loading="events.loading"
              @click="events.reload()"
            />
          </div>
        </nav>

        <div class="mt-14 max-w-2xl sm:mt-20">
          <Badge label="Discover something new" theme="blue" variant="subtle" />
          <h1 class="mt-5 text-4xl font-semibold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
            Make room for your next great experience.
          </h1>
          <p class="mt-5 max-w-xl text-base leading-7 text-ink-gray-3 sm:text-lg">
            Find inspiring gatherings, meet your people, and make the moments worth remembering.
          </p>
          <div class="mt-8 flex flex-wrap items-center gap-3">
            <Button
              label="Explore events"
              icon-right="lucide-arrow-down"
              size="lg"
              @click="scrollToEvents"
            />
            <span class="flex items-center gap-2 text-sm text-ink-gray-3">
              <Icon icon="lucide-sparkles" class="size-4 text-ink-amber-3" />
              {{ eventList.length }} {{ eventList.length === 1 ? 'published event' : 'published events' }}
            </span>
          </div>
        </div>
      </div>
    </header>

    <main id="events" class="mx-auto max-w-7xl space-y-7 px-4 py-8 sm:px-6 sm:py-10 lg:px-8">
      <section class="flex flex-col gap-5 md:flex-row md:items-end md:justify-between">
        <div>
          <Badge label="The calendar" theme="blue" variant="subtle" />
          <h2 class="mt-2 text-2xl font-semibold tracking-tight text-ink-gray-9 sm:text-3xl">
            Find your next event
          </h2>
          <p class="mt-2 max-w-xl text-sm leading-6 text-ink-gray-6 sm:text-base">
            Browse the latest experiences and find the one that feels right for you.
          </p>
        </div>

        <div class="flex w-full flex-col gap-2 sm:flex-row md:w-auto">
          <TextInput
            v-model="searchQuery"
            label="Search events"
            placeholder="Search by name, venue, or details"
            type="search"
            size="md"
            variant="outline"
            class="w-full sm:w-80"
          >
            <template #prefix>
              <Icon icon="lucide-search" class="size-4" />
            </template>
          </TextInput>
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            :loading="events.loading"
            class="self-end sm:self-auto"
            @click="events.reload()"
          />
        </div>
      </section>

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

      <template v-else-if="events.loading && eventList.length === 0">
        <section class="grid gap-5 lg:grid-cols-2" aria-label="Loading events" aria-busy="true">
          <div
            v-for="card in 3"
            :key="card"
            class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base"
          >
            <div class="h-52 animate-pulse bg-surface-gray-2"></div>
            <div class="space-y-4 p-5">
              <div class="h-5 w-2/3 animate-pulse rounded bg-surface-gray-2"></div>
              <div class="h-4 w-full animate-pulse rounded bg-surface-gray-2"></div>
              <div class="h-4 w-1/2 animate-pulse rounded bg-surface-gray-2"></div>
            </div>
          </div>
        </section>
        <span class="sr-only">Loading published events</span>
      </template>

      <template v-else-if="eventList.length === 0">
        <section class="rounded-6 border border-outline-gray-1 bg-surface-base px-6 py-16 text-center sm:px-10">
          <span class="mx-auto grid size-14 place-items-center rounded-2xl bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-calendar-heart" class="size-7" />
          </span>
          <h3 class="mt-5 text-lg font-semibold text-ink-gray-9">Nothing on the calendar just yet</h3>
          <p class="mx-auto mt-2 max-w-md text-sm leading-6 text-ink-gray-6">
            There are no published events at the moment. Check back soon to see what's coming up.
          </p>
          <Button
            label="Check again"
            icon-left="lucide-refresh-cw"
            class="mt-5"
            :loading="events.loading"
            @click="events.reload()"
          />
        </section>
      </template>

      <template v-else-if="filteredEvents.length === 0">
        <section class="rounded-6 border border-outline-gray-1 bg-surface-base px-6 py-16 text-center sm:px-10">
          <span class="mx-auto grid size-14 place-items-center rounded-2xl bg-surface-gray-2 text-ink-gray-6">
            <Icon icon="lucide-search-x" class="size-7" />
          </span>
          <h3 class="mt-5 text-lg font-semibold text-ink-gray-9">No events match that search</h3>
          <p class="mt-2 text-sm text-ink-gray-6">
            Try a different event name, venue, or keyword.
          </p>
          <Button
            label="Clear search"
            variant="outline"
            class="mt-5"
            @click="searchQuery = ''"
          />
        </section>
      </template>

      <template v-else>
        <section aria-label="Published events" class="space-y-4">
          <div class="flex flex-wrap items-end justify-between gap-3">
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Discover</p>
              <h2 class="mt-1 text-xl font-semibold text-ink-gray-9">
                Published events
              </h2>
            </div>
            <Badge
              :label="`${filteredEvents.length} ${filteredEvents.length === 1 ? 'event' : 'events'} found`"
              theme="gray"
            />
          </div>

          <div class="event-grid">
            <ChartCard
              v-for="event in filteredEvents"
              :key="event.name"
              class="group flex h-full flex-col overflow-hidden rounded-6 !p-0 transition duration-200 hover:-translate-y-1 hover:shadow-lg"
            >
                <div class="relative h-48 overflow-hidden bg-gradient-to-br from-surface-blue-8 to-surface-gray-9">
                  <img
                    v-if="event.cover_image"
                    :src="event.cover_image"
                    :alt="event.event_title"
                    class="size-full object-cover transition duration-300 group-hover:scale-105"
                  />
                  <div v-else class="grid size-full place-items-center text-white/70">
                    <Icon icon="lucide-sparkles" class="size-10" />
                  </div>
                  <div class="absolute left-4 top-4">
                    <Badge label="Published" theme="green" variant="subtle" />
                  </div>
                </div>

                <div class="flex flex-1 flex-col p-5">
                  <h3 class="text-lg font-semibold leading-snug text-ink-gray-9">
                    {{ event.event_title }}
                  </h3>
                  <p class="mt-2 line-clamp-2 min-h-12 text-sm leading-6 text-ink-gray-6">
                    {{ plainDescription(event.description) || 'Explore the event details and plan your visit.' }}
                  </p>

                  <div class="mt-4 space-y-2 border-t border-outline-gray-1 pt-4 text-sm text-ink-gray-6">
                    <div class="flex items-center gap-2">
                      <Icon icon="lucide-calendar-days" class="size-4 shrink-0 text-ink-gray-5" />
                      <span>{{ formatDate(event.start_date) }}</span>
                    </div>
                    <div class="flex items-center gap-2">
                      <Icon icon="lucide-map-pin" class="size-4 shrink-0 text-ink-gray-5" />
                      <span class="truncate">{{ event.venue || 'Venue to be announced' }}</span>
                    </div>
                  </div>

                  <Button
                    label="View event details"
                    icon-right="lucide-arrow-right"
                    variant="outline"
                    class="mt-5 w-full justify-between"
                    @click="openEvent(event)"
                  />
                </div>
            </ChartCard>
          </div>
        </section>
      </template>
    </main>

    <footer class="border-t border-outline-gray-1 bg-surface-base px-4 py-5 text-center text-xs text-ink-gray-5">
      Find your next experience with Event Management.
    </footer>
  </div>
</template>

<style scoped>
.event-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr));
  gap: 1rem;
}
</style>
