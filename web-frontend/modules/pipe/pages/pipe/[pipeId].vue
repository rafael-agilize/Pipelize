<template>
  <PipeKanbanBoard :pipe-id="pipeId" />
</template>

<script setup>
import { computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import PipeKanbanBoard from '@baserow/modules/pipe/components/kanban/PipeKanbanBoard'

definePageMeta({
  layout: 'app',
  middleware: [
    'settings',
    'authenticated',
    'workspacesAndApplications',
  ],
})

const route = useRoute()
const nuxtApp = useNuxtApp()

const pipeId = computed(() => Number(route.params.pipeId))

onMounted(() => {
  // Subscribe to the pipe WebSocket page for real-time updates
  if (nuxtApp.$realtime) {
    nuxtApp.$realtime.subscribe('pipe', { pipe_id: pipeId.value })
  }
})

onUnmounted(() => {
  // Unsubscribe from the pipe WebSocket page
  if (nuxtApp.$realtime) {
    nuxtApp.$realtime.unsubscribe('pipe')
  }
})
</script>
