<script setup lang="ts">
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const bookingReference = String(route.params.reference)

interface TicketGroupItem {
  name: string
  attendee_name: string
  ticket_type: string
  registration_status: string
  payment_status: string
  ticket_price: number
  total_amount: number
  has_qr_code: boolean
}

interface TicketGroup {
  booking_reference: string
  event: string
  ticket_type: string
  total_tickets: number
  total_amount: number
  payment_status: string
  tickets: TicketGroupItem[]
}

interface ResourceError {
  messages?: string[]
}

const group = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.get_ticket_group_details',
  params: {
    booking_reference: bookingReference
  },
  auto: true
})

const data = computed(() => group.data as TicketGroup | null)
const ticketsWithQr = computed(() =>
  data.value?.tickets.filter(ticket => ticket.has_qr_code) || []
)
const ticketsNotConfirmed = computed(() =>
  data.value?.tickets.filter(ticket =>
    !['Confirmed', 'Checked In'].includes(ticket.registration_status)
  ) || []
)
const bookingError = computed(() => {
  const error = group.error as ResourceError | null
  return error?.messages?.join('\n')
    || 'The booking service could not load this booking. Please refresh or contact the event organizer.'
})

function openTicket(ticket: TicketGroupItem) {
  if (!ticket.has_qr_code) return
  router.push(`/ticket/${encodeURIComponent(ticket.name)}`)
}

function formatPrice(price: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}
</script>

