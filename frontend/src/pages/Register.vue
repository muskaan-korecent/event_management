<script setup lang="ts">
import { Alert, Button, Divider, Icon, Spinner, TextInput, createResource } from 'frappe-ui'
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
  <div class="flex min-h-screen flex-col bg-[#F7F8FA]">
    <!-- ================= HEADER ================= -->
    <header class="sticky top-0 z-20 border-b border-[#E5E7EB] bg-white/95 backdrop-blur">
      <div class="mx-auto flex h-20 w-full max-w-7xl items-center justify-between px-6 sm:px-8">
        <button class="flex items-center gap-3.5" @click="router.push('/')">
          <span class="flex h-11 w-11 items-center justify-center rounded-xl bg-[#2563EB] shadow-sm">
            <Icon icon="lucide-calendar-days" class="h-5 w-5 text-white" />
          </span>
          <div class="text-left leading-tight">
            <p class="text-base font-semibold text-[#111827]">Event Management</p>
            <p class="text-[13px] text-[#6B7280]">Attendee portal</p>
          </div>
        </button>

        <Button
          label="Back to events"
          icon-left="lucide-arrow-left"
          variant="ghost"
          theme="gray"
          size="md"
          @click="router.push('/events')"
        />
      </div>
    </header>

    <!-- ================= MAIN ================= -->
    <main class="flex flex-1 items-center justify-center px-4 py-12 sm:px-6 sm:py-16">
      <div class="w-full max-w-[1040px]">
        <div class="grid overflow-hidden rounded-[24px] border border-[#E5E7EB] bg-white shadow-sm lg:grid-cols-[1.1fr_1fr]">
          
          <!-- ================= LEFT: BRAND PANEL ================= -->
          <aside class="relative hidden flex-col justify-between bg-[#0F172A] p-12 text-white lg:flex">
            <div class="pointer-events-none absolute inset-0 opacity-[0.06]">
              <svg class="h-full w-full" xmlns="http://www.w3.org/2000/svg">
                <defs>
                  <pattern id="grid-auth" width="32" height="32" patternUnits="userSpaceOnUse">
                    <path d="M 32 0 L 0 0 0 32" fill="none" stroke="white" stroke-width="1" />
                  </pattern>
                </defs>
                <rect width="100%" height="100%" fill="url(#grid-auth)" />
              </svg>
            </div>

            <div class="relative">
              <span class="inline-flex items-center gap-2 rounded-full bg-[#1E293B] px-3.5 py-1.5 text-[13px] font-medium text-[#93C5FD]">
                <span class="h-1.5 w-1.5 rounded-full bg-[#60A5FA]" />
                Attendee account
              </span>
            </div>

            <div class="relative space-y-6">
              <h2 class="text-4xl font-semibold leading-[1.15] tracking-tight">
                Your pass to every
                <span class="text-[#60A5FA]">great experience.</span>
              </h2>
              <p class="max-w-sm text-[15px] leading-8 text-[#94A3B8]">
                Create a secure attendee profile to book tickets, reserve seats, and keep
                all your registrations in one place.
              </p>

              <ul class="space-y-4 pt-2 text-[15px] text-[#CBD5E1]">
                <li class="flex items-center gap-3">
                  <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-[9px] bg-white/10">
                    <Icon icon="lucide-check" class="h-4 w-4" />
                  </span>
                  One-click sign-in with your Frappe session
                </li>
                <li class="flex items-center gap-3">
                  <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-[9px] bg-white/10">
                    <Icon icon="lucide-check" class="h-4 w-4" />
                  </span>
                  Secure profile linked to your verified email
                </li>
                <li class="flex items-center gap-3">
                  <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-[9px] bg-white/10">
                    <Icon icon="lucide-check" class="h-4 w-4" />
                  </span>
                  Instant access to tickets and history
                </li>
              </ul>
            </div>

            <div class="relative flex items-center gap-2 text-xs text-[#64748B]">
              <Icon icon="lucide-shield-check" class="h-3.5 w-3.5" />
              <span>Your data is securely stored with Frappe.</span>
            </div>
          </aside>

          <!-- ================= RIGHT: FORM PANEL ================= -->
          <section class="flex flex-col justify-center p-8 sm:p-12">
            <!-- Mobile brand -->
            <div class="mb-10 flex flex-col items-center text-center lg:hidden">
              <span class="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-[#2563EB] shadow-sm">
                <Icon icon="lucide-calendar-days" class="h-5 w-5 text-white" />
              </span>
              <p class="text-base font-semibold text-[#111827]">Event Management</p>
              <p class="text-xs text-[#6B7280]">Attendee portal</p>
            </div>

            <div class="mx-auto w-full max-w-[380px]">
              <!-- Heading -->
              <div class="mb-8">
                <h1 class="text-2xl font-semibold tracking-tight text-[#111827]">
                  {{
                    isLoggedIn
                      ? 'Session active'
                      : formMode === 'signup' && !verificationRequired
                        ? 'Create your account'
                        : verificationRequired
                          ? 'Verify your sign-in'
                          : 'Welcome back'
                  }}
                </h1>
                <p class="mt-2 text-[15px] leading-relaxed text-[#6B7280]">
                  {{
                    isLoggedIn
                      ? 'You are already signed in to this session.'
                      : formMode === 'signup' && !verificationRequired
                        ? 'Set up an attendee profile to book tickets and manage your events.'
                        : verificationRequired
                          ? 'Enter the verification code sent to your account to continue.'
                          : 'Sign in to your attendee profile to book tickets and manage your events.'
                  }}
                </p>
              </div>

              <!-- Alerts -->
              <div v-if="errorMessage || successMessage" class="mb-6 space-y-3">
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

              <!-- Checking -->
              <div
                v-if="isCheckingProfile"
                role="status"
                aria-busy="true"
                class="flex items-center justify-center gap-2.5 rounded-[12px] bg-[#F7F8FA] py-12 text-sm text-[#6B7280]"
              >
                <Spinner class="h-4 w-4" />
                <span>Checking your account…</span>
              </div>

              <!-- ================= GUEST ================= -->
              <template v-else-if="!isLoggedIn">
                <!-- Segmented tabs -->
                <div
                  v-if="!verificationRequired"
                  class="mb-6 flex rounded-[10px] border border-[#E5E7EB] bg-[#F3F4F6] p-1.5"
                  role="tablist"
                  aria-label="Authentication mode"
                >
                  <button
                    type="button"
                    role="tab"
                    :aria-selected="formMode === 'login'"
                    class="flex flex-1 items-center justify-center gap-2 rounded-[7px] px-4 py-2.5 text-sm font-medium transition-colors"
                    :class="formMode === 'login'
                      ? 'bg-white text-[#111827] shadow-sm'
                      : 'text-[#6B7280] hover:text-[#111827]'"
                    @click="changeFormMode('login')"
                  >
                    <Icon icon="lucide-log-in" class="h-4 w-4" />
                    Sign in
                  </button>
                  <button
                    type="button"
                    role="tab"
                    :aria-selected="formMode === 'signup'"
                    class="flex flex-1 items-center justify-center gap-2 rounded-[7px] px-4 py-2.5 text-sm font-medium transition-colors"
                    :class="formMode === 'signup'
                      ? 'bg-white text-[#111827] shadow-sm'
                      : 'text-[#6B7280] hover:text-[#111827]'"
                    @click="changeFormMode('signup')"
                  >
                    <Icon icon="lucide-user-round-plus" class="h-4 w-4" />
                    Register
                  </button>
                </div>

                <!-- Login form -->
                <form
                  v-if="formMode === 'login'"
                  class="space-y-5"
                  @submit.prevent="submitLogin"
                >
                  <template v-if="!verificationRequired">
                    <!-- Using native Frappe UI prop for icons to prevent overlap -->
                    <TextInput
                      v-model="email"
                      label="Email"
                      type="email"
                      name="email"
                      placeholder="you@example.com"
                      autocomplete="username"
                      size="lg"
                      variant="outline"
                      icon-left="lucide-mail"
                      required
                    />
                    <TextInput
                      v-model="password"
                      label="Password"
                      type="password"
                      name="password"
                      placeholder="Enter your password"
                      autocomplete="current-password"
                      size="lg"
                      variant="outline"
                      icon-left="lucide-lock"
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
                    size="lg"
                    variant="outline"
                    icon-left="lucide-shield-check"
                    required
                  />

                  <Button
                    class="w-full bg-[#111827] hover:bg-[#1F2937] text-white"
                    type="submit"
                    :label="verificationRequired ? 'Verify and sign in' : 'Sign in'"
                    :icon-left="verificationRequired ? 'lucide-shield-check' : 'lucide-log-in'"
                    variant="solid"
                    theme="gray"
                    size="lg"
                    :loading="isSubmitting"
                    :disabled="isSubmitting"
                  />

                  <Button
                    v-if="verificationRequired"
                    class="w-full"
                    type="button"
                    label="Back to sign in"
                    icon-left="lucide-arrow-left"
                    variant="ghost"
                    theme="gray"
                    size="md"
                    @click="changeFormMode('login')"
                  />
                </form>

                <!-- Register form -->
                <form
                  v-else
                  class="space-y-5"
                  @submit.prevent="submitSignup"
                >
                  <TextInput
                    v-model="fullName"
                    label="Full name"
                    type="text"
                    name="full-name"
                    placeholder="Your full name"
                    autocomplete="name"
                    size="lg"
                    variant="outline"
                    icon-left="lucide-user-round"
                    required
                  />
                  <TextInput
                    v-model="email"
                    label="Email"
                    type="email"
                    name="email"
                    placeholder="you@example.com"
                    autocomplete="email"
                    size="lg"
                    variant="outline"
                    icon-left="lucide-mail"
                    required
                  />

                  <Button
                    class="w-full bg-[#111827] hover:bg-[#1F2937] text-white"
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

                <Divider class="my-7" />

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

              <!-- ================= ALREADY SIGNED IN ================= -->
              <template v-else>
                <Alert title="You're already signed in" theme="blue">
                  <template #description>
                    <p>Sign out before creating a different Frappe account.</p>
                  </template>
                </Alert>

                <div class="mt-5 space-y-3">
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
                    class="w-full bg-[#111827] hover:bg-[#1F2937] text-white"
                    type="button"
                    label="Explore events"
                    icon-left="lucide-calendar-search"
                    variant="solid"
                    theme="gray"
                    size="lg"
                    @click="router.push('/events')"
                  />
                </div>
              </template>

              <!-- Footer note (mobile) -->
              <div class="mt-10 flex items-start gap-2 text-xs text-[#6B7280] lg:hidden">
                <Icon icon="lucide-shield-check" class="mt-0.5 h-3.5 w-3.5 shrink-0" />
                <p>Your attendee profile is securely linked to your verified Frappe account email.</p>
              </div>
            </div>
          </section>
        </div>
      </div>
    </main>

    <!-- ================= FOOTER ================= -->
    <footer class="border-t border-[#E5E7EB] bg-white">
      <div class="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-6 py-6 text-sm text-[#6B7280] sm:flex-row sm:px-8">
        <div class="flex items-center gap-2.5">
          <span class="flex h-7 w-7 items-center justify-center rounded-[7px] bg-[#2563EB]">
            <Icon icon="lucide-calendar-days" class="h-4 w-4 text-white" />
          </span>
          <span class="font-medium text-[#374151]">Event Management</span>
        </div>
        <span>Find your next experience.</span>
      </div>
    </footer>
  </div>
</template>