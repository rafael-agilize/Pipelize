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

    // Register the public Start Form page — uses /start-form/:token to avoid
    // collision with the database module's /form/:slug route
    const startFormPage = resolve('./pages/startForm.vue')
    extendPages((pages) => {
      pages.push({
        name: 'pipe-start-form',
        path: '/start-form/:token',
        file: startFormPage,
      })
    })

    // Register the pipe kanban board page
    const pipeBoardPage = resolve('./pages/pipe/[pipeId].vue')
    extendPages((pages) => {
      pages.push({
        name: 'pipe-board',
        path: '/pipe/:pipeId',
        file: pipeBoardPage,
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
