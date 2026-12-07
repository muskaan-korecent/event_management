<script setup lang="ts">
import { Alert, Badge, Button, Icon, createResource, toast } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'

interface Registration {
  name: string
  event: string
  attendee_name: string
  ticket_type: string
  registration_status: string
  payment_status: string
  total_amount: number
  has_qr_code: boolean
  can_cancel: boolean
}

interface ResourceError {
  messages?: string[]
}

const router = useRouter()
const registrationError = ref('')
const cancellingRegistration = ref('')

const registrations = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.get_my_registrations',
  auto: true,
  onError(error: ResourceError) {
    registrationError.value =
      error.messages?.join('\n') || 'Unable to load your bookings. Please refresh and try again.'
  },
})

const displayedRegistrations = computed(
  () => (registrations.data || []) as Registration[],
)

const cancelResource = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.cancel_my_registration',
  onSuccess(result: { message?: string }) {
    cancellingRegistration.value = ''
    toast.success(result.message || 'Registration cancelled successfully.')
    registrations.reload()
  },
  onError(error: ResourceError) {
    cancellingRegistration.value = ''
    toast.error(error.messages?.join('\n') || 'Could not cancel registration.')
  },
})

function refreshRegistrations() {
  registrationError.value = ''
  registrations.reload()
}

function canViewTicket(item: Registration) {
  return item.registration_status !== 'Cancelled' && item.has_qr_code
}

function canCancelRegistration(item: Registration) {
  return item.can_cancel
}

function statusTheme(status: string) {
  const value = status.toLowerCase()
  if (['confirmed', 'checked in', 'paid'].includes(value)) return 'green'
  if (['cancelled', 'failed', 'refunded'].includes(value)) return 'red'
  return 'amber'
}

function formatAmount(amount: number) {
  return `₹${Number(amount || 0).toFixed(2)}`
}

function viewTicket(item: Registration) {
  router.push(`/ticket/${encodeURIComponent(item.name)}`)
}

