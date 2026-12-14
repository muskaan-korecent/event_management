<script setup lang="ts">
import { computed } from 'vue'
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Icon,
  PageHeader,
  PageHeaderTitle,
  Spinner,
  createResource,
} from 'frappe-ui'
import { useRoute, useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

const route = useRoute()
const router = useRouter()
const registrationName = String(route.params.name)

const registration = createResource({
  url: 'event_management.event_management.doctype.event_registration.api.get_ticket_details',
  params: { registration_name: registrationName },
  auto: true
})

interface TicketDetails {
  name: string
  event: string
  attendee_name: string
  attendee_email: string
  attendee_phone: string
  ticket_type: string
  ticket_price: number
  total_amount: number
  payment_status: string
  registration_status: string
  qr_code_data: string
}

const data = computed(() => registration.data as TicketDetails | null)
const isConfirmed = computed(() =>
  Boolean(data.value && ['Confirmed', 'Checked In'].includes(data.value.registration_status))
)
const isCancelled = computed(() => data.value?.registration_status === 'Cancelled')
const qrImage = computed(() => {
  const raw = data.value?.qr_code_data?.trim() || ''
  if (/^(data:|https?:|\/files\/|\/private\/files\/)/.test(raw)) return raw
  if (raw.startsWith('iVBOR')) return `data:image/png;base64,${raw}`
  if (/^(<svg|<\?xml)/.test(raw)) {
    return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(raw)}`
  }
  return ''
})

const statusTheme = computed(() => {
  if (isConfirmed.value) return 'green'
  if (isCancelled.value) return 'red'
  return 'amber'
})

const details = computed(() => {
  const d = data.value
  if (!d) return []
  return [
    { label: 'Ticket type', value: d.ticket_type, icon: 'lucide-ticket' },
    { label: 'Pass no.', value: d.name, icon: 'lucide-hash' },
    { label: 'Phone', value: d.attendee_phone, icon: 'lucide-phone' },
    { label: 'Ticket price', value: formatPrice(d.ticket_price), icon: 'lucide-tag' },
    { label: 'Total amount', value: formatPrice(d.total_amount), icon: 'lucide-credit-card' },
    { label: 'Payment', value: d.payment_status, icon: 'lucide-shield-check' },
  ]
})

function formatPrice(price: number) {
  return `₹${Number(price || 0).toFixed(2)}`
}

function downloadTicket() {
  window.print()
}
</script>

<template>
  <div class="min-h-screen bg-surface-gray-1 print:bg-surface-white">
    <PageHeader class="bg-surface-base print:hidden">
      <PageHeaderTitle title="Event pass" />
      <div class="flex items-center gap-2">
        <Button
          label="My registrations"
          icon-left="lucide-ticket"
          variant="ghost"
          @click="router.push('/my-registrations')"
        />
        <SignOutButton />
      </div>
    </PageHeader>

    <main class="mx-auto w-full max-w-4xl px-4 py-10">
      <div v-if="registration.loading" class="flex justify-center py-16">
        <Spinner class="size-5" />
      </div>

      <Alert
        v-else-if="registration.error"
        title="Unable to load your pass"
        description="Please try again or contact the organizer."
        theme="red"
        :primary-action="{ label: 'Try again', onClick: () => registration.reload() }"
      />

      <article
        v-else-if="data"
        class="overflow-hidden rounded-8 border border-outline-gray-2 bg-surface-base shadow-sm print:shadow-none"
      >
        <header class="flex flex-wrap items-center justify-between gap-4 border-b border-outline-gray-2 p-6 sm:p-8">
          <div class="min-w-0">
            <p class="text-sm-medium text-ink-gray-5">Event pass</p>
            <h1 class="mt-2 break-words text-7xl-bold text-ink-gray-9">{{ data.event }}</h1>
          </div>
          <Badge :label="data.registration_status" :theme="statusTheme" size="lg" />
        </header>

        <div class="flex flex-col md:flex-row print:flex-row">
          <section class="min-w-0 flex-1 p-6 sm:p-8">
            <div class="flex items-center gap-4">
              <Avatar :label="data.attendee_name" size="3xl" />
              <div class="min-w-0">
                <p class="break-words text-3xl-semibold text-ink-gray-9">{{ data.attendee_name }}</p>
                <p class="mt-1 break-all text-base text-ink-gray-5">{{ data.attendee_email }}</p>
              </div>
            </div>

            <dl class="mt-8 grid grid-cols-1 gap-x-6 gap-y-7 sm:grid-cols-2">
              <div v-for="item in details" :key="item.label" class="flex min-w-0 gap-3">
                <Icon :icon="item.icon" class="size-5 shrink-0 text-ink-gray-5" />
                <div class="min-w-0">
                  <dt class="text-sm text-ink-gray-5">{{ item.label }}</dt>
                  <dd class="mt-1 break-words text-lg-medium text-ink-gray-9">{{ item.value || 'Not provided' }}</dd>
                </div>
              </div>
            </dl>
          </section>

          <aside
            class="flex flex-col items-center justify-center gap-4 border-t border-dashed border-outline-gray-3 p-6 text-center sm:p-8 md:w-80 md:shrink-0 md:border-l md:border-t-0 print:border-l print:border-t-0"
          >
            <Alert
              v-if="isCancelled"
              title="Pass cancelled"
              description="Not valid for entry."
              theme="red"
              class="w-full text-left"
            />
            <template v-else-if="qrImage">
              <div class="rounded-6 border border-outline-gray-2 bg-surface-white p-3">
                <img :src="qrImage" alt="Entry QR code" class="size-52 object-contain" />
              </div>
              <p class="text-base-medium text-ink-gray-8">
                {{ isConfirmed ? 'Scan at entry' : 'Entry is subject to approval' }}
              </p>
              <Button
                label="Download pass"
                icon-left="lucide-download"
                variant="solid"
                size="lg"
                class="w-full print:hidden"
                @click="downloadTicket"
              />
            </template>
            <template v-else>
              <p class="text-sm text-ink-gray-5">QR code unavailable</p>
              <Button label="Refresh" @click="registration.reload()" />
            </template>
          </aside>
        </div>
      </article>
    </main>
  </div>
</template>