import { PipeApplicationType } from '@baserow/modules/pipe/applicationTypes'

export default defineNuxtPlugin({
  name: 'pipe',
  dependsOn: ['core', 'store', 'database'],
  async setup(nuxtApp) {
    const { $registry } = nuxtApp
    const context = { app: nuxtApp }

    $registry.register('application', new PipeApplicationType(context))
  },
})
