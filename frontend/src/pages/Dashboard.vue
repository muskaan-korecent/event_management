<script setup>
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Skeleton,
  createResource,
} from 'frappe-ui'
import { BarChart, ChartCard, NumberCard } from 'frappe-ui/charts'
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from 'frappe-ui/list'
import { computed } from 'vue'
import SignOutButton from '../components/SignOutButton.vue'

const dashboard = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_organizer_dashboard',
  auto: true,
})

const stats = computed(() => dashboard.data || {})
const monthlyTrends = computed(() => stats.value.monthly_trends || [])

const metrics = computed(() => [
  {
    key: 'events',
    title: 'Total events',
    value: stats.value.total_events || 0,
    icon: 'lucide-calendar-days',
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'registrations',
    title: 'Total registrations',
    value: stats.value.total_registrations || 0,
    icon: 'lucide-ticket',
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'confirmed',
    title: 'Confirmed',
    value: stats.value.confirmed_registrations || 0,
    icon: 'lucide-circle-check',
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: stats.value.checked_in || 0,
    icon: 'lucide-door-open',
    iconClass: 'bg-surface-gray-1 text-ink-gray-6',
  },
  {
    key: 'revenue',
    title: 'Total revenue',
    value: formatCurrency(stats.value.total_revenue),
    icon: 'lucide-indian-rupee',
    iconClass: 'bg-surface-gray-1 text-ink-gray-6',
  },
])

function formatCurrency(amount) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount || 0)
}

function formatCurrencyAxis(amount) {
  return formatCurrency(amount)
}

