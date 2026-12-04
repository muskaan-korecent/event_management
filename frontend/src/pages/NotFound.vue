<script setup lang="ts">
import { Button } from 'frappe-ui'
</script>

<template>
  <div
    class="page-not-found-view"
  >
    <div>
      <span aria-hidden="true" />
    </div>
    <p>Page not found</p>
    <p>There's nothing at this address.</p>
    <Button icon-left="lucide-house" label="Go home" route="/" />
  </div>
</template>