<template>
  <div class="min-h-full bg-surface-gray-1">
    <header class="border-b border-outline-gray-1 bg-surface-base">
      <div class="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8">
        <div class="flex items-center gap-3">
          <span class="grid size-10 place-items-center rounded-5 bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-calendar-days" class="size-5" />
          </span>
          <div>
            <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
              Event Management
            </p>
            <p class="text-sm font-semibold text-ink-gray-8">Attendee portal</p>
          </div>
        </div>

        <Button
          label="Browse events"
          icon-left="lucide-arrow-left"
          variant="outline"
          @click="router.push('/events')"
        />
      </div>
    </header>

    <main class="mx-auto max-w-5xl space-y-6 px-4 py-6 sm:px-6 sm:py-8 lg:px-8">
      <div v-if="group.loading" class="rounded-6 border border-outline-gray-1 bg-surface-base p-8 text-center shadow-sm" role="status" aria-busy="true">
        <span class="mx-auto grid size-12 place-items-center rounded-full bg-surface-blue-1 text-ink-blue-7">
          <span class="size-6 animate-spin rounded-full border-2 border-outline-gray-2 border-t-ink-blue-6"></span>
        </span>
        <p class="mt-4 text-sm font-medium text-ink-gray-7">Getting your booking ready...</p>
        <span class="sr-only">Loading booking details</span>
      </div>

      <div v-else-if="group.error">
        <Alert title="Unable to load booking details" theme="red">
          <template #description>
            <p class="whitespace-pre-line">{{ bookingError }}</p>
          </template>
          <template #actions>
            <Button
              label="Try again"
              icon-left="lucide-refresh-cw"
              size="sm"
              variant="outline"
              @click="group.reload()"
            />
          </template>
        </Alert>
      </div>

      <Alert
        v-else-if="!data"
        title="Booking not found"
        description="This booking may have expired or is no longer available."
        theme="amber"
      />

      <template v-else>
        <!-- Hero -->
        <section class="relative isolate overflow-hidden rounded-6 bg-gradient-to-br from-surface-gray-9 via-surface-gray-8 to-surface-gray-7 px-5 py-8 text-white shadow-md sm:px-8 sm:py-10">
          <div class="pointer-events-none absolute -right-24 -top-40 size-80 rounded-full border border-white/10 shadow-[0_0_0_32px_rgba(255,255,255,0.03),0_0_0_64px_rgba(255,255,255,0.02)]"></div>
          <div class="pointer-events-none absolute -bottom-36 left-1/3 size-72 rounded-full bg-white/5 blur-3xl"></div>

          <div class="relative flex flex-col gap-7 sm:flex-row sm:items-center sm:justify-between">
            <div class="flex items-start gap-4">
              <span class="grid size-12 shrink-0 place-items-center rounded-full bg-surface-green-5 text-white ring-4 ring-white/15">
                <Icon icon="lucide-check" class="size-6" />
              </span>
              <div>
                <Badge label="Booking received" theme="green" variant="subtle" />
                <h1 class="mt-3 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                  You’re on the list!
                </h1>
                <p class="mt-2 max-w-xl text-sm leading-6 text-white/70 sm:text-base">
                  Your tickets for <strong class="font-semibold text-white">{{ data.event }}</strong>
                  are ready to view. Keep this reference handy.
                </p>
                <div class="mt-4 flex flex-wrap items-center gap-2">
                  <Badge
                    :label="`Payment ${data.payment_status}`"
                    :theme="data.payment_status === 'Paid' ? 'green' : 'amber'"
                    variant="subtle"
                  />
                  <Badge
                    :label="`${data.total_tickets} ${data.total_tickets === 1 ? 'ticket' : 'tickets'}`"
                    theme="blue"
                    variant="subtle"
                  />
                </div>
              </div>
            </div>

            <div class="relative h-fit self-start rounded-5 border border-white/20 bg-white/10 px-4 py-3 sm:w-72 sm:shrink-0 sm:self-center">
              <p class="text-xs font-medium uppercase tracking-[0.14em] text-white/60">
                Booking reference
              </p>
              <p class="mt-2 break-all font-mono text-sm font-semibold text-white">
                {{ data.booking_reference }}
              </p>
            </div>
          </div>
        </section>

        <!-- Stats -->
        <section class="grid grid-cols-[repeat(auto-fit,minmax(min(100%,14rem),1fr))] gap-3">
          <div class="rounded-5 border border-outline-gray-1 bg-surface-base p-4 shadow-sm transition-shadow hover:shadow-md">
            <div class="flex items-center gap-3">
              <span class="grid size-11 place-items-center rounded-5 bg-surface-blue-2 text-ink-blue-7">
                <Icon icon="lucide-ticket" class="size-5" />
              </span>
              <div class="min-w-0">
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Ticket type</p>
                <p class="mt-1 truncate font-semibold text-ink-gray-9">{{ data.ticket_type }}</p>
              </div>
            </div>
          </div>
          <div class="rounded-5 border border-outline-gray-1 bg-surface-base p-4 shadow-sm transition-shadow hover:shadow-md">
            <div class="flex items-center gap-3">
              <span class="grid size-11 place-items-center rounded-5 bg-surface-green-2 text-ink-green-7">
                <Icon icon="lucide-users-round" class="size-5" />
              </span>
              <div>
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Attendees</p>
                <p class="mt-1 font-semibold text-ink-gray-9">
                  {{ data.total_tickets }} {{ data.total_tickets === 1 ? 'ticket' : 'tickets' }}
                </p>
              </div>
            </div>
          </div>
          <div class="rounded-5 border border-outline-gray-1 bg-surface-base p-4 shadow-sm transition-shadow hover:shadow-md">
            <div class="flex items-center gap-3">
              <span class="grid size-11 place-items-center rounded-5 bg-surface-amber-2 text-lg font-semibold text-ink-amber-7">
                ₹
              </span>
              <div>
                <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Total amount</p>
                <p class="mt-1 font-semibold text-ink-gray-9">{{ formatPrice(data.total_amount) }}</p>
              </div>
            </div>
          </div>
        </section>

        <!-- Tickets -->
        <section class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base shadow-sm">
          <div class="flex flex-wrap items-end justify-between gap-3 border-b border-outline-gray-1 px-5 py-5 sm:px-6">
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Your reservation</p>
              <h2 class="mt-1 text-xl font-semibold text-ink-gray-9">Tickets &amp; attendees</h2>
            </div>
            <Badge :label="`${data.tickets.length} ${data.tickets.length === 1 ? 'ticket' : 'tickets'}`" theme="gray" variant="subtle" />
          </div>

          <div class="space-y-3 p-4 sm:p-5">
            <article
              v-for="(ticket, index) in data.tickets"
              :key="ticket.name"
              class="group flex flex-col gap-4 rounded-5 border border-outline-gray-1 border-l-4 border-l-outline-blue-3 bg-surface-base p-4 transition-shadow hover:shadow-md sm:flex-row sm:items-center sm:justify-between sm:p-5"
            >
              <div class="flex min-w-0 items-start gap-3">
                <span class="grid size-11 shrink-0 place-items-center rounded-5 bg-surface-blue-1 text-ink-blue-7 transition-colors group-hover:bg-surface-blue-2">
                  <Icon icon="lucide-ticket-check" class="size-5" />
                </span>
                <div class="min-w-0">
                  <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">Ticket {{ index + 1 }}</p>
                  <h3 class="mt-0.5 break-words font-semibold text-ink-gray-9">
                    {{ ticket.attendee_name }}
                  </h3>
                  <p class="mt-1 text-sm text-ink-gray-6">
                    {{ ticket.ticket_type }} <span class="mx-1 text-ink-gray-4">·</span> {{ formatPrice(ticket.ticket_price) }}
                  </p>
                  <div class="mt-3 flex flex-wrap gap-2">
                    <Badge
                      :label="ticket.registration_status"
                      :theme="ticket.registration_status === 'Cancelled'
                        ? 'red'
                        : ['Confirmed', 'Checked In'].includes(ticket.registration_status) ? 'green' : 'amber'"
                      variant="subtle"
                    />
                    <Badge
                      :label="ticket.payment_status"
                      :theme="ticket.payment_status === 'Paid' ? 'green' : 'amber'"
                      variant="subtle"
                    />
                  </div>
                </div>
              </div>

              <div class="flex items-center justify-between gap-3 sm:justify-end">
                <div v-if="!ticket.has_qr_code" class="flex items-center gap-2 text-sm text-ink-gray-5">
                  <Icon icon="lucide-clock-3" class="size-4 shrink-0" />
                  <span>QR code pending</span>
                </div>
                <Button
                  v-else
                  label="View ticket"
                  icon-right="lucide-arrow-up-right"
                  variant="solid"
                  theme="blue"
                  class="w-full sm:w-auto"
                  @click="openTicket(ticket)"
                />
              </div>
            </article>
          </div>

          <div class="space-y-3 px-4 pb-4 sm:px-5 sm:pb-5">
            <Alert
              v-if="ticketsWithQr.length < data.total_tickets"
              title="Some QR codes are not available yet"
              description="Refresh the booking status to retry."
              theme="amber"
            />
            <Alert
              v-else-if="ticketsNotConfirmed.length"
              title="Some registrations are not confirmed"
              description="Cancelled registrations cannot be used for entry."
              theme="amber"
            />

            <div class="flex flex-col-reverse justify-between gap-3 border-t border-outline-gray-1 pt-4 sm:flex-row sm:items-center">
              <p class="flex items-center gap-2 text-xs text-ink-gray-5">
                <Icon icon="lucide-shield-check" class="size-4 shrink-0 text-ink-green-6" />
                Keep your ticket ready when arriving at the event.
              </p>
              <Button
                label="Refresh status"
                icon-left="lucide-refresh-cw"
                variant="outline"
                :loading="group.loading"
                @click="group.reload()"
              />
            </div>
          </div>
        </section>
      </template>
    </main>
  </div>
</template>