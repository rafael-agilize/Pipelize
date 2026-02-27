<template>
  <div class="pipe-settings-modal" tabindex="-1" @keydown.esc="close">
    <div class="pipe-settings-modal__backdrop" @click="close"></div>
    <div class="pipe-settings-modal__dialog" role="dialog" aria-modal="true">
      <div class="pipe-settings-modal__header">
        <h3 class="pipe-settings-modal__title">{{ $t('pipeSettings.title') }}</h3>
        <button class="pipe-settings-modal__close-btn" @click="close">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
            <path d="M18 6 6 18M6 6l12 12"/>
          </svg>
        </button>
      </div>
      <div class="pipe-settings-modal__body">
        <Tabs>
          <Tab :title="$t('pipeSettings.tabCalendar')">
            <PipeSettingsCalendarTab :pipe-id="pipeId" />
          </Tab>
          <Tab :title="$t('pipeSettings.tabSLA')">
            <PipeSettingsSLATab :pipe-id="pipeId" />
          </Tab>
          <Tab :title="$t('pipeSettings.tabStartForm')">
            <PipeSettingsStartFormTab :pipe-id="pipeId" />
          </Tab>
        </Tabs>
      </div>
    </div>
  </div>
</template>

<script>
import Tabs from '@baserow/modules/core/components/Tabs'
import Tab from '@baserow/modules/core/components/Tab'
import PipeSettingsCalendarTab from '@baserow/modules/pipe/components/kanban/PipeSettingsCalendarTab'
import PipeSettingsSLATab from '@baserow/modules/pipe/components/kanban/PipeSettingsSLATab'
import PipeSettingsStartFormTab from '@baserow/modules/pipe/components/kanban/PipeSettingsStartFormTab'

export default {
  name: 'PipeSettingsModal',

  components: {
    Tabs,
    Tab,
    PipeSettingsCalendarTab,
    PipeSettingsSLATab,
    PipeSettingsStartFormTab,
  },

  props: {
    pipeId: {
      type: [Number, String],
      required: true,
    },
  },

  emits: ['close'],

  mounted() {
    this.$nextTick(() => {
      this.$el.focus()
    })
    document.addEventListener('keydown', this.onKeyDown)
  },

  beforeUnmount() {
    document.removeEventListener('keydown', this.onKeyDown)
  },

  methods: {
    close() {
      this.$emit('close')
    },

    onKeyDown(event) {
      if (event.key === 'Escape') {
        this.close()
      }
    },
  },
}
</script>

<style scoped>
.pipe-settings-modal {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
}

.pipe-settings-modal__backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.3);
  backdrop-filter: blur(6px) saturate(1.2);
  animation: modalBackdropIn 0.3s ease;
}

@keyframes modalBackdropIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.pipe-settings-modal__dialog {
  position: relative;
  z-index: 1;
  background: #ffffff;
  border-radius: 14px;
  box-shadow: 0 20px 60px rgba(15, 23, 42, 0.16), 0 4px 12px rgba(15, 23, 42, 0.06), 0 0 0 1px rgba(13, 148, 136, 0.06);
  width: 680px;
  max-width: calc(100vw - 32px);
  max-height: calc(100vh - 64px);
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  animation: modalSlideIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes modalSlideIn {
  from {
    opacity: 0;
    transform: translateY(20px) scale(0.92);
    filter: blur(4px);
  }
  60% {
    opacity: 1;
    transform: translateY(-3px) scale(1.005);
    filter: blur(0);
  }
  100% {
    opacity: 1;
    transform: translateY(0) scale(1);
    filter: blur(0);
  }
}

.pipe-settings-modal__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px 14px;
  border-bottom: 1px solid #f1f5f9;
  flex-shrink: 0;
}

.pipe-settings-modal__title {
  font-size: 1.5rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0;
  line-height: 1.35;
  letter-spacing: -0.025em;
}

.pipe-settings-modal__close-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
  flex-shrink: 0;
}

.pipe-settings-modal__close-btn:hover {
  background: #f1f5f9;
  color: #475569;
}

.pipe-settings-modal__body {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}
</style>
