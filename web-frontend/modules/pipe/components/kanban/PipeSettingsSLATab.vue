<template>
  <div class="sla-tab">
    <div v-if="loading" class="sla-tab__loading">
      {{ $t('pipeSettings.loading') }}
    </div>
    <template v-else>
      <!-- Saved indicator -->
      <div v-if="showSaved" class="sla-tab__saved-indicator">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <path d="M20 6 9 17l-5-5"/>
        </svg>
        {{ $t('pipeSettings.saved') }}
      </div>

      <div class="sla-tab__section">
        <h4 class="sla-tab__section-title">{{ $t('slaTab.title') }}</h4>
        <p class="sla-tab__section-subtitle">{{ $t('slaTab.subtitle') }}</p>
      </div>

      <table class="sla-tab__table">
        <thead>
          <tr>
            <th class="sla-tab__th">{{ $t('slaTab.limitType') }}</th>
            <th class="sla-tab__th">{{ $t('slaTab.value') }}</th>
            <th class="sla-tab__th">{{ $t('slaTab.unit') }}</th>
            <th class="sla-tab__th"></th>
          </tr>
        </thead>
        <tbody>
          <!-- Row 1: Phase time limit (per phase) -->
          <tr class="sla-tab__row">
            <td class="sla-tab__td sla-tab__td--label">
              <div class="sla-tab__label">{{ $t('slaTab.phaseLimitLabel') }}</div>
              <div class="sla-tab__hint">{{ $t('slaTab.phaseLimitHint') }}</div>
            </td>
            <td class="sla-tab__td">
              <input
                v-model.number="phaseLimitValue"
                type="number"
                min="1"
                class="sla-tab__number-input"
                :placeholder="$t('slaTab.noLimit')"
                @input="debouncedSave"
              />
            </td>
            <td class="sla-tab__td">
              <select
                v-model="phaseLimitUnit"
                class="sla-tab__unit-select"
                @change="debouncedSave"
              >
                <option value="bh">{{ $t('slaTab.unitHours') }}</option>
                <option value="bd">{{ $t('slaTab.unitDays') }}</option>
              </select>
            </td>
            <td class="sla-tab__td sla-tab__td--action">
              <button
                v-if="phaseLimitValue != null"
                class="sla-tab__clear-btn"
                @click="clearPhaseLimit"
              >
                {{ $t('slaTab.clearLimit') }}
              </button>
              <span v-else class="sla-tab__no-limit-badge">{{ $t('slaTab.noLimit') }}</span>
            </td>
          </tr>
          <!-- Row 2: Pipe total time limit -->
          <tr class="sla-tab__row">
            <td class="sla-tab__td sla-tab__td--label">
              <div class="sla-tab__label">{{ $t('slaTab.pipeLimitLabel') }}</div>
              <div class="sla-tab__hint">{{ $t('slaTab.pipeLimitHint') }}</div>
            </td>
            <td class="sla-tab__td">
              <input
                v-model.number="pipeLimitValue"
                type="number"
                min="1"
                class="sla-tab__number-input"
                :placeholder="$t('slaTab.noLimit')"
                @input="debouncedSave"
              />
            </td>
            <td class="sla-tab__td">
              <select
                v-model="pipeLimitUnit"
                class="sla-tab__unit-select"
                @change="debouncedSave"
              >
                <option value="bh">{{ $t('slaTab.unitHours') }}</option>
                <option value="bd">{{ $t('slaTab.unitDays') }}</option>
              </select>
            </td>
            <td class="sla-tab__td sla-tab__td--action">
              <button
                v-if="pipeLimitValue != null"
                class="sla-tab__clear-btn"
                @click="clearPipeLimit"
              >
                {{ $t('slaTab.clearLimit') }}
              </button>
              <span v-else class="sla-tab__no-limit-badge">{{ $t('slaTab.noLimit') }}</span>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="saveError" class="sla-tab__error">
        {{ $t('pipeSettings.saveError') }}
      </div>
    </template>
  </div>
</template>

<script>
import debounce from 'lodash/debounce'
import PipeSettingsService from '@baserow/modules/pipe/services/pipeSettings'

