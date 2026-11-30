<script setup lang="ts">
import { ref, computed, onBeforeUnmount } from 'vue'
import {
  Alert,
  Avatar,
  Badge,
  Breadcrumbs,
  Button,
  Divider,
  Icon,
  LoadingText,
  Spinner,
  TextInput,
  Tooltip,
  createResource
} from 'frappe-ui'
import { Html5Qrcode } from 'html5-qrcode'

interface AttendeeDetails {
  success: boolean
  message: string
  attendee_name: string
  attendee_email: string
  registration_id: string
  event: string
  ticket_type: string
  payment_status: string
  registration_status: string
  checkin_time: string | null
}

const cameraStarted = ref(false)
const loading = ref(false)
const message = ref('Click Start Camera to scan tickets.')
const messageType = ref('info')
const attendee = ref<AttendeeDetails | null>(null)
const manualSearchText = ref('')
const manualSearchLoading = ref(false)
const manualCheckLoading = ref('')
const manualResults = ref<any[]>([])
const manualSearchPerformed = ref(false)

const breadcrumbs = [
  { label: 'Events', route: '/events' },
  { label: 'Check-in' }
]

const messageTheme = computed(() => {
  if (messageType.value === 'success') return 'green'
  if (messageType.value === 'error') return 'red'
  return 'blue'
})

let scanner: Html5Qrcode | null = null

const checkIn = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.check_in_with_qr',

  makeParams(params: { token: string }) {
    return params
  },

  onSuccess(result: AttendeeDetails) {
    loading.value = false
    message.value = result.message
    messageType.value = result.success ? 'success' : 'error'
    attendee.value = result
    stopCamera()
  },

  onError(error: any) {
    loading.value = false
    attendee.value = null
    message.value =
      error?.messages?.[0] || 'Invalid ticket or check-in failed.'
    messageType.value = 'error'
  }
})

const searchAttendees = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.search_attendees_for_checkin',

  makeParams(params: { search_text: string }) {
    return params
  },

  onSuccess(results: any[]) {
    manualSearchLoading.value = false
    manualResults.value = results || []
    manualSearchPerformed.value = true
  },

  onError(error: any) {
    manualSearchLoading.value = false
    manualResults.value = []
    manualSearchPerformed.value = false
    message.value =
      error?.messages?.[0] || 'Unable to search attendees.'
    messageType.value = 'error'
  }
})

const manualCheckIn = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.manual_checkin',

  makeParams(params: { registration_name: string }) {
    return params
  },

  onSuccess(result: string) {
    manualCheckLoading.value = ''
    attendee.value = null
    message.value = result
    messageType.value = 'success'
    stopCamera()
    searchAttendees.submit({ search_text: manualSearchText.value.trim() })
  },

  onError(error: any) {
    manualCheckLoading.value = ''
    message.value =
      error?.messages?.[0] || 'Manual check-in failed.'
    messageType.value = 'error'
  }
})

async function handleScan(decodedText: string) {
  if (loading.value) return

  loading.value = true
  attendee.value = null
  message.value = 'Verifying ticket...'
  messageType.value = 'info'

  await checkIn.submit({ token: decodedText })
}

async function handleManualSearch() {
  const searchText = manualSearchText.value.trim()
  if (searchText.length < 2) {
    manualResults.value = []
    manualSearchPerformed.value = false
    message.value = 'Enter at least 2 characters to search attendees.'
    messageType.value = 'error'
    return
  }

  manualSearchLoading.value = true
  await searchAttendees.submit({ search_text: searchText })
}

async function handleManualCheckIn(registrationName: string) {
  if (manualCheckLoading.value) return

  manualCheckLoading.value = registrationName
  attendee.value = null
  message.value = 'Checking in attendee...'
  messageType.value = 'info'

  await manualCheckIn.submit({ registration_name: registrationName })
}

async function startCamera() {
  try {
    attendee.value = null
    message.value = 'Starting camera...'
    messageType.value = 'info'

    if (!scanner) {
      scanner = new Html5Qrcode('qr-reader')
    }

    await scanner.start(
      { facingMode: 'environment' },
      {
        fps: 10,
        qrbox: { width: 250, height: 250 }
      },
      handleScan,
      () => {}
    )

    cameraStarted.value = true
    message.value = 'Camera started. Scan an attendee QR code.'
  } catch (error) {
    message.value =
      'Unable to start camera. Please allow camera permission and try again.'
    messageType.value = 'error'
    console.error(error)
  }
}

async function stopCamera() {
  if (scanner && cameraStarted.value) {
    try {
      await scanner.stop()
      await scanner.clear()
    } catch (error) {
      console.error(error)
    }
  }

  cameraStarted.value = false
}

function statusTheme(status: string) {
  if (status === 'Cancelled') return 'red'
  return ['Confirmed', 'Checked In'].includes(status) ? 'green' : 'amber'
}

