<script setup lang="ts">
import { Alert, Button, Divider, Icon, Spinner, TabButtons, TextInput, createResource } from 'frappe-ui'
import type { TabButton } from 'frappe-ui'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SignOutButton from '../components/SignOutButton.vue'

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
const authModeOptions: TabButton[] = [
  { value: 'login', label: 'Sign in', iconLeft: 'lucide-log-in' },
  { value: 'signup', label: 'Register', iconLeft: 'lucide-user-round-plus' }
]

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
    && /^\/(events(?:\/|$)|event\/|book-ticket\/|booking\/|ticket\/|my-registrations(?:\/|$)|gate-scanner(?:\/|$))/.test(returnTo)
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

function changeFormMode(mode: string | number) {
  if (mode !== 'login' && mode !== 'signup') return
  formMode.value = mode
  errorMessage.value = ''
  successMessage.value = ''
  verificationRequired.value = false
  verificationCode.value = ''
  verificationId.value = ''
}
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-surface-base px-3 py-10 text-ink-gray-8 sm:px-5">
    <main class="w-full max-w-[420px]">
      <header class="mb-6 text-center">
        <div class="mx-auto mb-3 flex size-10 items-center justify-center rounded-5 bg-surface-gray-2 text-ink-gray-7">
          <Icon icon="lucide-calendar-days" class="size-5" aria-hidden="true" />
        </div>
        <h1 class="text-xl-semibold text-ink-gray-9">Event Management</h1>
        <p class="mt-1 text-p-sm text-ink-gray-5">Attendee portal</p>
      </header>

      <section class="rounded-6 border border-outline-gray-1 bg-surface-base p-5 shadow-sm sm:p-6">
        <div class="mb-5">
          <h2 class="text-lg-semibold text-ink-gray-9">
            {{
              isLoggedIn
                ? 'Session active'
                : formMode === 'signup' && !verificationRequired
                  ? 'Create your account'
                  : verificationRequired
                    ? 'Verify your sign-in'
                    : 'Welcome back'
            }}
          </h2>
          <p class="mt-1.5 text-p-sm text-ink-gray-6">
            {{
              isLoggedIn
                ? 'You are already signed in to this session.'
                : formMode === 'signup' && !verificationRequired
                  ? 'Create an attendee account to book tickets and manage registrations.'
                  : verificationRequired
                    ? 'Enter the verification code sent to your account to continue.'
                    : 'Sign in to book tickets and manage your registrations.'
            }}
          </p>
        </div>

        <div v-if="errorMessage || successMessage" class="mb-4 space-y-3">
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
        </div>

        <div
          v-if="isCheckingProfile"
          role="status"
          aria-busy="true"
          class="flex items-center justify-center gap-2.5 py-10 text-sm text-ink-gray-5"
        >
          <Spinner class="size-4" />
          <span>Checking your account…</span>
        </div>

        <template v-else-if="!isLoggedIn">
          <TabButtons
            v-if="!verificationRequired"
            v-model="formMode"
            :options="authModeOptions"
            variant="subtle"
            size="md"
            fluid
            class="mb-5"
            aria-label="Authentication mode"
            @update:model-value="changeFormMode"
          />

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
              />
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
              />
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
            />

            <Button
              class="w-full"
              type="submit"
              :label="verificationRequired ? 'Verify and sign in' : 'Sign in'"
              variant="solid"
              theme="gray"
              size="md"
              :loading="isSubmitting"
              :disabled="isSubmitting"
            />

            <Button
              v-if="verificationRequired"
              class="w-full"
              type="button"
              label="Back to sign in"
              variant="ghost"
              theme="gray"
              size="md"
              @click="changeFormMode('login')"
            />
          </form>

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
            />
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
            />
            <Button
              class="w-full"
              type="submit"
              label="Create account"
              variant="solid"
              theme="gray"
              size="md"
              :loading="isSubmitting"
              :disabled="isSubmitting"
            />
          </form>

          <Divider class="my-4" />

          <Button
            class="w-full"
            type="button"
            label="Explore events without an account"
            variant="ghost"
            theme="gray"
            size="md"
            @click="router.push('/events')"
          />
        </template>

        <template v-else>
          <Alert title="You're already signed in" theme="blue">
            <template #description>
              <p>Sign out before creating a different Frappe account.</p>
            </template>
            <template #actions>
              <SignOutButton />
            </template>
          </Alert>

          <div class="mt-4 space-y-3">
            <Button
              v-if="errorMessage && hasReturnDestination()"
              class="w-full"
              type="button"
              label="Retry profile setup"
              variant="outline"
              theme="gray"
              size="md"
              @click="attendeeProfile.fetch()"
            />
            <Button
              class="w-full"
              type="button"
              label="Explore events"
              variant="solid"
              theme="gray"
              size="md"
              @click="router.push('/events')"
            />
          </div>
        </template>
      </section>

      <p class="mt-5 flex items-center justify-center gap-1.5 text-xs text-ink-gray-5">
        <Icon icon="lucide-shield-check" class="size-3.5" aria-hidden="true" />
        Your account is securely managed by Frappe.
      </p>
    </main>
  </div>
</template>