import path from 'path'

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
    extendPages((pages) => {
      pages.push({
        name: 'pipe-start-form',
        path: '/start-form/:token',
        file: path.resolve(__dirname, 'pages/startForm.vue'),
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
