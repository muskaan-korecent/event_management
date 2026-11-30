<script setup>
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Icon,
  Select,
  createResource,
  toast,
} from 'frappe-ui'
import { BarChart, ChartCard, DonutChart, NumberCard } from 'frappe-ui/charts'
import { computed, ref, watch } from 'vue'

const selectedEvent = ref('')

const report = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_organizer_checkin_report',
  auto: true,
})

const data = computed(() => report.data || {})
const attendees = computed(() => data.value.attendees || [])

const eventOptions = computed(() => [
  { label: 'All my events', value: '' },
  ...(data.value.events || []).map(event => ({
    label: event.event_title,
    value: event.name,
  })),
])

const eventTitleByName = computed(() => new Map(
  (data.value.events || []).map(event => [event.name, event.event_title])
))

const attendanceBreakdown = computed(() => [
  {
    status: 'Checked In',
    count: Number(data.value.checked_in || 0),
  },
  {
    status: 'Not Checked In',
    count: Number(data.value.not_checked_in || 0),
  },
])

const eventAttendance = computed(() => {
  const grouped = new Map()

  for (const attendee of attendees.value) {
    const eventName = attendee.event || ''
    const eventTitle = eventTitleByName.value.get(eventName) || eventName || 'Unknown event'
    let row = grouped.get(eventName)

    if (!row) {
      row = {
        event: eventTitle,
        checked_in: 0,
        not_checked_in: 0,
      }
      grouped.set(eventName, row)
    }

    if (attendee.registration_status === 'Checked In') {
      row.checked_in += 1
    } else {
      row.not_checked_in += 1
    }
  }

  return [...grouped.values()].sort((a, b) => a.event.localeCompare(b.event))
})

const metrics = computed(() => [
  {
    key: 'registrations',
    title: 'Total registrations',
    value: Number(data.value.total_registrations || 0),
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: Number(data.value.checked_in || 0),
    iconClass: 'bg-surface-green-2 text-ink-green-7',
    progress: {
      value: Number(data.value.attendance_percentage || 0),
      color: 'var(--surface-green-7)',
    },
  },
  {
    key: 'pending',
    title: 'Not checked in',
    value: Number(data.value.not_checked_in || 0),
    iconClass: 'bg-surface-amber-2 text-ink-amber-7',
  },
  {
    key: 'attendance',
    title: 'Attendance rate',
    value: Number(data.value.attendance_percentage || 0),
    suffix: '%',
    iconClass: 'bg-surface-violet-2 text-ink-violet-7',
  },
])

const eventSeries = {
  checked_in: {
    label: 'Checked in',
    color: 'var(--surface-green-6)',
  },
  not_checked_in: {
    label: 'Not checked in',
    color: 'var(--surface-amber-6)',
  },
}

const attendanceColors = {
  'Checked In': 'var(--surface-green-6)',
  'Not Checked In': 'var(--surface-amber-6)',
}

watch(selectedEvent, (event) => {
  report.reload(event ? { event } : {})
})

function refreshReport() {
  report.reload(selectedEvent.value ? { event: selectedEvent.value } : {})
}

function formatDate(value) {
  if (!value) return '-'

  return new Date(value).toLocaleString('en-IN')
}

function formatCount(value) {
  return new Intl.NumberFormat('en-IN', {
    maximumFractionDigits: 0,
  }).format(value)
}

function eventTitle(eventName) {
  return eventTitleByName.value.get(eventName) || eventName || '-'
}

function exportAttendees() {
  if (!attendees.value.length) {
    toast.warning('No attendees available to export.')
    return
  }

  const headers = ['name', 'email']
  const rows = attendees.value.map(item => [
    item.attendee_name,
    item.attendee_email,
  ])
  const csv = [headers, ...rows]
    .map(row =>
      row.map(value =>
        `"${String(value ?? '').replace(/"/g, '""')}"`
      ).join(',')
    )
    .join('\n')
  const blob = new Blob(['\uFEFF' + csv], {
    type: 'text/csv;charset=utf-8;',
  })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')

  link.href = url
  link.download = 'event-attendees.csv'
  link.click()

  URL.revokeObjectURL(url)
  toast.success('Attendee list exported', {
    description: `${attendees.value.length} attendees included.`,
  })
}
</script>

