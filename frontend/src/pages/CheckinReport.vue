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
  { status: 'Checked In', count: Number(data.value.checked_in || 0) },
  { status: 'Not Checked In', count: Number(data.value.not_checked_in || 0) },
])

const eventAttendance = computed(() => {
  const grouped = new Map()
  for (const attendee of attendees.value) {
    const eventName = attendee.event || ''
    const eventTitle = eventTitleByName.value.get(eventName) || eventName || 'Unknown event'
    let row = grouped.get(eventName)
    if (!row) {
      row = { event: eventTitle, checked_in: 0, not_checked_in: 0 }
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
    icon: 'lucide-ticket-check',
    iconClass: 'bg-blue-400/10 text-blue-300',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: Number(data.value.checked_in || 0),
    icon: 'lucide-circle-check',
    iconClass: 'bg-emerald-400/10 text-emerald-300',
    progress: {
      value: Number(data.value.attendance_percentage || 0),
      color: '#34d399',
    },
  },
  {
    key: 'pending',
    title: 'Not checked in',
    value: Number(data.value.not_checked_in || 0),
    icon: 'lucide-clock-3',
    iconClass: 'bg-amber-400/10 text-amber-300',
  },
  {
    key: 'attendance',
    title: 'Attendance rate',
    value: Number(data.value.attendance_percentage || 0),
    suffix: '%',
    icon: 'lucide-chart-no-axes-column-increasing',
    iconClass: 'bg-violet-400/10 text-violet-300',
  },
])

const eventSeries = {
  checked_in: { label: 'Checked in', color: '#34d399' },
  not_checked_in: { label: 'Not checked in', color: '#fbbf24' },
}

const attendanceColors = {
  'Checked In': '#34d399',
  'Not Checked In': '#fbbf24',
}

watch(selectedEvent, (event) => {
  report.reload(event ? { event } : {})
})

function refreshReport() {
  report.reload(selectedEvent.value ? { event: selectedEvent.value } : {})
}

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  })
}

function formatCount(value) {
  return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(value)
}

function eventTitle(eventName) {
  return eventTitleByName.value.get(eventName) || eventName || '—'
}