function formatDate(date) {
  if (!date) return '—'
  return new Date(date).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

function statusTheme(status) {
  const normalized = status?.toLowerCase()
  if (['confirmed', 'checked in', 'paid'].includes(normalized)) return 'blue'
  if (['cancelled', 'failed', 'refunded'].includes(normalized)) return 'red'
  return 'gray'
}
</script>

<template>
  <div class="dashboard-page min-h-screen bg-surface-gray-1 font-sans text-ink-gray-9">
    <PageHeader class="dashboard-header sticky top-0 z-50 !min-h-[72px] !border-outline-gray-2 !bg-surface-base !px-4 sm:!px-6">
      <div class="dashboard-page-header mx-auto flex w-full max-w-7xl items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-calendar-days" class="h-5 w-5" />
          </span>
          <div>
            <PageHeaderTitle title="Event Management" />
            <p class="mt-0.5 text-xs text-ink-gray-5">Organizer workspace</p>
          </div>
        </div>
        <div class="dashboard-header-actions flex items-center gap-3">
          <Badge label="Organizer" theme="blue" variant="subtle" class="max-sm:hidden" />
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            variant="outline"
            theme="gray"
            class="!h-9"
            :loading="dashboard.loading"
            @click="dashboard.reload()"
          />
          <SignOutButton class="!h-9" />
        </div>
      </div>
    </PageHeader>

    <main class="dashboard-main mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:py-10">
      <section class="space-y-2">
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-ink-blue-7">Overview</p>
        <h1 class="text-2xl font-semibold tracking-tight text-ink-gray-9 sm:text-3xl">
          Organizer dashboard
        </h1>
        <p class="text-sm text-ink-gray-6">
          An overview of your events, registrations, and revenue.
        </p>
      </section>

      <section
        aria-label="Event statistics"
        class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5"
      >
        <NumberCard
          v-for="metric in metrics"
          :key="metric.key"
          :title="metric.title"
          :value="metric.value"
          :loading="dashboard.loading"
          class="organizer-metric"
        >
          <template #title-suffix>
            <span
              class="flex h-8 w-8 items-center justify-center rounded-lg"
              :class="metric.iconClass"
            >
              <Icon :icon="metric.icon" class="h-4 w-4" />
            </span>
          </template>
        </NumberCard>
      </section>

      <Alert
        v-if="dashboard.error"
        title="Unable to load dashboard"
        description="Please check your login and permissions, then try refreshing."
        theme="red"
      >
        <template #actions>
          <Button
            label="Try again"
            icon-left="lucide-refresh-cw"
            size="sm"
            variant="outline"
            @click="dashboard.reload()"
          />
        </template>
      </Alert>

      <template v-else>
        <section
          aria-label="Event trends"
          class="grid grid-cols-1 gap-4 lg:grid-cols-2"
        >
          <ChartCard class="organizer-chart-card h-80">
            <BarChart
              title="Monthly registrations"
              subtitle="New registrations by month"
              :data="monthlyTrends"
              x="month"
              y="registrations"
              :y-axis="{ integer: true }"
              :series-config="{
                registrations: {
                  label: 'Registrations',
                  color: 'var(--ink-blue-6)',
                  showDataLabels: true,
                },
              }"
              :loading="dashboard.loading"
            />
          </ChartCard>

          <ChartCard class="organizer-chart-card h-80">
            <BarChart
              title="Monthly revenue"
              subtitle="Ticket revenue by month"
              :data="monthlyTrends"
              x="month"
              y="revenue"
              :y-axis="{ format: formatCurrencyAxis }"
              :series-config="{
                revenue: {
                  label: 'Revenue',
                  color: 'var(--ink-gray-5)',
                  showDataLabels: true,
                },
              }"
              :loading="dashboard.loading"
            />
          </ChartCard>
        </section>

        <section class="dashboard-registrations overflow-hidden rounded-xl border border-outline-gray-2 bg-surface-base">
          <div class="flex items-center justify-between gap-3 border-b border-outline-gray-2 px-5 py-5 sm:px-6">
            <div>
              <p class="text-xs font-semibold uppercase tracking-[0.12em] text-ink-gray-5">Latest activity</p>
              <h2 class="mt-1 text-base font-semibold text-ink-gray-9">Recent registrations</h2>
            </div>
            <Badge
              :label="`${stats.recent_registrations?.length || 0} recent`"
              theme="gray"
              variant="subtle"
            />
          </div>

          <div v-if="stats.recent_registrations?.length" class="overflow-x-auto">
            <List
              :columns="['minmax(0, 1.5fr)', 'minmax(0, 1.25fr)', '9rem', '8rem', '10rem']"
              class="dashboard-registration-list min-w-[800px] text-sm"
            >
              <ListHeader>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Attendee
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Event
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Registration
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Payment
                </ListHeaderCell>
                <ListHeaderCell class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                  Date
                </ListHeaderCell>
              </ListHeader>
              <ListRows
                :items="stats.recent_registrations"
                row-key="name"
                v-slot="{ item: registration }"
              >
                <ListRow :value="registration.name" class="min-h-14 py-2.5 transition-colors hover:bg-surface-gray-1">
                  <ListCell class="gap-3">
                    <div class="flex items-center gap-3">
                      <Avatar
                        :label="registration.attendee_name || '?'"
                        size="lg"
                        theme="blue"
                      />
                      <div class="min-w-0">
                        <p class="truncate font-medium text-ink-gray-9">
                          {{ registration.attendee_name || 'Attendee' }}
                        </p>
                        <p class="truncate text-xs text-ink-gray-5">
                          {{ registration.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </ListCell>
                  <ListCell class="font-medium text-ink-gray-7">
                    {{ registration.event }}
                  </ListCell>
                  <ListCell>
                    <Badge
                      :label="registration.registration_status || '—'"
                      :theme="statusTheme(registration.registration_status)"
                      variant="subtle"
                    />
                  </ListCell>
                  <ListCell>
                    <Badge
                      :label="registration.payment_status || '—'"
                      :theme="statusTheme(registration.payment_status)"
                      variant="subtle"
                    />
                  </ListCell>
                  <ListCell class="text-ink-gray-5">
                    {{ formatDate(registration.creation) }}
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>
          </div>

          <div
            v-else-if="!dashboard.loading"
            class="flex flex-col items-center px-6 py-14 text-center"
          >
            <span class="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-surface-gray-1 text-ink-gray-5">
              <Icon icon="lucide-users-round" class="h-6 w-6" />
            </span>
            <p class="text-base font-semibold text-ink-gray-9">No registrations yet</p>
            <p class="mt-1 text-sm text-ink-gray-5">
              Attendee registrations will appear here.
            </p>
          </div>

          <div v-else class="divide-y divide-outline-gray-1" role="status" aria-label="Loading registrations">
            <div v-for="row in 3" :key="row" class="flex items-center gap-4 px-5 py-4">
              <Skeleton class="h-10 w-10 rounded-full" />
              <div class="flex-1 space-y-2">
                <Skeleton class="h-4 w-1/3 rounded" />
                <Skeleton class="h-3 w-1/4 rounded" />
              </div>
            </div>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>