function cancelRegistration(item: Registration) {
  const confirmed = window.confirm(
    `Are you sure you want to cancel registration ${item.name}?`,
  )

  if (!confirmed) return

  cancellingRegistration.value = item.name
  cancelResource.submit({ registration_name: item.name })
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-[#F7F8FA]">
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
            :loading="registrations.loading"
            @click="refreshRegistrations"
          />
          <Button
            label="Explore events"
            icon-left="lucide-calendar-search"
            variant="solid"
            theme="gray"
            @click="router.push('/events')"
          />
        </div>
      </div>
    </header>

    <main class="mx-auto w-full max-w-6xl flex-1 space-y-8 px-4 py-8 sm:px-6">
      <section class="overflow-hidden rounded-[16px] bg-[#0F172A] text-white">
        <div class="grid gap-8 p-7 sm:p-10 lg:grid-cols-[1.4fr_1fr] lg:items-center">
          <div class="space-y-5">
            <Badge
              label="YOUR EVENT PASSES"
              theme="blue"
              variant="subtle"
            />
            <div class="space-y-2">
              <h1 class="text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">
                My registrations
              </h1>
              <p class="max-w-lg text-[15px] leading-7 text-[#94A3B8]">
                View your event bookings, attendee details, and tickets in one place.
              </p>
            </div>
            <Button
              label="Browse events"
              icon-right="lucide-arrow-right"
              variant="solid"
              theme="gray"
              @click="router.push('/events')"
            />
          </div>

          <div class="rounded-[12px] border border-[#1E293B] bg-[#111C33] p-5">
            <p class="mb-4 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#64748B]">
              Your bookings
            </p>
            <div class="flex items-center gap-4">
              <span
                class="flex h-14 w-14 shrink-0 items-center justify-center rounded-[12px] bg-[#2563EB]/15 text-[#60A5FA]"
              >
                <Icon icon="lucide-ticket-check" class="h-7 w-7" />
              </span>
              <div>
                <p class="text-3xl font-semibold">{{ displayedRegistrations.length }}</p>
                <p class="text-sm text-[#94A3B8]">
                  {{ displayedRegistrations.length === 1 ? 'registration' : 'registrations' }}
                </p>
              </div>
            </div>
            <p class="mt-5 border-t border-[#1E293B] pt-4 text-sm text-[#94A3B8]">
              Your tickets and payment details are available below.
            </p>
          </div>
        </div>
      </section>

      <section class="space-y-5">
        <div>
          <h2 class="text-xl font-semibold text-[#111827]">Your bookings</h2>
          <p class="mt-0.5 text-sm text-[#6B7280]">
            {{ displayedRegistrations.length }}
            {{ displayedRegistrations.length === 1 ? 'registration' : 'registrations' }}
          </p>
        </div>

        <Alert
          v-if="registrationError"
          title="We couldn't load your registrations"
          :description="registrationError"
          theme="red"
        >
          <template #actions>
            <Button
              label="Try again"
              icon-left="lucide-refresh-cw"
              size="sm"
              variant="outline"
              :loading="registrations.loading"
              @click="refreshRegistrations"
            />
          </template>
        </Alert>

        <section
          v-if="registrations.loading && displayedRegistrations.length === 0"
          aria-label="Loading registrations"
          aria-busy="true"
          class="space-y-4"
        >
          <div
            v-for="card in 2"
            :key="card"
            class="animate-pulse rounded-[14px] border border-[#E5E7EB] bg-white p-6"
          >
            <div class="h-5 w-1/3 rounded bg-[#E5E7EB]" />
            <div class="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              <div v-for="detail in 5" :key="detail" class="space-y-2">
                <div class="h-3 w-1/2 rounded bg-[#F3F4F6]" />
                <div class="h-4 w-3/4 rounded bg-[#E5E7EB]" />
              </div>
            </div>
          </div>
          <span class="sr-only">Loading your registrations</span>
        </section>

        <div
          v-else-if="!registrationError && displayedRegistrations.length === 0"
          class="flex flex-col items-center rounded-[14px] border border-dashed border-[#D1D5DB] bg-white px-6 py-16 text-center"
        >
          <span
            class="mb-4 flex h-14 w-14 items-center justify-center rounded-[12px] bg-[#EFF6FF]"
          >
            <Icon icon="lucide-ticket-x" class="h-7 w-7 text-[#2563EB]" />
          </span>
          <h3 class="text-base font-semibold text-[#111827]">No registrations yet</h3>
          <p class="mb-5 mt-1 max-w-sm text-sm text-[#6B7280]">
            You haven't booked an event yet. Find an event and reserve your place.
          </p>
          <Button
            label="Explore events"
            icon-left="lucide-calendar-search"
            variant="solid"
            theme="gray"
            @click="router.push('/events')"
          />
        </div>

        <section v-else class="space-y-4">
          <article
            v-for="item in displayedRegistrations"
            :key="item.name"
            class="overflow-hidden rounded-[14px] border border-[#E5E7EB] bg-white shadow-sm transition-all duration-200 hover:-translate-y-0.5 hover:border-[#CBD5E1] hover:shadow-md"
          >
            <div
              class="h-1 w-full"
              :class="item.registration_status === 'Cancelled' ? 'bg-[#CBD5E1]' : 'bg-[#2563EB]'"
            />
            <div class="p-5 sm:p-6">
              <div class="flex flex-wrap items-start justify-between gap-3">
                <div class="min-w-0">
                  <p class="text-[11px] font-semibold uppercase tracking-[0.12em] text-[#6B7280]">
                    Event
                  </p>
                  <h3 class="mt-1 break-words text-lg font-semibold text-[#111827]">
                    {{ item.event }}
                  </h3>
                </div>
                <Badge
                  :label="item.registration_status"
                  :theme="statusTheme(item.registration_status)"
                  variant="subtle"
                />
              </div>

              <dl class="mt-5 grid gap-x-6 gap-y-5 border-t border-[#E5E7EB] pt-5 sm:grid-cols-2 lg:grid-cols-3">
                <div class="min-w-0">
                  <dt class="text-xs font-medium text-[#6B7280]">Registration ID</dt>
                  <dd class="mt-1 break-all text-sm font-medium text-[#1F2937]">{{ item.name }}</dd>
                </div>
                <div class="min-w-0">
                  <dt class="text-xs font-medium text-[#6B7280]">Attendee</dt>
                  <dd class="mt-1 break-words text-sm font-medium text-[#1F2937]">
                    {{ item.attendee_name || '—' }}
                  </dd>
                </div>
                <div class="min-w-0">
                  <dt class="text-xs font-medium text-[#6B7280]">Ticket type</dt>
                  <dd class="mt-1 break-words text-sm font-medium text-[#1F2937]">
                    {{ item.ticket_type || '—' }}
                  </dd>
                </div>
                <div class="min-w-0">
                  <dt class="text-xs font-medium text-[#6B7280]">Payment status</dt>
                  <dd class="mt-1 text-sm font-medium text-[#1F2937]">
                    {{ item.payment_status || '—' }}
                  </dd>
                </div>
                <div class="min-w-0">
                  <dt class="text-xs font-medium text-[#6B7280]">Total amount</dt>
                  <dd class="mt-1 text-sm font-semibold text-[#2563EB]">
                    {{ formatAmount(item.total_amount) }}
                  </dd>
                </div>
              </dl>

              <div class="mt-6 flex flex-wrap items-center gap-3 border-t border-[#E5E7EB] pt-5">
                <Button
                  v-if="canViewTicket(item)"
                  label="View ticket"
                  icon-left="lucide-ticket"
                  icon-right="lucide-arrow-right"
                  variant="solid"
                  theme="gray"
                  @click="viewTicket(item)"
                />
                <p
                  v-else-if="item.registration_status !== 'Cancelled'"
                  class="flex items-center gap-2 text-sm text-[#6B7280]"
                >
                  <Icon icon="lucide-clock-3" class="h-4 w-4" />
                  Ticket access is not available yet.
                </p>

                <Button
                  v-if="canCancelRegistration(item)"
                  label="Cancel registration"
                  icon-left="lucide-ban"
                  variant="outline"
                  theme="red"
                  :disabled="cancelResource.loading"
                  :loading="cancellingRegistration === item.name"
                  @click="cancelRegistration(item)"
                />
                <Alert
                  v-if="item.registration_status === 'Cancelled'"
                  title="Registration cancelled"
                  description="This registration has been cancelled."
                  theme="red"
                  class="w-full"
                />
              </div>
            </div>
          </article>
        </section>
      </section>
    </main>
  </div>
</template>
