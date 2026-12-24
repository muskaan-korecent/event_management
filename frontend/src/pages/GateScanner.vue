<script setup lang="ts">
import { ref, computed, onBeforeUnmount } from 'vue'
import {
  Alert,
  Avatar,
  Badge,
  Button,
  FormControl,
  Icon,
  LoadingText,
  PageHeader,
  PageHeaderTitle,
  Spinner,
  Tooltip,
  createResource
} from 'frappe-ui'
import { List, ListCell, ListRow, ListRows } from 'frappe-ui/list'
import { Html5Qrcode } from 'html5-qrcode' 
import SignOutButton from '../components/SignOutButton.vue'

interface AttendeeDetails {
  attendee_name: string
  attendee_email: string
  registration_id: string
  event: string
  ticket_type: string
  payment_status: string
  registration_status: string
  checkin_date: string
  checkin_time: string | null
  gate: string
}

interface ManualAttendee {
  name: string
  attendee_name?: string
  attendee_email?: string
  registration_status: string
  payment_status: string
  checked_in_today: boolean
  checkin_gate_today?: string | null
}

const gateName = ref('')
const cameraStarted = ref(false)
const loading = ref(false)
const message = ref('Click Start Camera to scan tickets.')
const messageType = ref<'info' | 'success' | 'error'>('info')
const attendee = ref<AttendeeDetails | null>(null)
const manualSearchText = ref('')
const manualSearchLoading = ref(false) 
const manualCheckLoading = ref('')
const manualResults = ref<ManualAttendee[]>([])
const manualSearchPerformed = ref(false)

const messageTheme = computed(() => {
  if (messageType.value === 'error') return 'red' 
  return 'blue'
})

let scanner: Html5Qrcode | null = null 

