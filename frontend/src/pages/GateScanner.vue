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

  onSuccess(result: { success: boolean; message: string } | string) {
    manualCheckLoading.value = ''
    attendee.value = null
    message.value = typeof result === 'string' ? result : result.message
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
  <main class="gate-scanner-page">
    <div class="gate-scanner-content">
      <Breadcrumbs :items="breadcrumbs" />

      <div class="gate-scanner-layout">
        <!-- Header -->
        <header class="gate-scanner-header">
          <div></div>
          <div></div>

          <div>
            <span>
              <Icon icon="lucide-scan-line" />
            </span>
            <div>
              <p>
                Event Management
              </p>
              <h1>
                Gate Check-in Scanner
              </h1>
              <p>
                Scan attendee QR tickets to verify and check them in.
              </p>
            </div>
          </div>
        </header>

        <section class="gate-scanner-grid">
          <!-- MANUAL CHECK-IN -->
          <div class="gate-scanner-panel gate-scanner-manual">
            <div class="gate-scanner-panel-heading">
              <span>
                <Icon icon="lucide-user-search" />
              </span>
              <div>
                <h2>Manual Check-in</h2>
                <p>Search by attendee name or email.</p>
              </div>
            </div>

            <form class="gate-scanner-search" @submit.prevent="handleManualSearch">
              <div>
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
                theme="gray"
                :loading="manualSearchLoading"
                :disabled="manualSearchLoading || manualSearchText.trim().length < 2"
              />
            </form>

            <div v-if="manualResults.length" class="gate-scanner-results">
              <div
                v-for="registration in manualResults"
                :key="registration.name"
                class="gate-scanner-result"
              >
                <div>
                  <Avatar
                    :label="registration.attendee_name || '?'"
                    size="xl"
                    shape="circle"
                    class="!bg-blue-400/10 !text-blue-300"
                  />
                  <div>
                    <p>
                      {{ registration.attendee_name || 'Unknown attendee' }}
                    </p>
                    <p>
                      {{ registration.attendee_email || '-' }}
                    </p>
                    <div>
                      <Badge
                        :label="registration.registration_status"
                        :theme="statusTheme(registration.registration_status)"
                        variant="subtle"
                        :class="{
                          '!border !border-emerald-400/15 !bg-emerald-400/[0.08] !text-emerald-300': statusTheme(registration.registration_status) === 'green',
                          '!border !border-red-400/15 !bg-red-400/[0.08] !text-red-300': statusTheme(registration.registration_status) === 'red',
                          '!border !border-amber-400/15 !bg-amber-400/[0.08] !text-amber-300': statusTheme(registration.registration_status) === 'amber',
                        }"
                      />
                      <Badge
                        :label="registration.payment_status"
                        :theme="registration.payment_status === 'Paid' ? 'green' : 'amber'"
                        variant="subtle"
                        :class="registration.payment_status === 'Paid'
                          ? '!border !border-emerald-400/15 !bg-emerald-400/[0.08] !text-emerald-300'
                          : '!border !border-amber-400/15 !bg-amber-400/[0.08] !text-amber-300'"
                      />
                      <Tooltip text="Registration ID">
                        <span>{{ registration.name }}</span>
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
              class="gate-scanner-search-state"
            >
              <Spinner />
              <LoadingText text="Searching..." />
            </div>

            <div
              v-else-if="manualSearchPerformed"
              class="gate-scanner-search-state"
            >
              <Icon icon="lucide-user-x" />
              <p>No matching attendees found.</p>
            </div>
          </div>

          <Divider />

          <!-- QR SCANNER -->
          <div class="gate-scanner-panel gate-scanner-camera">
            <div class="gate-scanner-controls">
              <Button
                label="Start Camera"
                icon-left="lucide-camera"
                variant="solid"
                theme="gray"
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

            <div class="gate-scanner-preview">
              <div id="qr-reader"></div> 
              <div
                v-if="!cameraStarted" 
                class="gate-scanner-placeholder"
              >  
                <Icon icon="lucide-qr-code" />
                <p>Camera preview appears here</p>
              </div>
            </div>
          </div>

          <!-- Status message -->
          <Alert
            :class="[
              'gate-scanner-message',
              `gate-scanner-message-${messageType}`,
            ]"
            :title="message"
            :theme="messageTheme"
          />

          <!-- Attendee details -->
          <div
            v-if="attendee"
            class="gate-scanner-panel gate-scanner-attendee"
          >
            <div class="gate-scanner-attendee-header">
              <span>
                <Icon :icon="attendee.success ? 'lucide-check' : 'lucide-alert-triangle'" />
              </span>
              <div>
                <h2>
                  {{ attendee.success ? 'Check-in Successful' : 'Already Checked In' }}
                </h2>
                <p>{{ attendee.message }}</p>
              </div>
            </div>

            <Divider />  

            <div class="gate-scanner-attendee-details">
              <div>
                <Avatar
                  :label="attendee.attendee_name"
                  size="2xl"
                  shape="circle"
                  class="!bg-blue-400/10 !text-blue-300"
                />
                <div>
                  <p>
                    Attendee Details
                  </p>
                  <p>
                    {{ attendee.attendee_name }}
                  </p>
                </div>
              </div>

              <dl class="gate-scanner-details-grid">
                <div>
                  <dt>Email Address</dt>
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
                  <dt>Ticket Type</dt>
                  <dd>{{ attendee.ticket_type }}</dd>
                </div> 
                <div>
                  <dt>Payment Status</dt>
                  <dd> 
                    <Badge 
                      :label="attendee.payment_status"
                      :theme="attendee.payment_status === 'Paid' ? 'green' : 'amber'"
                      variant="subtle"
                      :class="attendee.payment_status === 'Paid'
                        ? '!border !border-emerald-400/15 !bg-emerald-400/[0.08] !text-emerald-300'
                        : '!border !border-amber-400/15 !bg-amber-400/[0.08] !text-amber-300'"
                    />
                  </dd>
                </div>
                <div>
                  <dt>Registration Status</dt>
                  <dd>
                    <Badge
                      :label="attendee.registration_status"
                      :theme="statusTheme(attendee.registration_status)"
                      variant="subtle"
                      :class="{
                        '!border !border-emerald-400/15 !bg-emerald-400/[0.08] !text-emerald-300': statusTheme(attendee.registration_status) === 'green',
                        '!border !border-red-400/15 !bg-red-400/[0.08] !text-red-300': statusTheme(attendee.registration_status) === 'red',
                        '!border !border-amber-400/15 !bg-amber-400/[0.08] !text-amber-300': statusTheme(attendee.registration_status) === 'amber',
                      }"
                    />
                  </dd>  
                </div>
                <div>
                  <dt>Check-in Time</dt>
                  <dd>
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