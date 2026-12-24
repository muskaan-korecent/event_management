<script setup>
import {
  Alert,
  Avatar,
  Badge,
  Button,
  FormControl,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Skeleton,
  createResource,
  toast,
} from 'frappe-ui'
import { BarChart, ChartCard, DonutChart, NumberCard } from 'frappe-ui/charts'
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from 'frappe-ui/list'
import { computed, ref, watch } from 'vue'
import SignOutButton from '../components/SignOutButton.vue'

const selectedEvent = ref('')
const selectedDate = ref(getLocalDateInputValue())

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
    if (attendee.checked_in_for_date) {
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
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: Number(data.value.checked_in || 0),
    icon: 'lucide-circle-check',
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
    progress: {
      value: Number(data.value.attendance_percentage || 0),
      color: 'var(--ink-blue-6)',
    },
  },
  {
    key: 'pending',
    title: 'Not checked in',
    value: Number(data.value.not_checked_in || 0),
    icon: 'lucide-clock-3',
    iconClass: 'bg-surface-gray-1 text-ink-gray-6',
  },
  {
    key: 'attendance',
    title: 'Attendance rate',
    value: Number(data.value.attendance_percentage || 0),
    suffix: '%',
    icon: 'lucide-chart-no-axes-column-increasing',
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
])

const eventSeries = {
  checked_in: { label: 'Checked in', color: 'var(--ink-blue-6)' },
  not_checked_in: { label: 'Not checked in', color: 'var(--ink-gray-4)' },
}

const attendanceColors = {
  'Checked In': 'var(--ink-blue-6)',
  'Not Checked In': 'var(--ink-gray-4)',
}

watch([selectedEvent, selectedDate], refreshReport)

function refreshReport() {
  report.reload({
    checkin_date: selectedDate.value,
    event: selectedEvent.value,
  })
}

