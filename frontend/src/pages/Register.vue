<script setup lang="ts">
import { Alert, Badge, Button, Divider, Icon, Spinner, TextInput, createResource } from 'frappe-ui'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const errorMessage = ref('')
const successMessage = ref('')
const isCheckingProfile = ref(true)
const isLoggedIn = ref(false)
const isSubmitting = ref(false)
const formMode = ref<'login' | 'signup'>('login')
const email = ref('')
const password = ref('')
const fullName = ref('')
const verificationRequired = ref(false)
const verificationCode = ref('')
const verificationPrompt = ref('')
const verificationId = ref('')

interface FrappeApiResponse {
  message?: unknown
  verification?: {
    prompt?: string
  }
  tmp_id?: string
  _server_messages?: string
}

function hasReturnDestination() {
  const returnTo = route.query.returnTo
  return typeof returnTo === 'string'
    && /^\/(events(?:\/|$)|event\/|book-ticket\/|booking\/|ticket\/|my-registrations(?:\/|$))/.test(returnTo)
}

function getReturnDestination() {
  const returnTo = route.query.returnTo
  if (!hasReturnDestination() || typeof returnTo !== 'string') {
    return '/events'
  }
  return returnTo.startsWith('/book-ticket/')
    ? returnTo.replace(/^\/book-ticket\//, '/event/')
    : returnTo
}

function finishRegistration() {
  router.push(getReturnDestination())
}

const attendeeProfile = createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_current_user_attendee',
  onSuccess() {
    isCheckingProfile.value = false
    if (hasReturnDestination()) {
      finishRegistration()
    }
  },
  onError(error: { messages?: string[] }) {
    isCheckingProfile.value = false
    errorMessage.value =
      error.messages?.join('\n') || 'Could not connect your Frappe account. Please try again.'
  }
})

const sessionUser = createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_session_user',
  method: 'GET',
  auto: true,
  onSuccess(user: string) {
    isLoggedIn.value = user !== 'Guest'
    if (isLoggedIn.value) {
      if (hasReturnDestination()) {
        attendeeProfile.fetch()
      } else {
        router.replace('/events')
      }
    } else {
      isCheckingProfile.value = false
    }
  },
  onError(error: { messages?: string[] }) {
    isCheckingProfile.value = false
    errorMessage.value =
      error.messages?.join('\n') || 'Could not check your Frappe login. Please try again.'
  }
})

async function callFrappeApi(method: string, values: Record<string, string>) {
  const csrfToken = window.csrf_token
  if (!csrfToken) {
    throw new Error('Frappe session token is missing. Refresh the page and try again.')
  }

  const response = await fetch(`/api/method/${method}`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/x-www-form-urlencoded;charset=UTF-8',
      'X-Frappe-CSRF-Token': csrfToken
    },
    body: new URLSearchParams(values)
  })

  let data: FrappeApiResponse
  try {
    data = await response.json() as FrappeApiResponse
  } catch {
    throw new Error('Frappe returned an unreadable response. Please try again.')
  }

  return { response, data }
}

function getResponseMessage(data: FrappeApiResponse) {
  if (typeof data.message === 'string') {
    return data.message
  }
  if (Array.isArray(data.message) && typeof data.message[1] === 'string') {
    return data.message[1]
  }
  if (typeof data._server_messages === 'string') {
    try {
      const messages = JSON.parse(data._server_messages) as unknown
      if (Array.isArray(messages)) {
        return messages.map((message) => {
          if (typeof message !== 'string') return ''
          try {
            const parsed = JSON.parse(message) as { message?: unknown }
            return typeof parsed.message === 'string' ? parsed.message : message
          } catch {
            return message
          }
        }).filter(Boolean).join('\n')
      }
    } catch {
      return ''
    }
  }
  return ''
}

async function finishSignIn() {
  isLoggedIn.value = true
  password.value = ''
  verificationCode.value = ''
  verificationRequired.value = false
  verificationId.value = ''

  const response = await fetch(
    '/api/method/event_management.event_management.doctype.event_attendee.api.get_session_context',
    { headers: { Accept: 'application/json' } }
  )
  if (!response.ok) {
    throw new Error(`Signed in, but Frappe could not prepare the session (${response.status}).`)
  }

  const result = await response.json() as {
    message?: { csrf_token?: string }
  }
  const csrfToken = result.message?.csrf_token
  if (!csrfToken) {
    throw new Error('Signed in, but Frappe did not provide a CSRF token.')
  }
  window.csrf_token = csrfToken
  await sessionUser.fetch()
}