const checkIn = createResource({
  url: 'event_management.event_management.doctype.event_registration.event_registration.check_in_with_qr',

  makeParams(params: { token: string; gate_name: string }) {
    return params
  },

  onSuccess(result: AttendeeDetails) {
    loading.value = false
    message.value = `Checked in at ${result.gate} for ${result.checkin_date}.`
    messageType.value = 'success'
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

  onSuccess(results: ManualAttendee[]) {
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

  makeParams(params: { registration_name: string; gate_name: string }) {
    return params
  },

  onSuccess() {
    manualCheckLoading.value = ''
    attendee.value = null
    message.value = 'Check-in successful!'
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
  if (!requireGateName()) return

  loading.value = true
  attendee.value = null
  message.value = 'Verifying ticket...'
  messageType.value = 'info'

  await checkIn.submit({ token: decodedText, gate_name: gateName.value.trim() })
}

function requireGateName() {
  if (gateName.value.trim()) return true

  message.value = 'Enter the gate name before checking in.'
  messageType.value = 'error'
  return false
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
  if (!requireGateName()) return

  manualCheckLoading.value = registrationName
  attendee.value = null
  message.value = 'Checking in attendee...'
  messageType.value = 'info'

  await manualCheckIn.submit({
    registration_name: registrationName,
    gate_name: gateName.value.trim(),
  })
}

async function startCamera() {
  if (!requireGateName()) return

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
  return ['Confirmed', 'Checked In'].includes(status) ? 'blue' : 'gray'
}

onBeforeUnmount(() => {
  if (scanner && cameraStarted.value) {
    scanner.stop().catch(console.error)
  }
})
</script>

<template>
  <div class="gate-scanner-page min-h-screen bg-surface-gray-1 text-ink-gray-9">
    <PageHeader class="gate-scanner-page-header sticky top-0 z-50 !min-h-[72px] !border-outline-gray-2 !bg-surface-base !px-4 sm:!px-6">
      <div class="mx-auto flex w-full max-w-7xl items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <span class="flex h-10 w-10 items-center justify-center rounded-xl bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-scan-line" class="h-5 w-5" />
          </span>
          <div>
            <PageHeaderTitle title="Event Management" />
            <p class="mt-0.5 text-xs text-ink-gray-5">Organizer workspace</p>
          </div>
        </div>
        <div class="flex items-center gap-3">
          <Badge label="Organizer" theme="blue" variant="subtle" class="max-sm:hidden" />
          <SignOutButton />
        </div>
      </div>
    </PageHeader>

    <main class="gate-scanner-main mx-auto w-full max-w-7xl flex-1 px-4 py-9 sm:px-6">
      <section class="space-y-2">
        <p class="text-xs font-semibold uppercase tracking-[0.16em] text-ink-blue-7">Operations</p>
        <h1 class="text-2xl font-semibold tracking-tight text-ink-gray-9 sm:text-3xl">
          Gate check-in scanner
        </h1>
        <p class="text-sm text-ink-gray-6">
          Scan attendee QR tickets or find an attendee by name or email.
        </p>
      </section>

      <div class="gate-scanner-panel mb-4 max-w-md">
          <FormControl
            v-model="gateName"
            type="text"
            label="Gate / entrance"
            placeholder="For example, Gate A"
            autocomplete="off"
            size="sm"
          />
          <p class="mt-1 text-xs text-ink-gray-5">
            Use the same gate name for all scans at this entrance.
          </p>
      </div>

      <section class="gate-scanner-grid" aria-label="Check-in tools">
        <div class="gate-scanner-panel gate-scanner-manual">
          <div class="gate-scanner-panel-heading">
            <span class="bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-user-search" class="h-5 w-5" />
            </span>
            <div>
              <h2>Manual check-in</h2>
              <p>Search by attendee name or email.</p>
            </div>
          </div>

          <form class="gate-scanner-search" @submit.prevent="handleManualSearch">
            <FormControl
              v-model="manualSearchText"
              type="search"
              label="Attendee name or email"
              placeholder="Search attendees"
              autocomplete="off"
              size="sm"
            />
            <Button
              type="submit"
              label="Search"
              icon-left="lucide-search"
              variant="solid"
              theme="blue"
              class="!h-9"
              :loading="manualSearchLoading"
              :disabled="manualSearchLoading || manualSearchText.trim().length < 2"
            />
          </form>

          <div v-if="manualResults.length" class="gate-scanner-results overflow-x-auto">
            <List :columns="['minmax(0, 1fr)', 'auto']" class="min-w-[34rem] text-sm">
              <ListRows :items="manualResults" row-key="name" v-slot="{ item: registration }">
                <ListRow :value="registration.name" class="gate-scanner-result min-h-14 py-3">
                  <ListCell class="gap-3">
                    <Avatar
                      :label="registration.attendee_name || '?'"
                      size="lg"
                      theme="blue"
                    />
                    <div class="min-w-0">
                      <p class="truncate text-sm font-medium text-ink-gray-9">
                        {{ registration.attendee_name || 'Unknown attendee' }}
                      </p>
                      <p class="truncate text-xs text-ink-gray-5">
                        {{ registration.attendee_email || '-' }}
                      </p>
                      <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
                        <Badge
                          :label="registration.registration_status === 'Checked In'
                            ? 'Attended before'
                            : registration.registration_status"
                          :theme="statusTheme(registration.registration_status)"
                          variant="subtle"
                        />
                        <Badge
                          v-if="registration.checked_in_today"
                          :label="`Today · ${registration.checkin_gate_today || 'Gate unknown'}`"
                          theme="green"
                          variant="subtle"
                        />
                        <Badge
                          :label="registration.payment_status"
                          :theme="registration.payment_status === 'Paid' ? 'blue' : 'gray'"
                          variant="subtle"
                        />
                        <Tooltip text="Registration ID">
                          <span class="text-xs text-ink-gray-5">{{ registration.name }}</span>
                        </Tooltip>
                      </div>
                    </div>
                  </ListCell>
                  <ListCell class="justify-end">
                    <Button
                      :label="registration.checked_in_today ? 'Checked in today' : 'Check in'"
                      :icon-left="registration.checked_in_today ? 'lucide-check' : 'lucide-log-in'"
                      variant="solid"
                      theme="blue"
                      :loading="manualCheckLoading === registration.name"
                      :disabled="registration.checked_in_today
                        || !['Confirmed', 'Checked In'].includes(registration.registration_status)
                        || registration.payment_status !== 'Paid'
                        || !gateName.trim()
                        || !!manualCheckLoading"
                      @click="handleManualCheckIn(registration.name)"
                    />
                  </ListCell>
                </ListRow>
              </ListRows>
            </List>
          </div>

          <div v-else-if="manualSearchLoading" class="gate-scanner-search-state" role="status">
            <Spinner />
            <LoadingText text="Searching..." />
          </div>

          <div v-else-if="manualSearchPerformed" class="gate-scanner-search-state" role="status">
            <Icon icon="lucide-user-x" class="h-5 w-5" />
            <p>No matching attendees found.</p>
          </div>
        </div>

        <div class="gate-scanner-panel gate-scanner-camera">
          <div class="gate-scanner-panel-heading">
            <span class="bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-qr-code" class="h-5 w-5" />
            </span>
            <div>
              <h2>QR scanner</h2>
              <p>Use the device camera to scan an attendee ticket.</p>
            </div>
          </div>

          <div class="gate-scanner-controls">
            <Button
              label="Start camera"
              icon-left="lucide-camera"
              variant="solid"
              theme="blue"
              :disabled="cameraStarted || loading || !gateName.trim()"
              :loading="loading"
              @click="startCamera"
            />
            <Button
              label="Stop camera"
              icon-left="lucide-camera-off"
              variant="outline"
              theme="gray"
              :disabled="!cameraStarted"
              @click="stopCamera"
            />
          </div>

          <div class="gate-scanner-preview">
            <div id="qr-reader"></div>
            <div v-if="!cameraStarted" class="gate-scanner-placeholder">
              <Icon icon="lucide-scan-line" class="h-8 w-8" />
              <p>Camera preview appears here</p>
            </div>
          </div>
        </div>

        <Alert
          class="gate-scanner-message"
          :title="message"
          :theme="messageTheme"
        />
      </section>

      <section v-if="attendee" class="gate-scanner-panel gate-scanner-attendee">
        <div class="gate-scanner-attendee-header">
          <span class="bg-surface-blue-2 text-ink-blue-7">
            <Icon icon="lucide-check" />
          </span>
          <div>
            <h2>Check-in successful</h2>
          </div>
        </div>

        <div class="gate-scanner-attendee-details">
          <div>
            <Avatar :label="attendee.attendee_name" size="xl" theme="blue" />
            <div>
              <p>Attendee details</p>
              <p>{{ attendee.attendee_name }}</p>
            </div>
          </div>

          <dl class="gate-scanner-details-grid">
            <div>
              <dt>Email address</dt>
              <dd>{{ attendee.attendee_email }}</dd>
            </div>
            <div>
              <dt>Registration ID</dt>
              <dd>{{ attendee.registration_id }}</dd>
            </div>
            <div>
              <dt>Event</dt>
              <dd>{{ attendee.event }}</dd>
            </div>
            <div>
              <dt>Ticket type</dt>
              <dd>{{ attendee.ticket_type }}</dd>
            </div>
            <div>
              <dt>Payment status</dt>
              <dd>
                <Badge
                  :label="attendee.payment_status"
                  :theme="attendee.payment_status === 'Paid' ? 'blue' : 'gray'"
                  variant="subtle"
                />
              </dd>
            </div>
            <div>
              <dt>Gate</dt>
              <dd>{{ attendee.gate }}</dd>
            </div>
            <div>
              <dt>Event day</dt>
              <dd>{{ attendee.checkin_date }}</dd>
            </div>
            <div>
              <dt>Registration status</dt>
              <dd>
                <Badge
                  :label="attendee.registration_status"
                  :theme="statusTheme(attendee.registration_status)"
                  variant="subtle"
                />
              </dd>
            </div>
            <div>
              <dt>Check-in time</dt>
              <dd>
                {{ attendee.checkin_time
                  ? new Date(attendee.checkin_time).toLocaleString()
                  : 'Not available' }}
              </dd>
            </div>
          </dl>
        </div>
      </section>
    </main>
  </div>
</template>