export default {
  name: 'PipeSettingsSLATab',

  props: {
    pipeId: {
      type: [Number, String],
      required: true,
    },
  },

  data() {
    return {
      loading: true,
      saving: false,
      savedAt: 0,
      saveError: false,
      phaseLimitValue: null,
      phaseLimitUnit: 'bh',
      pipeLimitValue: null,
      pipeLimitUnit: 'bh',
    }
  },

  computed: {
    showSaved() {
      return Date.now() - this.savedAt < 2000
    },
  },

  async mounted() {
    try {
      const { data } = await PipeSettingsService(this.$client).getSLAPolicy({
        pipeId: this.pipeId,
      })

      // Convert phase_limit_hours to display values
      if (data.phase_limit_hours != null) {
        if (data.phase_limit_hours % 9 === 0) {
          this.phaseLimitUnit = 'bd'
          this.phaseLimitValue = data.phase_limit_hours / 9
        } else {
          this.phaseLimitUnit = 'bh'
          this.phaseLimitValue = data.phase_limit_hours
        }
      } else {
        this.phaseLimitValue = null
        this.phaseLimitUnit = 'bh'
      }

      // Convert pipe_limit_hours to display values
      if (data.pipe_limit_hours != null) {
        if (data.pipe_limit_hours % 9 === 0) {
          this.pipeLimitUnit = 'bd'
          this.pipeLimitValue = data.pipe_limit_hours / 9
        } else {
          this.pipeLimitUnit = 'bh'
          this.pipeLimitValue = data.pipe_limit_hours
        }
      } else {
        this.pipeLimitValue = null
        this.pipeLimitUnit = 'bh'
      }
    } catch (_) {
      // Use defaults if fetch fails
    } finally {
      this.loading = false
    }
  },

  created() {
    this.debouncedSave = debounce(this.save, 600)
  },

  beforeDestroy() {
    if (this.debouncedSave) {
      this.debouncedSave.cancel()
    }
  },

  methods: {
    clearPhaseLimit() {
      this.phaseLimitValue = null
      this.save()
    },

    clearPipeLimit() {
      this.pipeLimitValue = null
      this.save()
    },

    computeHours(value, unit) {
      if (value == null || value === '' || isNaN(value)) return null
      return unit === 'bd' ? value * 9 : value
    },

    async save() {
      if (this.saving) return
      this.saving = true
      this.saveError = false
      try {
        await PipeSettingsService(this.$client).updateSLAPolicy({
          pipeId: this.pipeId,
          data: {
            phase_limit_hours: this.computeHours(this.phaseLimitValue, this.phaseLimitUnit),
            pipe_limit_hours: this.computeHours(this.pipeLimitValue, this.pipeLimitUnit),
          },
        })
        this.savedAt = Date.now()
        setTimeout(() => {
          this.$forceUpdate()
        }, 2100)
      } catch (_) {
        this.saveError = true
        this.$store.dispatch('toast/error', {
          title: this.$t('pipeSettings.saveError'),
          message: '',
        })
      } finally {
        this.saving = false
      }
    },
  },
}
</script>

<style scoped>
.sla-tab {
  padding: 20px 24px;
  position: relative;
}

.sla-tab__loading {
  padding: 32px;
  text-align: center;
  color: #94a3b8;
  font-size: 1.3rem;
}

.sla-tab__saved-indicator {
  position: absolute;
  top: 16px;
  right: 24px;
  display: flex;
  align-items: center;
  gap: 5px;
  color: #10b981;
  font-size: 1.2rem;
  font-weight: 500;
  animation: savedFadeIn 0.3s ease;
}

@keyframes savedFadeIn {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}

.sla-tab__section {
  margin-bottom: 20px;
}

.sla-tab__section-title {
  font-size: 1.4rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0 0 4px;
  letter-spacing: -0.02em;
}

.sla-tab__section-subtitle {
  font-size: 1.2rem;
  color: #64748b;
  margin: 0;
  font-weight: 450;
}

.sla-tab__table {
  width: 100%;
  border-collapse: collapse;
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
}

.sla-tab__th {
  text-align: left;
  padding: 10px 14px;
  font-size: 1.15rem;
  font-weight: 600;
  color: #64748b;
  background: #f8fafc;
  border-bottom: 1.5px solid #e2e8f0;
}

.sla-tab__row:not(:last-child) .sla-tab__td {
  border-bottom: 1px solid #f1f5f9;
}

.sla-tab__td {
  padding: 14px;
  vertical-align: middle;
}

.sla-tab__td--label {
  width: 40%;
}

.sla-tab__td--action {
  width: 120px;
}

.sla-tab__label {
  font-size: 1.25rem;
  font-weight: 600;
  color: #334155;
  margin-bottom: 3px;
}

.sla-tab__hint {
  font-size: 1.1rem;
  color: #94a3b8;
  font-weight: 450;
}

.sla-tab__number-input {
  width: 90px;
  padding: 8px 10px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
}

.sla-tab__number-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.sla-tab__unit-select {
  padding: 8px 10px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #334155;
  background: #f8fafc;
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s;
}

.sla-tab__unit-select:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.sla-tab__clear-btn {
  padding: 6px 12px;
  background: transparent;
  color: #64748b;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  font-size: 1.15rem;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s, border-color 0.15s;
}

.sla-tab__clear-btn:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.sla-tab__no-limit-badge {
  display: inline-block;
  background: #f1f5f9;
  color: #94a3b8;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 0.85rem;
  font-weight: 500;
  white-space: nowrap;
}

.sla-tab__error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 1.2rem;
  color: #991b1b;
  margin-top: 12px;
}
</style>