async function submitLogin() {
  errorMessage.value = ''
  successMessage.value = ''
  isSubmitting.value = true

  try {
    let values: Record<string, string>
    if (verificationRequired.value) {
      values = { otp: verificationCode.value.trim(), tmp_id: verificationId.value }
    } else {
      values = { usr: email.value.trim(), pwd: password.value }
    }
    const { response, data } = await callFrappeApi('login', values)

    if (data.verification && data.tmp_id && !verificationRequired.value) {
      verificationRequired.value = true
      verificationId.value = data.tmp_id
      verificationPrompt.value = data.verification.prompt || 'Enter your verification code.'
      return
    }

    const message = getResponseMessage(data)
    if (!response.ok) {
      throw new Error(message || 'Frappe could not sign you in. Check your details and try again.')
    }
    if (data.message !== 'Logged In' && data.message !== 'No App') {
      throw new Error(message || 'Frappe did not complete sign-in. Please try again.')
    }

    await finishSignIn()
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Could not sign in. Please try again.'
  } finally {
    isSubmitting.value = false
  }
}

async function submitSignup() {
  errorMessage.value = ''
  successMessage.value = ''
  isSubmitting.value = true

  try {
    const appReturn = new URL('/event_management/register', window.location.origin)
    appReturn.searchParams.set('returnTo', getReturnDestination())
    const { response, data } = await callFrappeApi(
      'frappe.core.doctype.user.user.sign_up',
      {
        email: email.value.trim(),
        full_name: fullName.value.trim(),
        redirect_to: `${appReturn.pathname}${appReturn.search}`
      }
    )
    if (!response.ok) {
      throw new Error(getResponseMessage(data) || 'Frappe could not create your account.')
    }
    if (!Array.isArray(data.message) || typeof data.message[0] !== 'number') {
      throw new Error('Frappe returned an unexpected account-creation response.')
    }
    const message = getResponseMessage(data)
    if (data.message[0] === 0) {
      throw new Error(message || 'Frappe could not create your account.')
    }

    successMessage.value = message || 'Please check your email to continue.'
    email.value = ''
    fullName.value = ''
  } catch (error) {
    errorMessage.value = error instanceof Error
      ? error.message
      : 'Could not create your account. Please try again.'
  } finally {
    isSubmitting.value = false
  }
}

function changeFormMode(mode: 'login' | 'signup') {
  formMode.value = mode
  errorMessage.value = ''
  successMessage.value = ''
  verificationRequired.value = false
  verificationCode.value = ''
  verificationId.value = ''
}
</script>

