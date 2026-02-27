import { PipeApplicationType } from '@baserow/modules/pipe/applicationTypes'
import {
  AssigneeSelectFieldType,
  CNPJFieldType,
  CPFFieldType,
  ConnectorFieldType,
  CurrencyFieldType,
} from '@baserow/modules/pipe/fieldTypes'
import kanbanStore from '@baserow/modules/pipe/store/kanban'
import { registerRealtimeEvents } from '@baserow/modules/pipe/realtime'

export default defineNuxtPlugin({
  name: 'pipe',
  dependsOn: ['core', 'store', 'database', 'realtime'],
  async setup(nuxtApp) {
    const { $registry, $store } = nuxtApp
    const context = { app: nuxtApp }

    $registry.register('application', new PipeApplicationType(context))
    $registry.register('field', new CurrencyFieldType(context))
    $registry.register('field', new AssigneeSelectFieldType(context))
    $registry.register('field', new CPFFieldType(context))
    $registry.register('field', new CNPJFieldType(context))
    $registry.register('field', new ConnectorFieldType(context))

    // Register the kanban Vuex store module using the flat path convention
    if ($store && !$store.hasModule('pipe/kanban')) {
      $store.registerModuleNuxtSafe('pipe/kanban', kanbanStore)
    }

    // Register real-time WebSocket event handlers
    if (nuxtApp.$realtime) {
      registerRealtimeEvents(nuxtApp.$realtime)
    }
  },
})
