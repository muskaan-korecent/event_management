<script setup lang="ts">
import {
  Alert,
  Badge,
  Button,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Spinner,
  createResource,
  toast,
} from 'frappe-ui'
import { List, ListCell, ListRow, ListRows } from 'frappe-ui/list'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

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
  onSuccess() {
    cancellingRegistration.value = ''
    toast.success('Registration cancelled successfully.')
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

function registrationDetails(item: Registration) {
  return [
    { name: 'id', label: 'Registration ID', value: item.name },
    { name: 'attendee', label: 'Attendee', value: item.attendee_name || '—' },
    { name: 'ticket', label: 'Ticket type', value: item.ticket_type || '—' },
    { name: 'payment', label: 'Payment status', value: item.payment_status || '—' },
    { name: 'amount', label: 'Total amount', value: formatAmount(item.total_amount) },
  ]
}
</script>

<template>
  <div class="min-h-screen bg-surface-base text-ink-gray-8">
    <PageHeader>
      <PageHeaderTitle title="My registrations" />
      <div class="flex items-center gap-2">
        <Button
          variant="ghost"
          theme="gray"
          icon="lucide-refresh-cw"
          aria-label="Refresh registrations"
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
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-[940px] space-y-6 px-3 pb-10 pt-5 sm:px-5">
      <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5">
        <div class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <Badge label="Your event passes" theme="blue" variant="subtle" size="sm" />
            <h1 class="mt-2 text-2xl-semibold text-ink-gray-9">My registrations</h1>
            <p class="mt-1.5 max-w-xl text-p-sm text-ink-gray-6">
              View your event bookings, attendee details, and tickets in one place.
            </p>
          </div>
          <div class="flex items-center gap-3 rounded-5 border border-outline-gray-1 bg-surface-gray-1 px-4 py-3">
            <span class="flex size-10 shrink-0 items-center justify-center rounded-5 bg-surface-gray-2 text-ink-gray-7">
              <Icon icon="lucide-ticket-check" class="size-5" />
            </span>
            <div>
              <p class="text-xl-semibold text-ink-gray-9">{{ displayedRegistrations.length }}</p>
              <p class="text-sm text-ink-gray-5">
                {{ displayedRegistrations.length === 1 ? 'registration' : 'registrations' }}
              </p>
            </div>
          </div>
        </div>
        <Button
          class="mt-4"
          label="Browse events"
          icon-right="lucide-arrow-right"
          variant="outline"
          theme="gray"
          @click="router.push('/events')"
        />
      </section>

      <section class="space-y-4" aria-label="Your registrations">
        <div>
          <h2 class="text-lg-semibold text-ink-gray-9">Your bookings</h2>
          <p class="mt-1 text-sm text-ink-gray-5">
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
          class="flex items-center gap-2 rounded-6 border border-outline-gray-1 bg-surface-base p-5 text-sm text-ink-gray-5"
        >
          <Spinner class="size-4" />
          Loading your registrations…
        </section>

        <div
          v-else-if="!registrationError && displayedRegistrations.length === 0"
          class="flex flex-col items-center rounded-6 border border-dashed border-outline-gray-3 bg-surface-base px-6 py-16 text-center"
        >
          <span class="mb-4 flex size-12 items-center justify-center rounded-5 bg-surface-gray-2 text-ink-gray-6">
            <Icon icon="lucide-ticket-x" class="size-6" />
          </span>
          <h3 class="text-lg-semibold text-ink-gray-9">No registrations yet</h3>
          <p class="mb-5 mt-1 max-w-sm text-p-sm text-ink-gray-6">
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
          <section
            v-for="item in displayedRegistrations"
            :key="item.name"
            class="space-y-4 rounded-6 border border-outline-gray-1 bg-surface-base p-4 sm:p-5"
          >
            <div class="flex flex-wrap items-start justify-between gap-3">
              <div class="min-w-0">
                <p class="text-xs text-ink-gray-5">Event</p>
                <h3 class="mt-1 break-words text-lg-semibold text-ink-gray-9">
                  {{ item.event }}
                </h3>
              </div>
              <Badge
                :label="item.registration_status"
                :theme="statusTheme(item.registration_status)"
                variant="subtle"
              />
            </div>

            <List :columns="['minmax(0,1fr)', 'auto']" class="list-row-px-3">
              <ListRows :items="registrationDetails(item)" v-slot="{ item: detail }">
                <ListRow :value="detail.name">
                  <ListCell class="py-2">
                    <span class="text-sm text-ink-gray-6">{{ detail.label }}</span>
                  </ListCell>
                  <ListCell class="justify-end py-2">
                    <span
                      :class="detail.name === 'amount'
                        ? 'text-sm-medium text-ink-gray-9'
                        : 'break-all text-sm-medium text-ink-gray-8'"
                    >
                      {{ detail.value }}
                    </span>
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>

            <div class="flex flex-wrap items-center gap-3 border-t border-outline-gray-1 pt-4">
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
                class="flex items-center gap-2 text-sm text-ink-gray-5"
              >
                <Icon icon="lucide-clock-3" class="size-4" />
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
          </section>
        </section>
      </section>
    </main>
  </div>
</template>