<template>
  <main class="flex min-h-screen items-center justify-center bg-surface-gray-1 px-4 py-10">
    <section class="w-full max-w-md space-y-6">
      <!-- Brand -->
      <header class="flex flex-col items-center gap-3 text-center">
        <span class="flex h-11 w-11 items-center justify-center rounded-lg bg-surface-gray-9 text-ink-white">
          <Icon icon="lucide-calendar-days" class="h-5 w-5" />
        </span>
        <div class="leading-tight">
          <p class="text-lg font-semibold text-ink-gray-9">Event Management</p>
          <p class="text-sm text-ink-gray-5">Attendee portal</p>
        </div>
      </header>

      <!-- Card -->
      <div class="space-y-6 rounded-xl border border-outline-gray-2 bg-surface-white p-6 shadow-sm sm:p-8">
        <div class="space-y-3">
          <Badge label="Secure account access" theme="blue" variant="subtle" />
          <h1 class="text-2xl font-bold tracking-tight text-ink-gray-9">
            {{ formMode === 'signup' && !isLoggedIn ? 'Create your account' : 'Sign in or register' }}
          </h1>
          <p class="text-sm leading-relaxed text-ink-gray-6">
            Access your attendee profile to book tickets and manage your event registrations.
          </p>
        </div>

        <div class="space-y-4">
          <Alert v-if="errorMessage" title="Unable to continue" theme="red">
            <template #description>
              <p class="whitespace-pre-line">{{ errorMessage }}</p>
            </template>
          </Alert>
          <Alert v-if="successMessage" title="Request received" theme="green">
            <template #description>
              <p>{{ successMessage }}</p>
            </template>
          </Alert>

          <!-- Checking -->
          <div
            v-if="isCheckingProfile"
            role="status"
            aria-busy="true"
            class="flex items-center justify-center gap-3 rounded-lg bg-surface-gray-1 py-8 text-sm text-ink-gray-6"
          >
            <Spinner class="h-5 w-5" />
            <span>Checking your account...</span>
          </div>

          <!-- Guest -->
          <template v-else-if="!isLoggedIn">
            <!-- Login -->
            <form
              v-if="formMode === 'login'"
              class="space-y-4"
              @submit.prevent="submitLogin"
            >
              <template v-if="!verificationRequired">
                <TextInput
                  v-model="email"
                  label="Email"
                  type="email"
                  name="email"
                  placeholder="you@example.com"
                  autocomplete="username"
                  size="md"
                  variant="outline"
                  required
                >
                  <template #prefix>
                    <Icon icon="lucide-mail" class="h-4 w-4 text-ink-gray-5" />
                  </template>
                </TextInput>
                <TextInput
                  v-model="password"
                  label="Password"
                  type="password"
                  name="password"
                  placeholder="Enter your password"
                  autocomplete="current-password"
                  size="md"
                  variant="outline"
                  required
                >
                  <template #prefix>
                    <Icon icon="lucide-lock" class="h-4 w-4 text-ink-gray-5" />
                  </template>
                </TextInput>
              </template>

              <TextInput
                v-else
                v-model="verificationCode"
                :label="verificationPrompt"
                type="text"
                name="verification-code"
                placeholder="Enter code"
                autocomplete="one-time-code"
                inputmode="numeric"
                size="md"
                variant="outline"
                required
              >
                <template #prefix>
                  <Icon icon="lucide-shield-check" class="h-4 w-4 text-ink-gray-5" />
                </template>
              </TextInput>

              <Button
                class="w-full"
                type="submit"
                :label="verificationRequired ? 'Verify and sign in' : 'Sign in'"
                :icon-left="verificationRequired ? 'lucide-shield-check' : 'lucide-log-in'"
                variant="solid"
                theme="gray"
                size="lg"
                :loading="isSubmitting"
                :disabled="isSubmitting"
              />
            </form>

            <!-- Signup -->
            <form
              v-else
              class="space-y-4"
              @submit.prevent="submitSignup"
            >
              <TextInput
                v-model="fullName"
                label="Full name"
                type="text"
                name="full-name"
                placeholder="Your full name"
                autocomplete="name"
                size="md"
                variant="outline"
                required
              >
                <template #prefix>
                  <Icon icon="lucide-user-round" class="h-4 w-4 text-ink-gray-5" />
                </template>
              </TextInput>
              <TextInput
                v-model="email"
                label="Email"
                type="email"
                name="email"
                placeholder="you@example.com"
                autocomplete="email"
                size="md"
                variant="outline"
                required
              >
                <template #prefix>
                  <Icon icon="lucide-mail" class="h-4 w-4 text-ink-gray-5" />
                </template>
              </TextInput>

              <Button
                class="w-full"
                type="submit"
                label="Create account"
                icon-left="lucide-user-round-plus"
                variant="solid"
                theme="gray"
                size="lg"
                :loading="isSubmitting"
                :disabled="isSubmitting"
              />
            </form>

            <!-- Mode switch -->
            <Button
              v-if="formMode === 'login' && !verificationRequired"
              class="w-full"
              type="button"
              label="Create a public account"
              icon-left="lucide-user-round-plus"
              variant="outline"
              theme="gray"
              size="lg"
              @click="changeFormMode('signup')"
            />
            <Button
              v-else-if="!verificationRequired"
              class="w-full"
              type="button"
              label="Back to sign in"
              icon-left="lucide-log-in"
              variant="outline"
              theme="gray"
              size="lg"
              @click="changeFormMode('login')"
            />

            <Divider />

            <Button
              class="w-full"
              type="button"
              label="Explore events without an account"
              icon-left="lucide-calendar-search"
              variant="ghost"
              theme="gray"
              size="md"
              @click="router.push('/events')"
            />
          </template>

          <!-- Already signed in -->
          <template v-else>
            <Alert title="You’re already signed in" theme="blue">
              <template #description>
                <p>Sign out before creating a different Frappe account.</p>
              </template>
            </Alert>
            <Button
              v-if="errorMessage && hasReturnDestination()"
              class="w-full"
              type="button"
              label="Retry profile setup"
              icon-left="lucide-refresh-cw"
              variant="outline"
              theme="gray"
              size="lg"
              @click="attendeeProfile.fetch()"
            />
            <Button
              class="w-full"
              type="button"
              label="Explore events"
              icon-left="lucide-calendar-search"
              variant="solid"
              theme="gray"
              size="lg"
              @click="router.push('/events')"
            />
          </template>
        </div>

        <Divider />

        <div class="flex items-start gap-3 text-ink-gray-6">
          <Icon icon="lucide-shield-check" class="mt-0.5 h-4 w-4 shrink-0 text-ink-gray-5" />
          <p class="text-xs leading-relaxed">
            Your attendee profile is securely linked to your verified Frappe account email.
          </p>
        </div>
      </div>

      <p class="text-center text-sm text-ink-gray-5">
        Event access and registration, all in one place.
      </p>
    </section>
  </main>
</template>