function exportAttendees() {
  if (!attendees.value.length) {
    toast.warning('No attendees available to export.')
    return
  }
  const headers = ['name', 'email']
  const rows = attendees.value.map(item => [item.attendee_name, item.attendee_email])
  const csv = [headers, ...rows]
    .map(row => row.map(value => `"${String(value ?? '').replace(/"/g, '""')}"`).join(','))
    .join('\n')
  const blob = new Blob(['\uFEFF' + csv], { type: 'text/csv;charset=utf-8;' })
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
  <div class="checkin-report-page min-h-screen bg-[#09090b] text-zinc-100" data-theme="dark">
    <header class="checkin-report-header sticky top-0 z-50 border-b border-white/[0.08] bg-[#09090b]/95 backdrop-blur">
      <div class="checkin-report-header-content mx-auto flex h-[4.5rem] w-full max-w-7xl items-center justify-between px-4 sm:px-6">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 text-blue-400 ring-1 ring-inset ring-blue-400/20">
            <Icon icon="lucide-scan-line" class="h-5 w-5" />
          </span>
          <div class="leading-tight">
            <p class="text-sm font-semibold tracking-wide text-zinc-100">Event Management</p>
            <p class="mt-1 text-xs text-zinc-500">Organizer workspace</p>
          </div>
        </div>
        <div class="checkin-report-header-actions flex items-center gap-2">
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            variant="outline"
            theme="gray"
            class="!h-9 !border-white/10 !bg-white/[0.04] !text-zinc-200 hover:!bg-white/[0.08]"
            :loading="report.loading"
            @click="refreshReport"
          />
          <Button
            label="Export CSV"
            icon-left="lucide-download"
            variant="solid"
            theme="gray"
            class="!h-9 !border-blue-500 !bg-blue-500 !text-white hover:!border-blue-400 hover:!bg-blue-400"
            :disabled="report.loading"
            @click="exportAttendees"
          />
        </div>
      </div>
    </header>

    <main class="checkin-report-main mx-auto w-full max-w-7xl flex-1 px-4 py-9 sm:px-6">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div class="space-y-2">
          <p class="text-xs font-semibold uppercase tracking-[0.18em] text-blue-400">Operations</p>
          <h1 class="text-2xl font-semibold tracking-tight text-white sm:text-3xl">Check-in report</h1>
          <p class="text-sm text-zinc-400">Track attendee arrivals and event attendance.</p>
        </div>
      </div>

      <div class="checkin-report-filter flex flex-col gap-3 rounded-2xl border border-white/[0.08] bg-[#111113] p-4 sm:flex-row sm:items-center sm:justify-between">
        <div class="text-sm text-zinc-500">
          <span class="font-medium text-zinc-200">Report scope</span>
          <span class="mx-1.5 text-zinc-600">·</span>
          Choose an event or view all.
        </div>
        <div class="checkin-report-select w-full sm:w-72">
          <Select
            v-model="selectedEvent"
            :options="eventOptions"
            size="sm"
            variant="subtle"
            placeholder="All my events"
          />
        </div>
      </div>

      <Alert
        v-if="report.error"
        title="Unable to load check-in report"
        description="Please check your login and permissions, then try again."
        theme="red"
        class="checkin-report-error"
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
        <section class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4" aria-label="Attendance summary">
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
              <span
                class="flex h-8 w-8 items-center justify-center rounded-xl ring-1 ring-inset ring-white/[0.05]"
                :class="metric.iconClass"
              >
                <Icon :icon="metric.icon" class="h-3.5 w-3.5" />
              </span>
            </template>
          </NumberCard>
        </section>

        <section class="grid grid-cols-1 gap-3 lg:grid-cols-2" aria-label="Attendance charts">
          <ChartCard class="checkin-report-chart">
            <DonutChart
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
                <div class="flex flex-col items-center py-8 text-center">
                  <span class="mb-2 flex h-11 w-11 items-center justify-center rounded-2xl border border-white/[0.08] bg-white/[0.04] text-zinc-400">
                    <Icon icon="lucide-chart-pie" class="h-5 w-5" />
                  </span>
                  <p class="text-sm font-medium text-zinc-200">No attendance data yet</p>
                  <p class="mt-0.5 text-xs text-zinc-500">The chart will appear when attendees register.</p>
                </div>
              </template>
            </DonutChart>
          </ChartCard>

          <ChartCard class="checkin-report-chart">
            <BarChart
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
                <div class="flex flex-col items-center py-8 text-center">
                  <span class="mb-2 flex h-11 w-11 items-center justify-center rounded-2xl border border-white/[0.08] bg-white/[0.04] text-zinc-400">
                    <Icon icon="lucide-calendar-x" class="h-5 w-5" />
                  </span>
                  <p class="text-sm font-medium text-zinc-200">No event registrations yet</p>
                  <p class="mt-0.5 text-xs text-zinc-500">Event check-in totals will appear here.</p>
                </div>
              </template>
            </BarChart>
          </ChartCard>
        </section>

        <section class="checkin-report-table overflow-hidden rounded-2xl border border-white/[0.08] bg-[#111113]">
          <div class="flex items-center justify-between gap-3 border-b border-white/[0.07] px-4 py-4 sm:px-5">
            <div>
              <h2 class="text-base font-semibold text-zinc-100">Attendee details</h2>
              <p class="mt-1 text-xs text-zinc-500">Registration status and check-in times</p>
            </div>
            <Badge
              :label="`${formatCount(data.total_registrations || 0)} registrations`"
              theme="gray"
              variant="subtle"
              class="!h-6 !border !border-white/[0.08] !bg-white/[0.04] !px-2.5 !text-zinc-300"
            />
          </div>

          <div v-if="report.loading" role="status" class="divide-y divide-white/[0.06]">
            <div v-for="row in 5" :key="row" class="flex items-center gap-3 px-4 py-3">
              <div class="h-9 w-9 animate-pulse rounded-full bg-white/[0.08]"></div>
              <div class="flex-1 space-y-1.5">
                <div class="h-3 w-1/3 animate-pulse rounded bg-white/[0.08]"></div>
                <div class="h-2.5 w-1/4 animate-pulse rounded bg-white/[0.05]"></div>
              </div>
            </div>
            <span class="sr-only">Loading attendees</span>
          </div>

          <div v-else-if="attendees.length" class="overflow-x-auto">
            <table class="checkin-report-attendee-table w-full min-w-[640px] text-sm">
              <thead class="border-b border-white/[0.07] bg-white/[0.025]">
                <tr class="text-left text-xs font-medium uppercase tracking-wide text-zinc-500">
                  <th class="px-4 py-2.5">Attendee</th>
                  <th class="px-4 py-2.5">Event</th>
                  <th class="px-4 py-2.5">Status</th>
                  <th class="px-4 py-2.5">Check-in time</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-white/[0.06]">
                <tr
                  v-for="attendee in attendees"
                  :key="attendee.name"
                  class="transition-colors hover:bg-white/[0.035]"
                >
                  <td class="px-4 py-3">
                    <div class="flex items-center gap-2.5">
                      <Avatar
                        :label="attendee.attendee_name || '?'"
                        size="md"
                        theme="blue"
                        class="!bg-blue-400/10 !text-blue-300 ring-1 ring-inset ring-blue-300/10"
                      />
                      <div class="min-w-0">
                        <p class="truncate text-sm font-medium text-zinc-100">
                          {{ attendee.attendee_name || 'Unknown attendee' }}
                        </p>
                        <p class="truncate text-xs text-zinc-500">
                          {{ attendee.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td class="px-4 py-3 text-sm text-zinc-300">
                    {{ eventTitle(attendee.event) }}
                  </td>
                  <td class="px-4 py-3">
                    <Badge
                      :label="attendee.registration_status"
                      :theme="attendee.registration_status === 'Checked In' ? 'green' : 'amber'"
                      variant="subtle"
                      :class="attendee.registration_status === 'Checked In'
                        ? '!border !border-emerald-400/15 !bg-emerald-400/[0.08] !text-emerald-300'
                        : '!border !border-amber-400/15 !bg-amber-400/[0.08] !text-amber-300'"
                    />
                  </td>
                  <td class="px-4 py-3 text-sm text-zinc-500">
                    {{ formatDate(attendee.checkin_time) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div v-else class="flex flex-col items-center px-4 py-12 text-center">
            <span class="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl border border-white/[0.08] bg-white/[0.04] text-zinc-400">
              <Icon icon="lucide-users-round" class="h-5 w-5" />
            </span>
            <p class="text-sm font-medium text-zinc-200">No attendee registrations found</p>
            <p class="mt-1 text-xs text-zinc-500">Try selecting a different event or check back later.</p>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>