<template>
  <div class="min-h-full bg-surface-gray-1">
    <header class="border-b border-outline-gray-1 bg-surface-base">
      <div class="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div class="flex items-center gap-3">
            <div class="grid size-10 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-scan-line" class="size-5" />
            </div>
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Event Management
              </p>
              <p class="text-base font-semibold text-ink-gray-9">Organizer workspace</p>
            </div>
          </div>

          <div class="flex flex-wrap items-center gap-2">
            <Button
              label="Refresh"
              icon-left="lucide-refresh-cw"
              :loading="report.loading"
              @click="refreshReport"
            />
            <Button
              label="Export CSV"
              icon-left="lucide-download"
              variant="outline"
              :disabled="report.loading"
              @click="exportAttendees"
            />
          </div>
        </div>

        <div class="mt-5">
          <Badge label="Organizer report" theme="blue" variant="subtle" />
          <h1 class="mt-2 text-2xl font-semibold text-ink-gray-9 sm:text-3xl">
            Check-in report
          </h1>
          <p class="mt-1 text-sm text-ink-gray-6 sm:text-base">
            Track attendee arrivals and event attendance.
          </p>
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6 lg:px-8">
      <section
        class="flex flex-col gap-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:flex-row sm:items-end sm:justify-between"
        aria-label="Report filters"
      >
        <div class="max-w-xl">
          <h2 class="text-sm font-medium text-ink-gray-8">Report scope</h2>
          <p class="mt-1 text-sm text-ink-gray-5">
            Choose an event to see its attendance, or view all your events.
          </p>
        </div>
        <Select
          v-model="selectedEvent"
          label="Filter by event"
          :options="eventOptions"
          size="md"
          variant="outline"
          class="w-full sm:w-80"
        />
      </section>

      <Alert
        v-if="report.error"
        title="Unable to load check-in report"
        description="Please check your login and permissions, then try again."
        theme="red"
      >
        <template #actions>
          <Button
            label="Try again"
            icon-left="lucide-refresh-cw"
            size="sm"
            variant="outline"
            @click="refreshReport"
          />
        </template>
      </Alert>

      <template v-else>
        <section aria-label="Attendance summary" class="metric-grid">
          <NumberCard
            v-for="metric in metrics"
            :key="metric.key"
            :title="metric.title"
            :value="metric.value"
            :suffix="metric.suffix"
            :progress="metric.progress"
            :loading="report.loading"
          >
            <template #title-suffix>
              <span class="grid size-7 place-items-center rounded-md" :class="metric.iconClass">
                <Icon
                  v-if="metric.key === 'registrations'"
                  icon="lucide-ticket-check"
                  class="size-4"
                />
                <Icon
                  v-else-if="metric.key === 'checked-in'"
                  icon="lucide-circle-check"
                  class="size-4"
                />
                <Icon
                  v-else-if="metric.key === 'pending'"
                  icon="lucide-clock-3"
                  class="size-4"
                />
                <Icon v-else icon="lucide-chart-no-axes-column-increasing" class="size-4" />
              </span>
            </template>
          </NumberCard>
        </section>

        <section aria-label="Attendance charts" class="chart-grid">
          <ChartCard class="h-[360px]">
            <DonutChart
              class="h-full"
              title="Attendance breakdown"
              subtitle="Checked in compared with remaining registrations"
              :data="attendanceBreakdown"
              category="status"
              value="count"
              center-label="Registrations"
              :format="formatCount"
              :colors="attendanceColors"
              :loading="report.loading"
            >
              <template #empty>
                <div class="flex h-full flex-col items-center justify-center text-center">
                  <Icon icon="lucide-chart-pie" class="size-8 text-ink-gray-4" />
                  <p class="mt-2 text-sm font-medium text-ink-gray-7">
                    No attendance data yet
                  </p>
                  <p class="mt-1 text-sm text-ink-gray-5">
                    The chart will appear when attendees register.
                  </p>
                </div>
              </template>
            </DonutChart>
          </ChartCard>

          <ChartCard class="h-[360px]">
            <BarChart
              class="h-full"
              title="Check-ins by event"
              subtitle="Checked in and remaining attendees"
              :data="eventAttendance"
              x="event"
              :y="['checked_in', 'not_checked_in']"
              :series-config="eventSeries"
              :stacked="true"
              :horizontal="true"
              :y-axis="{ integer: true }"
              :loading="report.loading"
            >
              <template #empty>
                <div class="flex h-full flex-col items-center justify-center text-center">
                  <Icon icon="lucide-calendar-x" class="size-8 text-ink-gray-4" />
                  <p class="mt-2 text-sm font-medium text-ink-gray-7">
                    No event registrations yet
                  </p>
                  <p class="mt-1 text-sm text-ink-gray-5">
                    Event check-in totals will appear here.
                  </p>
                </div>
              </template>
            </BarChart>
          </ChartCard>
        </section>

        <section class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base">
          <div class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-5 py-4">
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Attendees
              </p>
              <h2 class="mt-1 text-lg font-semibold text-ink-gray-9">
                Attendee details
              </h2>
            </div>
            <Badge
              :label="`${formatCount(data.total_registrations || 0)} registrations`"
              theme="gray"
            />
          </div>

          <div v-if="report.loading" class="space-y-3 p-5" role="status">
            <div v-for="row in 4" :key="row" class="h-10 animate-pulse rounded-4 bg-surface-gray-1"></div>
            <span class="sr-only">Loading attendees</span>
          </div>

          <div v-else-if="attendees.length" class="overflow-x-auto">
            <table class="w-full min-w-[760px] border-collapse text-left">
              <thead class="bg-surface-gray-1">
                <tr>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Attendee</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Event</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Status</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Check-in time</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="attendee in attendees"
                  :key="attendee.name"
                  class="border-t border-outline-gray-1"
                >
                  <td class="px-5 py-3">
                    <div class="flex items-center gap-3">
                      <Avatar
                        :label="attendee.attendee_name || '?'"
                        size="lg"
                        theme="blue"
                      />
                      <div class="min-w-0">
                        <p class="truncate text-sm font-medium text-ink-gray-8">
                          {{ attendee.attendee_name || 'Unknown attendee' }}
                        </p>
                        <p class="truncate text-xs text-ink-gray-5">
                          {{ attendee.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td class="px-5 py-3 text-sm text-ink-gray-7">
                    {{ eventTitle(attendee.event) }}
                  </td>
                  <td class="px-5 py-3">
                    <Badge
                      :label="attendee.registration_status"
                      :theme="attendee.registration_status === 'Checked In' ? 'green' : 'amber'"
                    />
                  </td>
                  <td class="whitespace-nowrap px-5 py-3 text-sm text-ink-gray-6">
                    {{ formatDate(attendee.checkin_time) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div v-else class="px-5 py-10 text-center">
            <Icon icon="lucide-users-round" class="mx-auto size-8 text-ink-gray-4" />
            <p class="mt-3 text-sm font-medium text-ink-gray-7">
              No attendee registrations found
            </p>
            <p class="mt-1 text-sm text-ink-gray-5">
              Try selecting a different event or check back later.
            </p>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>

<style scoped>
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr));
  gap: 1rem;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 460px), 1fr));
  gap: 1rem;
}
</style>
