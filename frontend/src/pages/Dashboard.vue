<script setup>
import { Avatar, Badge, Button, Icon, createResource } from 'frappe-ui'
import { ChartCard, NumberCard } from 'frappe-ui/charts'
import { computed } from 'vue'

const dashboard = createResource({
  url: 'event_management.event_management.doctype.managed_event.managed_event.get_organizer_dashboard',
  auto: true,
})

const stats = computed(() => dashboard.data || {})
const monthlyTrends = computed(() => stats.value.monthly_trends || [])
const maxRegistrations = computed(() =>
  Math.max(1, ...monthlyTrends.value.map(item => item.registrations || 0))
)
const maxRevenue = computed(() =>
  Math.max(1, ...monthlyTrends.value.map(item => item.revenue || 0))
)

const metrics = computed(() => [
  {
    key: 'events',
    title: 'Total events',
    value: stats.value.total_events || 0,
    iconClass: 'bg-surface-blue-2 text-ink-blue-7',
  },
  {
    key: 'registrations',
    title: 'Total registrations',
    value: stats.value.total_registrations || 0,
    iconClass: 'bg-surface-violet-2 text-ink-violet-7',
    sparkline: {
      data: monthlyTrends.value.map(item => item.registrations),
      type: 'area',
    },
  },
  {
    key: 'confirmed',
    title: 'Confirmed',
    value: stats.value.confirmed_registrations || 0,
    iconClass: 'bg-surface-green-2 text-ink-green-7',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: stats.value.checked_in || 0,
    iconClass: 'bg-surface-amber-2 text-ink-amber-7',
  },
  {
    key: 'revenue',
    title: 'Total revenue',
    value: formatCurrency(stats.value.total_revenue),
    iconClass: 'bg-surface-gray-2 text-ink-gray-7',
    sparkline: {
      data: monthlyTrends.value.map(item => item.revenue),
      type: 'area',
    },
  },
])

function formatCurrency(amount) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount || 0)
}

function formatDate(date) {
  if (!date) return '-'
  return new Date(date).toLocaleDateString('en-IN')
}

function statusTheme(status) {
  const value = String(status || '').toLowerCase()
  if (['confirmed', 'checked in', 'paid'].includes(value)) return 'green'
  if (['cancelled', 'failed', 'refunded'].includes(value)) return 'red'
  return 'amber'
}
</script>

