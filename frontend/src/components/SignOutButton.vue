<script setup lang="ts">
import { Button } from 'frappe-ui'
import { inject } from 'vue'
import { signOutKey } from '../signOut'

const signOut = inject(signOutKey)

if (!signOut) {
  throw new Error('SignOutButton requires the application sign-out provider.')
}

const loading = signOut.loading
const handleSignOut = signOut.signOut
</script>

<template>
  <Button
    class="hidden sm:inline-flex"
    label="Sign out"
    icon-left="lucide-log-out"
    variant="outline"
    theme="gray"
    :loading="loading"
    @click="handleSignOut"
  />
  <Button
    class="sm:hidden"
    icon="lucide-log-out"
    aria-label="Sign out"
    variant="outline"
    theme="gray"
    :loading="loading"
    @click="handleSignOut"
  />
</template>
