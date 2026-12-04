<script setup>
import {
  Avatar,
  Button,
  Icon,
  createResource
} from 'frappe-ui'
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
    icon: 'lucide-calendar-days',
    iconClass: 'bg-blue-500/10 text-blue-400',
  },
  {
    key: 'registrations',
    title: 'Total registrations',
    value: stats.value.total_registrations || 0,
    icon: 'lucide-ticket',
    iconClass: 'bg-violet-500/10 text-violet-400',
    sparkline: {
      data: monthlyTrends.value.map(item => item.registrations),
      type: 'area',
    },
  },
  {
    key: 'confirmed',
    title: 'Confirmed',
    value: stats.value.confirmed_registrations || 0,
    icon: 'lucide-circle-check',
    iconClass: 'bg-emerald-500/10 text-emerald-400',
  },
  {
    key: 'checked-in',
    title: 'Checked in',
    value: stats.value.checked_in || 0,
    icon: 'lucide-door-open',
    iconClass: 'bg-amber-500/10 text-amber-400',
  },
  {
    key: 'revenue',
    title: 'Total revenue',
    value: formatCurrency(stats.value.total_revenue),
    icon: 'lucide-indian-rupee',
    iconClass: 'bg-slate-500/10 text-slate-400',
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
  return new Date(date).toLocaleDateString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  })
}

</script>

