import { PipeApplicationType } from '@baserow/modules/pipe/applicationTypes'
import {
  AssigneeSelectFieldType,
  CurrencyFieldType,
} from '@baserow/modules/pipe/fieldTypes'

export default defineNuxtPlugin({
  name: 'pipe',
  dependsOn: ['core', 'store', 'database'],
  async setup(nuxtApp) {
    const { $registry } = nuxtApp
    const context = { app: nuxtApp }

    $registry.register('application', new PipeApplicationType(context))
    $registry.register('field', new CurrencyFieldType(context))
    $registry.register('field', new AssigneeSelectFieldType(context))
  },
})