function getLocalDateInputValue() {
  const now = new Date()
  const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000)
  return localDate.toISOString().slice(0, 10)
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
  const headers = ['name', 'email', 'attendance_status', 'checkin_date', 'gate', 'checkin_time']
  const rows = attendees.value.map(item => [
    item.attendee_name,
    item.attendee_email,
    item.checked_in_for_date ? 'Checked In' : 'Not Checked In',
    selectedDate.value,
    item.checkin_gate || '',
    item.daily_checkin_time || '',
  ])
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
  <div class="checkin-report-page min-h-screen bg-surface-gray-1 text-ink-gray-9">
    <PageHeader class="checkin-report-header sticky top-0 z-50 !min-h-[72px] !border-outline-gray-2 !bg-surface-base !px-4 sm:!px-6">
      <div class="checkin-report-page-header mx-auto flex w-full max-w-7xl items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-scan-line" class="h-5 w-5" />
          </span>
          <div>
            <PageHeaderTitle title="Event Management" />
            <p class="mt-0.5 text-xs text-ink-gray-5">Organizer workspace</p>
          </div>
        </div>
        <div class="checkin-report-header-actions flex items-center gap-3">
          <Badge label="Organizer" theme="blue" variant="subtle" class="max-sm:hidden" />
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            variant="outline"
            theme="gray"
            class="!h-9"
            :loading="report.loading"
            @click="refreshReport"
          />
          <Button
            label="Export CSV"
            icon-left="lucide-download"
            variant="solid"
            theme="blue"
            class="!h-9"
            :disabled="report.loading"
            @click="exportAttendees"
          />
          <SignOutButton class="!h-9" />
        </div>
      </div>
    </PageHeader>

    <main class="checkin-report-main mx-auto w-full max-w-7xl flex-1 px-4 py-9 sm:px-6">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div class="space-y-2">
          <p class="text-xs font-semibold uppercase tracking-[0.16em] text-ink-blue-7">Operations</p>
          <h1 class="text-2xl font-semibold tracking-tight text-ink-gray-9 sm:text-3xl">Check-in report</h1>
          <p class="text-sm text-ink-gray-6">Track attendee arrivals and event attendance.</p>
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
            class="organizer-metric"
          >
            <template #title-suffix>
              <span
                class="flex h-8 w-8 items-center justify-center rounded-xl"
                :class="metric.iconClass"
              >
                <Icon :icon="metric.icon" class="h-3.5 w-3.5" />
              </span>
            </template>
          </NumberCard>
        </section>

        <section class="grid grid-cols-1 gap-3 lg:grid-cols-2" aria-label="Attendance charts">
          <ChartCard class="organizer-chart-card h-80">
            <DonutChart
              title="Attendance breakdown"
              :subtitle="`Checked in compared with remaining registrations on ${selectedDate}`"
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
                  <span class="mb-2 flex h-11 w-11 items-center justify-center rounded-xl bg-surface-gray-1 text-ink-gray-5">
                    <Icon icon="lucide-chart-pie" class="h-5 w-5" />
                  </span>
                  <p class="text-sm font-medium text-ink-gray-8">No attendance data yet</p>
                  <p class="mt-0.5 text-xs text-ink-gray-5">The chart will appear when attendees register.</p>
                </div>
              </template>
            </DonutChart>
          </ChartCard>

          <ChartCard class="organizer-chart-card h-80">
            <BarChart
              title="Check-ins by event"
              :subtitle="`Checked in and remaining attendees on ${selectedDate}`"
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
                  <span class="mb-2 flex h-11 w-11 items-center justify-center rounded-xl bg-surface-gray-1 text-ink-gray-5">
                    <Icon icon="lucide-calendar-x" class="h-5 w-5" />
                  </span>
                  <p class="text-sm font-medium text-ink-gray-8">No event registrations yet</p>
                  <p class="mt-0.5 text-xs text-ink-gray-5">Event check-in totals will appear here.</p>
                </div>
              </template>
            </BarChart>
          </ChartCard>
        </section>

        <div class="checkin-report-filter grid gap-4 rounded-xl border border-outline-gray-2 bg-surface-base p-5 shadow-sm sm:grid-cols-2">
          <FormControl
            v-model="selectedEvent"
            type="select"
            label="Report scope"
            description="Choose an event or view all."
            :options="eventOptions"
            size="sm"
            variant="subtle"
            placeholder="All my events"
          />
          <FormControl
            v-model="selectedDate"
            type="date"
            label="Attendance date"
            description="See check-ins recorded on this event day."
            size="sm"
            variant="subtle"
          />
        </div>

        <section class="checkin-report-table overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-base">
          <div class="flex items-center justify-between gap-3 border-b border-outline-gray-2 px-5 py-5 sm:px-6">
            <div>
              <h2 class="text-base font-semibold text-ink-gray-9">Attendee details</h2>
              <p class="mt-1 text-sm text-ink-gray-5">
                Attendance and gate details for {{ selectedDate }}
              </p>
            </div>
            <Badge
              :label="`${formatCount(data.total_registrations || 0)} registrations`"
              theme="gray"
              variant="subtle"
              class="!h-6 !border !border-outline-gray-2 !bg-surface-gray-1 !px-2.5 !text-ink-gray-7"
            />
          </div>

          <div v-if="report.loading" role="status" class="divide-y divide-outline-gray-1">
            <div v-for="row in 5" :key="row" class="flex items-center gap-3 px-5 py-4">
              <Skeleton class="h-9 w-9 rounded-full" />
              <div class="flex-1 space-y-1.5">
                <Skeleton class="h-3 w-1/3 rounded" />
                <Skeleton class="h-2.5 w-1/4 rounded" />
              </div>
            </div>
            <span class="sr-only">Loading attendees</span>
          </div>

          <div v-else-if="attendees.length" class="overflow-x-auto">
            <List
              :columns="['minmax(0, 1.5fr)', 'minmax(0, 1.1fr)', '9rem', '8rem', '11rem']"
              class="checkin-report-attendee-list min-w-[760px] text-sm"
            >
              <ListHeader>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Attendee
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Event
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Attendance
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Gate
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Check-in time
                </ListHeaderCell>
              </ListHeader>
              <ListRows :items="attendees" row-key="name" v-slot="{ item: attendee }">
                <ListRow :value="attendee.name" class="min-h-14 py-2.5 transition-colors hover:bg-surface-gray-1">
                  <ListCell class="gap-2.5">
                    <div class="flex items-center gap-2.5">
                      <Avatar
                        :label="attendee.attendee_name || '?'"
                        size="md"
                        theme="blue"
                      />
                      <div class="min-w-0">
                        <p class="truncate text-sm font-medium leading-5 text-ink-gray-9">
                          {{ attendee.attendee_name || 'Unknown attendee' }}
                        </p>
                        <p class="truncate text-xs leading-4 text-ink-gray-5">
                          {{ attendee.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </ListCell>
                  <ListCell class="text-sm text-ink-gray-7">
                    {{ eventTitle(attendee.event) }}
                  </ListCell>
                  <ListCell>
                    <Badge
                      :label="attendee.checked_in_for_date ? 'Checked In' : 'Not Checked In'"
                      :theme="attendee.checked_in_for_date ? 'blue' : 'gray'"
                      variant="subtle"
                    />
                  </ListCell>
                  <ListCell class="text-sm text-ink-gray-7">
                    {{ attendee.checkin_gate || '—' }}
                  </ListCell>
                  <ListCell class="text-sm text-ink-gray-5">
                    {{ formatDate(attendee.daily_checkin_time) }}
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>
          </div>

          <div v-else class="flex flex-col items-center px-4 py-12 text-center">
            <span class="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-surface-gray-1 text-ink-gray-5">
              <Icon icon="lucide-users-round" class="h-5 w-5" />
            </span>
            <p class="text-sm font-medium text-ink-gray-8">No attendee registrations found</p>
            <p class="mt-1 text-xs text-ink-gray-5">Try selecting a different event or check back later.</p>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>