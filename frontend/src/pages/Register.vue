<script setup lang="ts">
import { Alert, Badge, Button, Icon, createResource } from 'frappe-ui'
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const errorMessage = ref('')
const isCheckingProfile = ref(true)
const isLoggedIn = ref(false)

const highlights = [
  {
    icon: 'lucide-ticket',
    title: 'Instant entry pass',
    description: 'Get your ticket by email right after booking.'
  },
  {
    icon: 'lucide-calendar-check',
    title: 'Discover events',
    description: 'Browse upcoming events and book in a few taps.'
  },
  {
    icon: 'lucide-shield-check',
    title: 'Secure and private',
    description: 'Your details are only used for your bookings.'
  }
]

function getReturnDestination() {
  const returnTo = route.query.returnTo
  const validReturnPath = typeof returnTo === 'string'
    && /^\/(events(?:\/|$)|event\/|book-ticket\/|booking\/|ticket\/|my-registrations(?:\/|$))/.test(returnTo)
  return !validReturnPath
    ? '/events'
    : returnTo.startsWith('/book-ticket/')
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
    finishRegistration()
  },
  onError(error: { messages?: string[] }) {
    isCheckingProfile.value = false
    errorMessage.value =
      error.messages?.join('\n') || 'Could not connect your Frappe account. Please try again.'
  }
})

createResource({
  url: 'event_management.event_management.doctype.event_attendee.api.get_session_user',
  auto: true,
  onSuccess(user: string) {
    isLoggedIn.value = user !== 'Guest'
    if (isLoggedIn.value) {
      attendeeProfile.fetch()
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

function loginWithFrappe(mode: 'login' | 'signup') {
  errorMessage.value = ''
  const appReturn = new URL('/event_management/register', window.location.origin)
  appReturn.searchParams.set('returnTo', getReturnDestination())
  const loginUrl = new URL('/login', window.location.origin)
  loginUrl.searchParams.set('redirect-to', `${appReturn.pathname}${appReturn.search}`)
  loginUrl.hash = mode
  window.location.assign(loginUrl.toString())
}
</script>

<template>
  <main class="min-h-screen bg-surface-base lg:grid lg:grid-cols-2">
    <!-- Brand panel -->
    <aside
      class="relative hidden overflow-hidden bg-gradient-to-br from-surface-gray-9 to-surface-gray-7 p-12 lg:flex lg:flex-col lg:justify-between"
    >
      <!-- Decorative rings -->
      <div class="pointer-events-none absolute -right-32 -top-32 size-96 rounded-full border border-outline-gray-3 opacity-30"></div>
      <div class="pointer-events-none absolute -right-16 -top-16 size-64 rounded-full border border-outline-gray-3 opacity-30"></div>
      <div class="pointer-events-none absolute -bottom-40 -left-24 size-96 rounded-full border border-outline-gray-3 opacity-20"></div>

      <div class="relative flex items-center gap-3">
        <span class="grid size-10 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
          <Icon icon="lucide-calendar-days" class="size-5" />
        </span>
        <span class="text-sm font-semibold uppercase tracking-wide text-ink-white">
          Event Management
        </span>
      </div>

      <div class="relative max-w-md">
        <h2 class="text-4xl font-semibold leading-tight text-ink-white">
          Your next great event starts here.
        </h2>
        <p class="mt-4 text-base leading-7 text-ink-gray-4">
          Use your Frappe account to manage your attendee profile and book events.
        </p>

        <ul class="mt-10 space-y-6">
          <li
            v-for="item in highlights"
            :key="item.title"
            class="flex items-start gap-4"
          >
            <span class="grid size-10 shrink-0 place-items-center rounded-lg bg-surface-gray-7 text-ink-white">
              <Icon :icon="item.icon" class="size-5" />
            </span>
            <div>
              <p class="text-sm font-semibold text-ink-white">{{ item.title }}</p>
              <p class="mt-0.5 text-sm leading-6 text-ink-gray-4">{{ item.description }}</p>
            </div>
          </li>
        </ul>
      </div>

      <p class="relative text-xs text-ink-gray-4">
        Get your entry pass in minutes. See you at the event!
      </p>
    </aside>

    <!-- Form panel -->
    <section class="flex min-h-screen items-center justify-center bg-surface-gray-1 px-4 py-10 sm:px-6 lg:min-h-0 lg:bg-surface-base">
      <div class="w-full max-w-md">
        <!-- Mobile brand header -->
        <div class="mb-8 flex items-center justify-between gap-4 lg:hidden">
          <div class="flex items-center gap-3">
            <span class="grid size-10 place-items-center rounded-lg bg-surface-blue-2 text-ink-blue-7">
              <Icon icon="lucide-calendar-days" class="size-5" />
            </span>
            <div>
              <p class="text-xs font-medium uppercase tracking-wide text-ink-gray-5">
                Event Management
              </p>
              <p class="text-sm font-semibold text-ink-gray-8">Attendee portal</p>
            </div>
          </div>
          <Badge label="Frappe account" theme="blue" variant="subtle" />
        </div>

        <div class="rounded-6 border border-outline-gray-1 bg-surface-base p-6 shadow-sm sm:p-8 lg:border-0 lg:p-0 lg:shadow-none">
          <div class="hidden items-center gap-2 lg:flex">
            <Badge label="Attendee portal" theme="blue" variant="subtle" />
          </div>

          <h1 class="text-2xl font-semibold text-ink-gray-9 lg:mt-4 lg:text-3xl">
            Sign in to book
          </h1>
          <p class="mt-2 text-sm leading-6 text-ink-gray-6">
          Sign in with your Frappe account or create a public account to book events.
          </p>

          <div class="mt-8 space-y-5">
            <Alert
              v-if="errorMessage"
              title="Unable to connect"
              theme="red"
            >
              <template #description>
                <p class="whitespace-pre-line">{{ errorMessage }}</p>
              </template>
            </Alert>

            <p v-if="isCheckingProfile" class="text-sm text-ink-gray-6">
              Checking your Frappe account...
            </p>

            <div v-else-if="!isLoggedIn" class="space-y-3">
              <Button
                type="button"
                label="Sign in with Frappe"
                icon-right="lucide-arrow-right"
                variant="solid"
                theme="blue"
                size="lg"
                class="w-full"
                @click="loginWithFrappe('login')"
              />
              <Button
                type="button"
                label="Create a public account"
                icon-right="lucide-user-round-plus"
                variant="subtle"
                theme="blue"
                size="lg"
                class="w-full"
                @click="loginWithFrappe('signup')"
              />
            </div>

            <Button
              v-else-if="isLoggedIn && errorMessage"
              type="button"
              label="Retry profile setup"
              icon-right="lucide-refresh-cw"
              variant="solid"
              theme="blue"
              size="lg"
              class="w-full"
              @click="attendeeProfile.fetch()"
            />

            <Button
              type="button"
              label="Explore events"
              icon-right="lucide-calendar-days"
              variant="subtle"
              theme="blue"
              size="lg"
              class="w-full"
              @click="router.push('/events')"
            />
          </div>

          <div class="mt-6 border-t border-outline-gray-1 pt-5">
            <p class="flex items-center justify-center gap-2 text-center text-xs text-ink-gray-5">
              <Icon icon="lucide-lock-keyhole" class="size-3.5 shrink-0" />
              Your attendee profile is linked to your verified Frappe account email.
            </p>
          </div>
        </div>

        <p class="mt-6 text-center text-sm text-ink-gray-5 lg:hidden">
          Get your entry pass in minutes. See you at the event!
        </p>
      </div>
    </section>
  </main>
</template>