<template>
  <div class="dashboard-page min-h-screen bg-[#09090b] font-sans text-zinc-100">
    <header class="dashboard-header sticky top-0 z-50 border-b border-white/[0.08] bg-[#09090b]/95 backdrop-blur">
      <div class="mx-auto flex h-[4.5rem] w-full max-w-7xl items-center justify-between px-4 sm:px-6">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500/15 text-blue-400 ring-1 ring-inset ring-blue-400/20">
            <Icon icon="lucide-calendar-days" class="h-5 w-5" />
          </span>
          <div class="leading-tight">
            <p class="text-sm font-semibold tracking-wide text-zinc-100">Event Management</p>
            <p class="mt-1 text-xs text-zinc-500">Organizer workspace</p>
          </div>
        </div>
        <div class="dashboard-header-actions flex items-center gap-3">
          <span class="hidden rounded-full border border-blue-400/20 bg-blue-400/10 px-3 py-1.5 text-xs font-medium text-blue-300 sm:inline-flex">
            Organizer
          </span>
          <Button
            label="Refresh"
            icon-left="lucide-refresh-cw"
            variant="outline"
            theme="gray"
            class="!h-9 !border-white/10 !bg-white/[0.04] !text-zinc-200 hover:!bg-white/[0.08]"
            :loading="dashboard.loading"
            @click="dashboard.reload()"
          />
        </div>
      </div>
    </header>

    <main class="dashboard-main mx-auto w-full max-w-7xl flex-1 px-4 py-9 sm:px-6 lg:py-11">
      <section class="space-y-2">
        <p class="text-xs font-semibold uppercase tracking-[0.18em] text-blue-400">Overview</p>
        <h1 class="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
          Organizer dashboard
        </h1>
        <p class="text-sm text-zinc-400">
          An overview of your events and registrations.
        </p>
      </section>

      <section aria-label="Event statistics" class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        <div
          v-for="metric in metrics"
          :key="metric.key"
          class="group relative overflow-hidden rounded-2xl border border-white/[0.08] bg-[#111113] p-5 shadow-[0_8px_30px_rgba(0,0,0,0.12)] transition duration-200 hover:-translate-y-0.5 hover:border-white/[0.14] hover:bg-[#151518]"
        >
          <div class="flex items-start justify-between">
            <div>
              <p class="text-xs font-medium uppercase tracking-[0.12em] text-zinc-500">
                {{ metric.title }}
              </p>
              <p class="mt-3 text-2xl font-semibold tracking-tight text-zinc-100">
                {{ metric.value }}
              </p>
            </div>
            <span class="flex h-10 w-10 items-center justify-center rounded-xl ring-1 ring-inset ring-white/[0.04]" :class="metric.iconClass">
              <Icon :icon="metric.icon" class="h-4 w-4" />
            </span>
          </div>
          <div v-if="metric.sparkline?.data.length" class="mt-4 h-8">
            <div class="flex h-full items-end gap-1">
              <div
                v-for="(val, i) in metric.sparkline.data.slice(-10)"
                :key="i"
                class="w-full rounded-t-sm bg-blue-400/35 transition-colors group-hover:bg-blue-400/60"
                :style="{ height: `${Math.max(10, (val / Math.max(1, ...metric.sparkline.data)) * 100)}%` }"
              />
            </div>
          </div>
        </div>
      </section>

      <div
        v-if="dashboard.error"
        class="flex items-start gap-3 rounded-2xl border border-red-400/20 bg-red-400/[0.08] p-4 text-sm text-red-300"
      >
        <Icon icon="lucide-circle-alert" class="mt-0.5 h-5 w-5 shrink-0" />
        <div>
          <p class="font-semibold">Unable to load dashboard</p>
          <p class="mt-1 text-red-200/70">Please check your login and permissions.</p>
        </div>
      </div>

      <template v-else>
        <section aria-label="Event trends" class="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div class="dashboard-panel rounded-2xl border border-white/[0.08] bg-[#111113] p-5 sm:p-6">
            <div class="flex items-center justify-between border-b border-white/[0.07] pb-4">
              <div>
                <p class="text-xs font-semibold uppercase tracking-[0.12em] text-zinc-500">Trends</p>
                <h2 class="mt-1 text-base font-semibold text-zinc-100">Monthly registrations</h2>
              </div>
              <span class="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-400/10 text-blue-300">
                <Icon icon="lucide-trending-up" class="h-4 w-4" />
              </span>
            </div>
            <div v-if="monthlyTrends.length" class="mt-6 space-y-5">
              <div v-for="item in monthlyTrends" :key="item.month" class="flex items-center gap-4 text-sm">
                <span class="w-16 shrink-0 font-medium text-zinc-400">{{ item.month }}</span>
                <div class="h-2 flex-1 overflow-hidden rounded-full bg-white/[0.07]">
                  <div
                    class="h-full rounded-full bg-blue-400 transition-all duration-700"
                    :style="{ width: `${(item.registrations / maxRegistrations) * 100}%` }"
                  ></div>
                </div>
                <strong class="w-10 shrink-0 text-right font-semibold tabular-nums text-zinc-200">
                  {{ item.registrations }}
                </strong>
              </div>
            </div>
            <div v-else-if="dashboard.loading" class="mt-6 space-y-5">
              <div v-for="row in 4" :key="row" class="flex animate-pulse items-center gap-4">
                <div class="h-4 w-16 rounded bg-white/[0.08]"></div>
                <div class="h-2 flex-1 rounded-full bg-white/[0.05]"></div>
                <div class="h-4 w-8 rounded bg-white/[0.08]"></div>
              </div>
            </div>
            <p v-else class="mt-6 text-sm text-zinc-500">No data available yet.</p>
          </div>

          <div class="dashboard-panel rounded-2xl border border-white/[0.08] bg-[#111113] p-5 sm:p-6">
            <div class="flex items-center justify-between border-b border-white/[0.07] pb-4">
              <div>
                <p class="text-xs font-semibold uppercase tracking-[0.12em] text-zinc-500">Earnings</p>
                <h2 class="mt-1 text-base font-semibold text-zinc-100">Monthly revenue</h2>
              </div>
              <span class="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-400/10 text-emerald-300">
                <Icon icon="lucide-wallet" class="h-4 w-4" />
              </span>
            </div>
            <div v-if="monthlyTrends.length" class="mt-6 space-y-5">
              <div v-for="item in monthlyTrends" :key="item.month" class="flex items-center gap-4 text-sm">
                <span class="w-16 shrink-0 font-medium text-zinc-400">{{ item.month }}</span>
                <div class="h-2 flex-1 overflow-hidden rounded-full bg-white/[0.07]">
                  <div
                    class="h-full rounded-full bg-emerald-400 transition-all duration-700"
                    :style="{ width: `${(item.revenue / maxRevenue) * 100}%` }"
                  ></div>
                </div>
                <strong class="w-24 shrink-0 text-right font-semibold tabular-nums text-zinc-200">
                  {{ formatCurrency(item.revenue) }}
                </strong>
              </div>
            </div>
            <div v-else-if="dashboard.loading" class="mt-6 space-y-5">
              <div v-for="row in 4" :key="row" class="flex animate-pulse items-center gap-4">
                <div class="h-4 w-16 rounded bg-white/[0.08]"></div>
                <div class="h-2 flex-1 rounded-full bg-white/[0.05]"></div>
                <div class="h-4 w-16 rounded bg-white/[0.08]"></div>
              </div>
            </div>
            <p v-else class="mt-6 text-sm text-zinc-500">No data available yet.</p>
          </div>
        </section>

        <section class="overflow-hidden rounded-2xl border border-white/[0.08] bg-[#111113] shadow-[0_8px_30px_rgba(0,0,0,0.12)]">
          <div class="flex items-center justify-between border-b border-white/[0.07] px-5 py-5 sm:px-6">
            <div>
              <p class="text-xs font-semibold uppercase tracking-[0.12em] text-zinc-500">Latest activity</p>
              <h2 class="mt-1 text-base font-semibold text-zinc-100">Recent registrations</h2>
            </div>
            <Button
              label="View all"
              variant="ghost"
              class="!text-zinc-300 hover:!bg-white/[0.06] hover:!text-white"
            />
          </div>

          <div v-if="stats.recent_registrations?.length" class="overflow-x-auto">
            <table class="dashboard-table w-full min-w-[720px] text-left text-sm">
              <thead class="bg-white/[0.025] text-xs uppercase tracking-wider text-zinc-500">
                <tr>
                  <th class="px-6 py-4 font-semibold">Attendee</th>
                  <th class="px-6 py-4 font-semibold">Event</th>
                  <th class="px-6 py-4 font-semibold">Registration</th>
                  <th class="px-6 py-4 font-semibold">Payment</th>
                  <th class="px-6 py-4 font-semibold">Date</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-white/[0.06]">
                <tr
                  v-for="registration in stats.recent_registrations"
                  :key="registration.name"
                  class="transition-colors hover:bg-white/[0.035]"
                >
                  <td class="px-6 py-4">
                    <div class="flex items-center gap-3">
                      <Avatar
                        :label="registration.attendee_name || '?'"
                        size="lg"
                        class="!bg-blue-400/10 !text-blue-300 ring-1 ring-inset ring-blue-300/10"
                      />
                      <div class="min-w-0">
                        <p class="truncate font-medium text-zinc-100">
                          {{ registration.attendee_name || 'Attendee' }}
                        </p>
                        <p class="truncate text-xs text-zinc-500">
                          {{ registration.attendee_email }}
                        </p>
                      </div>
                    </div>
                  </td>
                  <td class="px-6 py-4 font-medium text-zinc-300">
                    {{ registration.event }}
                  </td>
                  <td class="px-6 py-4">
                    <span
                      class="inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-medium"
                      :class="{
                        'border-emerald-400/15 bg-emerald-400/[0.08] text-emerald-300': ['confirmed', 'checked in'].includes(registration.registration_status?.toLowerCase()),
                        'border-amber-400/15 bg-amber-400/[0.08] text-amber-300': ['pending', 'draft'].includes(registration.registration_status?.toLowerCase()),
                        'border-red-400/15 bg-red-400/[0.08] text-red-300': ['cancelled', 'failed'].includes(registration.registration_status?.toLowerCase())
                      }"
                    >
                      {{ registration.registration_status || '—' }}
                    </span>
                  </td>
                  <td class="px-6 py-4">
                    <span
                      class="inline-flex items-center rounded-full border px-2.5 py-1 text-xs font-medium"
                      :class="{
                        'border-emerald-400/15 bg-emerald-400/[0.08] text-emerald-300': ['paid'].includes(registration.payment_status?.toLowerCase()),
                        'border-amber-400/15 bg-amber-400/[0.08] text-amber-300': ['pending', 'unpaid'].includes(registration.payment_status?.toLowerCase()),
                        'border-red-400/15 bg-red-400/[0.08] text-red-300': ['failed', 'refunded'].includes(registration.payment_status?.toLowerCase())
                      }"
                    >
                      {{ registration.payment_status || '—' }}
                    </span>
                  </td>
                  <td class="px-6 py-4 text-zinc-500">
                    {{ formatDate(registration.creation) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          
          <div
            v-else-if="!dashboard.loading"
            class="flex flex-col items-center px-6 py-16 text-center"
          >
            <span class="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-white/[0.08] bg-white/[0.04] text-zinc-400">
              <Icon icon="lucide-users-round" class="h-6 w-6" />
            </span>
            <p class="text-base font-semibold text-zinc-100">No registrations yet</p>
            <p class="mt-1 text-sm text-zinc-500">
              Attendee registrations will appear here.
            </p>
          </div>
          
          <div v-else class="space-y-4 px-6 py-4">
            <div v-for="row in 3" :key="row" class="flex animate-pulse items-center gap-4">
              <div class="h-10 w-10 rounded-full bg-white/[0.08]"></div>
              <div class="flex-1 space-y-2">
                <div class="h-4 w-1/3 rounded bg-white/[0.08]"></div>
                <div class="h-3 w-1/4 rounded bg-white/[0.05]"></div>
              </div>
            </div>
          </div>
        </section>
      </template>
    </main>

    <footer class="border-t border-white/[0.06] py-6 text-center text-xs text-zinc-600">
      Powered by Frappe UI
    </footer>
  </div>
</template>