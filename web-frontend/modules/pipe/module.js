import { defineNuxtModule, addPlugin, createResolver, extendPages } from 'nuxt/kit'
import { locales } from '../../config/locales.js'

export default defineNuxtModule({
  meta: {
    name: '@baserow/pipe',
    configKey: 'pipe',
    compatibility: {
      nuxt: '^3.0.0',
    },
  },
  async setup(options, nuxt) {
    const { resolve } = createResolver(import.meta.url)

    addPlugin(resolve('./plugin.js'))

    // Register all pipe pages in a single extendPages call
    extendPages((pages) => {
      // Public Start Form page — uses /start-form/:token to avoid
      // collision with the database module's /form/:slug route
      pages.push({
        name: 'pipe-start-form',
        path: '/start-form/:token',
        file: resolve('./pages/startForm.vue'),
      })

      // Pipe kanban board page
      pages.push({
        name: 'pipe-board',
        path: '/pipe/:pipeId',
        file: resolve('./pages/pipe/[pipeId].vue'),
      })
    })

    nuxt.hook('i18n:registerModule', (register) => {
      register({
        langDir: resolve('./locales'),
        locales,
      })
    })
  },
})
