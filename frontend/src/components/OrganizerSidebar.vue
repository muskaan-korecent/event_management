<script setup>
import {
  Sidebar,
  SidebarCollapseToggle,
  SidebarHeader,
  SidebarItem,
  SidebarLabel,
} from 'frappe-ui'
</script>

<template>
  <Sidebar
    aria-label="Organizer navigation"
    class="!h-screen border-r border-outline-gray-2"
  >
    <div class="flex min-h-0 flex-1 flex-col gap-1 px-2 py-2">
      <SidebarHeader title="Event Management" subtitle="Organizer workspace" />
      <SidebarLabel divider>Workspace</SidebarLabel>
      <SidebarItem
        label="Dashboard"
        icon="lucide-layout-dashboard"
        route="/dashboard"
      />
      <SidebarItem
        label="Check-in report"
        icon="lucide-scan-line"
        route="/checkin-report"
      />
      <div class="mt-auto border-t border-outline-gray-2 pt-2">
        <SidebarCollapseToggle />
      </div>
    </div>
  </Sidebar>
</template>