onBeforeUnmount(() => {
  if (scanner && cameraStarted.value) {
    scanner.stop().catch(console.error)
  }
})
</script>

<template>
  <main class="min-h-screen bg-surface-gray-1 px-3 py-6 sm:px-4 sm:py-8">
    <div class="mx-auto max-w-2xl space-y-4">
      <Breadcrumbs :items="breadcrumbs" />

      <div class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base shadow-md">
        <!-- Header -->
        <header class="relative isolate overflow-hidden bg-gradient-to-br from-surface-gray-9 via-surface-gray-8 to-surface-gray-7 p-8 text-white">
          <div class="pointer-events-none absolute -right-20 -top-24 size-64 rounded-full border border-white/10 shadow-[0_0_0_28px_rgba(255,255,255,0.03),0_0_0_58px_rgba(255,255,255,0.02)]"></div>
          <div class="pointer-events-none absolute -bottom-28 left-1/3 size-60 rounded-full bg-white/5 blur-3xl"></div>

          <div class="relative flex items-start gap-4">
            <span class="grid size-12 shrink-0 place-items-center rounded-full bg-white/10 text-white ring-4 ring-white/10">
              <Icon icon="lucide-scan-line" class="size-6" />
            </span>
            <div>
              <p class="text-xs font-semibold uppercase tracking-[0.25em] text-white/60">
                Event Management
              </p>
              <h1 class="mt-2 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
                Gate Check-in Scanner
              </h1>
              <p class="mt-2 text-sm text-white/70">
                Scan attendee QR tickets to verify and check them in.
              </p>
            </div>
          </div>
        </header>

        <section class="space-y-6 p-4 sm:p-8">
          <!-- MANUAL CHECK-IN -->
          <div class="space-y-4 rounded-5 border border-outline-gray-1 bg-surface-gray-1 p-4 sm:p-5">
            <div class="flex items-start gap-3">
              <span class="grid size-10 shrink-0 place-items-center rounded-5 bg-surface-blue-2 text-ink-blue-7">
                <Icon icon="lucide-user-search" class="size-5" />
              </span>
              <div>
                <h2 class="text-lg font-semibold text-ink-gray-9">Manual Check-in</h2>
                <p class="mt-0.5 text-sm text-ink-gray-6">Search by attendee name or email.</p>
              </div>
            </div>

            <form class="flex flex-col gap-2 sm:flex-row" @submit.prevent="handleManualSearch">
              <div class="min-w-0 flex-1">
                <TextInput
                  v-model="manualSearchText"
                  type="search"
                  placeholder="Attendee name or email"
                  autocomplete="off"
                />
              </div>
              <Button
                type="submit"
                label="Search"
                icon-left="lucide-search"
                variant="solid"
                theme="blue"
                :loading="manualSearchLoading"
                :disabled="manualSearchLoading || manualSearchText.trim().length < 2"
              />
            </form>

            <div v-if="manualResults.length" class="space-y-2">
              <div
                v-for="registration in manualResults"
                :key="registration.name"
                class="flex flex-col gap-3 rounded-5 border border-outline-gray-1 bg-surface-base p-4 transition-shadow hover:shadow-md sm:flex-row sm:items-center sm:justify-between"
              >
                <div class="flex min-w-0 items-center gap-3">
                  <Avatar :label="registration.attendee_name || '?'" size="xl" shape="circle" />
                  <div class="min-w-0">
                    <p class="break-words font-semibold text-ink-gray-9">
                      {{ registration.attendee_name || 'Unknown attendee' }}
                    </p>
                    <p class="break-all text-sm text-ink-gray-6">
                      {{ registration.attendee_email || '-' }}
                    </p>
                    <div class="mt-2 flex flex-wrap items-center gap-2">
                      <Badge
                        :label="registration.registration_status"
                        :theme="statusTheme(registration.registration_status)"
                        variant="subtle"
                      />
                      <Badge
                        :label="registration.payment_status"
                        :theme="registration.payment_status === 'Paid' ? 'green' : 'amber'"
                        variant="subtle"
                      />
                      <Tooltip text="Registration ID">
                        <span class="font-mono text-xs text-ink-gray-5">{{ registration.name }}</span>
                      </Tooltip>
                    </div>
                  </div>
                </div>

                <Button
                  :label="registration.registration_status === 'Checked In' ? 'Checked In' : 'Check In'"
                  :icon-left="registration.registration_status === 'Checked In' ? 'lucide-check' : 'lucide-log-in'"
                  variant="solid"
                  theme="green"
                  :loading="manualCheckLoading === registration.name"
                  :disabled="registration.registration_status !== 'Confirmed' || !!manualCheckLoading"
                  @click="handleManualCheckIn(registration.name)"
                />
              </div>
            </div>

            <div
              v-else-if="manualSearchLoading"
              class="flex items-center justify-center gap-2 py-3"
            >
              <Spinner class="size-4" />
              <LoadingText text="Searching..." />
            </div>

            <div
              v-else-if="manualSearchPerformed"
              class="flex flex-col items-center gap-2 rounded-5 border border-dashed border-outline-gray-2 bg-surface-base p-6 text-center"
            >
              <Icon icon="lucide-user-x" class="size-8 text-ink-gray-4" />
              <p class="text-sm text-ink-gray-6">No matching attendees found.</p>
            </div>
          </div>

          <Divider />

          <!-- QR SCANNER -->
          <div class="space-y-4">
            <div class="flex flex-wrap justify-center gap-3">
              <Button
                label="Start Camera"
                icon-left="lucide-camera"
                variant="solid"
                theme="blue"
                :disabled="cameraStarted || loading"
                :loading="loading"
                @click="startCamera"
              />
              <Button
                label="Stop Camera"
                icon-left="lucide-camera-off"
                variant="subtle"
                :disabled="!cameraStarted"
                @click="stopCamera"
              />
            </div>

            <div class="mx-auto w-full max-w-md overflow-hidden rounded-6 border border-outline-gray-2 bg-surface-gray-2">
              <div id="qr-reader" class="w-full"></div>
              <div
                v-if="!cameraStarted"
                class="flex flex-col items-center gap-2 p-8 text-center"
              >
                <Icon icon="lucide-qr-code" class="size-10 text-ink-gray-4" />
                <p class="text-sm text-ink-gray-5">Camera preview appears here</p>
              </div>
            </div>
          </div>

          <!-- Status message -->
          <Alert :title="message" :theme="messageTheme" />

          <!-- Attendee details -->
          <div
            v-if="attendee"
            class="overflow-hidden rounded-6 border border-outline-gray-1 bg-surface-base shadow-sm"
          >
            <div
              class="flex items-center gap-4 p-5"
              :class="attendee.success ? 'bg-surface-green-1' : 'bg-surface-amber-1'"
            >
              <span
                class="grid size-11 shrink-0 place-items-center rounded-full text-white"
                :class="attendee.success ? 'bg-surface-green-5' : 'bg-surface-amber-5'"
              >
                <Icon :icon="attendee.success ? 'lucide-check' : 'lucide-alert-triangle'" class="size-5" />
              </span>
              <div class="min-w-0">
                <h2
                  class="text-lg font-semibold"
                  :class="attendee.success ? 'text-ink-green-8' : 'text-ink-amber-8'"
                >
                  {{ attendee.success ? 'Check-in Successful' : 'Already Checked In' }}
                </h2>
                <p class="text-sm text-ink-gray-6">{{ attendee.message }}</p>
              </div>
            </div>

            <Divider />

            <div class="p-5">
              <div class="mb-4 flex items-center gap-3">
                <Avatar :label="attendee.attendee_name" size="2xl" shape="circle" />
                <div class="min-w-0">
                  <p class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5">
                    Attendee Details
                  </p>
                  <p class="break-words text-lg font-semibold text-ink-gray-9">
                    {{ attendee.attendee_name }}
                  </p>
                </div>
              </div>

              <dl class="divide-y divide-outline-gray-1">
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Email Address</dt>
                  <dd class="break-all text-sm font-semibold text-ink-gray-9 sm:text-right">{{ attendee.attendee_email }}</dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Registration ID</dt>
                  <dd class="break-all font-mono text-sm font-semibold text-ink-gray-9 sm:text-right">{{ attendee.registration_id }}</dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Event</dt>
                  <dd class="break-words text-sm font-semibold text-ink-gray-9 sm:text-right">{{ attendee.event }}</dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Ticket Type</dt>
                  <dd class="text-sm font-semibold text-ink-gray-9 sm:text-right">{{ attendee.ticket_type }}</dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Payment Status</dt>
                  <dd>
                    <Badge
                      :label="attendee.payment_status"
                      :theme="attendee.payment_status === 'Paid' ? 'green' : 'amber'"
                      variant="subtle"
                    />
                  </dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Registration Status</dt>
                  <dd>
                    <Badge
                      :label="attendee.registration_status"
                      :theme="statusTheme(attendee.registration_status)"
                      variant="subtle"
                    />
                  </dd>
                </div>
                <div class="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between sm:gap-4">
                  <dt class="text-sm text-ink-gray-5">Check-in Time</dt>
                  <dd class="text-sm font-semibold text-ink-gray-9 sm:text-right">
                    {{ attendee.checkin_time
                      ? new Date(attendee.checkin_time).toLocaleString()
                      : 'Not available' }}
                  </dd>
                </div>
              </dl>
            </div>
          </div>
        </section>
      </div>
    </div>
  </main>
</template>