<template>
  <div class="min-h-full bg-surface-gray-1">
    <header class="border-b border-outline-gray-1 bg-surface-base">
      <div class="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div class="flex items-center gap-3">
            <div class="grid size-10 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-calendar-days" class="size-5" />
            </div>
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Event Management
              </p>
              <p class="text-base font-semibold text-ink-gray-9">Organizer workspace</p>
            </div>
          </div>
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            :loading="dashboard.loading"
            @click="dashboard.reload()"
          />
        </div>

        <div class="mt-5">
          <Badge label="Organizer" theme="blue" variant="subtle" />
          <h1 class="mt-2 text-2xl font-semibold text-ink-gray-9 sm:text-3xl">
            Organizer dashboard
          </h1>
          <p class="mt-1 text-sm text-ink-gray-6 sm:text-base">
            An overview of your events and registrations.
          </p>
        </div>
      </div>
    </header>

    <main class="mx-auto max-w-7xl space-y-5 px-4 py-5 sm:px-6 lg:px-8">
      <section aria-label="Event statistics" class="metric-grid">
        <NumberCard
          v-for="metric in metrics"
          :key="metric.key"
          :title="metric.title"
          :value="metric.value"
          :sparkline="metric.sparkline"
          :loading="dashboard.loading"
        >
          <template #title-suffix>
            <span class="grid size-7 place-items-center rounded-md" :class="metric.iconClass">
              <Icon
                v-if="metric.key === 'events'"
                icon="lucide-calendar-days"
                class="size-4"
              />
              <Icon
                v-else-if="metric.key === 'registrations'"
                icon="lucide-ticket"
                class="size-4"
              />
              <Icon
                v-else-if="metric.key === 'confirmed'"
                icon="lucide-circle-check"
                class="size-4"
              />
              <Icon
                v-else-if="metric.key === 'checked-in'"
                icon="lucide-door-open"
                class="size-4"
              />
              <Icon v-else icon="lucide-indian-rupee" class="size-4" />
            </span>
          </template>
        </NumberCard>
      </section>

      <div
        v-if="dashboard.error"
        class="flex items-start gap-3 rounded-lg border border-outline-red-2 bg-surface-red-1 p-4 text-sm text-ink-red-7"
        role="alert"
      >
        <Icon icon="lucide-circle-alert" class="mt-0.5 size-4 shrink-0" />
        <p>Unable to load dashboard. Please check your login and permissions.</p>
      </div>

      <template v-else>
        <section aria-label="Event trends" class="chart-grid">
          <ChartCard class="min-h-72">
            <div class="mb-5">
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Trends
              </p>
              <h2 class="mt-1 text-lg font-semibold text-ink-gray-9">
                Monthly registrations
              </h2>
            </div>
            <div v-if="monthlyTrends.length" class="space-y-4">
              <div
                v-for="item in monthlyTrends"
                :key="item.month"
                class="flex items-center gap-3"
              >
                <span class="w-20 shrink-0 text-sm text-ink-gray-6">
                  {{ item.month }}
                </span>
                <div class="h-2.5 flex-1 overflow-hidden rounded-full bg-surface-gray-2">
                  <div
                    class="h-full rounded-full bg-surface-blue-6 transition-[width]"
                    :style="{
                      width: `${(item.registrations / maxRegistrations) * 100}%`,
                    }"
                  ></div>
                </div>
                <strong class="w-10 text-right text-sm font-medium text-ink-gray-8">
                  {{ item.registrations }}
                </strong>
              </div>
            </div>
            <div v-else-if="dashboard.loading" class="space-y-4 pt-2">
              <div v-for="row in 4" :key="row" class="h-4 animate-pulse rounded bg-surface-gray-2"></div>
            </div>
            <p v-else class="text-sm text-ink-gray-5">
              No registration data available yet.
            </p>
          </ChartCard>

          <ChartCard class="min-h-72">
            <div class="mb-5">
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Earnings
              </p>
              <h2 class="mt-1 text-lg font-semibold text-ink-gray-9">
                Monthly revenue
              </h2>
            </div>
            <div v-if="monthlyTrends.length" class="space-y-4">
              <div
                v-for="item in monthlyTrends"
                :key="item.month"
                class="grid grid-cols-[4.5rem_minmax(0,1fr)_auto] items-center gap-3"
              >
                <span class="text-sm text-ink-gray-6">{{ item.month }}</span>
                <div class="h-2.5 overflow-hidden rounded-full bg-surface-gray-2">
                  <div
                    class="h-full rounded-full bg-surface-green-6 transition-[width]"
                    :style="{ width: `${(item.revenue / maxRevenue) * 100}%` }"
                  ></div>
                </div>
                <strong class="min-w-20 text-right text-sm font-medium text-ink-gray-8">
                  {{ formatCurrency(item.revenue) }}
                </strong>
              </div>
            </div>
            <div v-else-if="dashboard.loading" class="space-y-4 pt-2">
              <div v-for="row in 4" :key="row" class="h-4 animate-pulse rounded bg-surface-gray-2"></div>
            </div>
            <p v-else class="text-sm text-ink-gray-5">
              No revenue data available yet.
            </p>
          </ChartCard>
        </section>

        <section class="overflow-hidden rounded-lg border border-outline-gray-1 bg-surface-base">
          <div class="border-b border-outline-gray-1 px-5 py-4">
            <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
              Latest activity
            </p>
            <h2 class="mt-1 text-lg font-semibold text-ink-gray-9">
              Recent registrations
            </h2>
          </div>

          <div v-if="stats.recent_registrations?.length" class="overflow-x-auto">
            <table class="w-full min-w-[760px] border-collapse text-left">
              <thead class="bg-surface-gray-1">
                <tr>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Attendee</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Event</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Registration</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Payment</th>
                  <th class="px-5 py-3 text-xs font-medium text-ink-gray-5">Date</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="registration in stats.recent_registrations"
                  :key="registration.name"
                  class="border-t border-outline-gray-1"
                >
                  <td class="px-5 py-3">
                    <div class="flex items-center gap-3">
                      <Avatar
                        :label="registration.attendee_name || '?'"
                        size="lg"
                        theme="blue"
                      />
                      <div class="min-w-0">
                        <p class="truncate text-sm font-medium text-ink-gray-8">
                          {{ registration.attendee_name }}
                        </p>
                        <p class="truncate text-xs text-ink-gray-5">
                          {{ registration.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td class="px-5 py-3 text-sm text-ink-gray-7">
                    {{ registration.event }}
                  </td>
                  <td class="px-5 py-3">
                    <Badge
                      :label="registration.registration_status"
                      :theme="statusTheme(registration.registration_status)"
                    />
                  </td>
                  <td class="px-5 py-3">
                    <Badge
                      :label="registration.payment_status || '—'"
                      :theme="statusTheme(registration.payment_status)"
                    />
                  </td>
                  <td class="whitespace-nowrap px-5 py-3 text-sm text-ink-gray-6">
                    {{ formatDate(registration.creation) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else-if="!dashboard.loading" class="px-5 py-10 text-center">
            <Icon icon="lucide-users-round" class="mx-auto size-8 text-ink-gray-4" />
            <p class="mt-3 text-sm font-medium text-ink-gray-7">No registrations yet</p>
            <p class="mt-1 text-sm text-ink-gray-5">
              Attendee registrations will appear here.
            </p>
          </div>
          <div v-else class="h-20 animate-pulse bg-surface-gray-1"></div>
        </section>
      </template>
    </main>

    <footer class="py-4 text-center text-xs text-ink-gray-5">Built with Frappe UI</footer>
  </div>
</template>

<style scoped>
.metric-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 210px), 1fr));
  gap: 1rem;
}

.chart-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
  gap: 1rem;
}
</style>
