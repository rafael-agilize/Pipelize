<template>
  <div class="calendar-tab">
    <div v-if="loading" class="calendar-tab__loading">
      {{ $t('pipeSettings.loading') }}
    </div>
    <template v-else>
      <!-- Saved indicator -->
      <div v-if="showSaved" class="calendar-tab__saved-indicator">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <path d="M20 6 9 17l-5-5"/>
        </svg>
        {{ $t('pipeSettings.saved') }}
      </div>

      <div class="calendar-tab__section">
        <h4 class="calendar-tab__section-title">{{ $t('calendarTab.title') }}</h4>
        <p class="calendar-tab__section-subtitle">{{ $t('calendarTab.subtitle') }}</p>
      </div>

      <!-- Timezone -->
      <div class="calendar-tab__field">
        <label class="calendar-tab__label">{{ $t('calendarTab.timezone') }}</label>
        <select
          v-model="form.timezone"
          class="calendar-tab__select"
          @change="debouncedSave"
        >
          <option value="America/Sao_Paulo">America/Sao_Paulo (BRT)</option>
          <option value="America/Manaus">America/Manaus (AMT)</option>
          <option value="America/Recife">America/Recife (BRT)</option>
          <option value="America/Belem">America/Belem (BRT)</option>
          <option value="America/Fortaleza">America/Fortaleza (BRT)</option>
          <option value="America/Cuiaba">America/Cuiaba (AMT)</option>
          <option value="America/Porto_Velho">America/Porto_Velho (AMT)</option>
          <option value="America/Boa_Vista">America/Boa_Vista (AMT)</option>
          <option value="America/Rio_Branco">America/Rio_Branco (ACT)</option>
          <option value="America/Noronha">America/Noronha (FNT)</option>
          <option value="UTC">UTC</option>
          <option value="America/New_York">America/New_York (EST)</option>
          <option value="America/Chicago">America/Chicago (CST)</option>
          <option value="America/Denver">America/Denver (MST)</option>
          <option value="America/Los_Angeles">America/Los_Angeles (PST)</option>
          <option value="Europe/London">Europe/London (GMT)</option>
          <option value="Europe/Paris">Europe/Paris (CET)</option>
        </select>
      </div>

      <!-- Working Days -->
      <div class="calendar-tab__field">
        <label class="calendar-tab__label">{{ $t('calendarTab.workDays') }}</label>
        <div class="calendar-tab__days">
          <div
            v-for="day in weekdays"
            :key="day.index"
            class="calendar-tab__day-row"
          >
            <label class="calendar-tab__day-label">
              <input
                type="checkbox"
                class="calendar-tab__checkbox"
                :checked="form.working_days.includes(day.index)"
                @change="toggleDay(day.index)"
              />
              <span class="calendar-tab__day-name">{{ $t(`calendarTab.${day.key}`) }}</span>
            </label>
            <div v-if="form.working_days.includes(day.index)" class="calendar-tab__time-pickers">
              <span class="calendar-tab__time-label">{{ $t('calendarTab.start') }}</span>
              <input
                v-model="form.work_start"
                type="time"
                class="calendar-tab__time-input"
                @change="debouncedSave"
              />
              <span class="calendar-tab__time-label">{{ $t('calendarTab.end') }}</span>
              <input
                v-model="form.work_end"
                type="time"
                class="calendar-tab__time-input"
                @change="debouncedSave"
              />
            </div>
          </div>
        </div>
      </div>

      <!-- Custom Holidays -->
      <div class="calendar-tab__field">
        <label class="calendar-tab__label">{{ $t('calendarTab.holidays') }}</label>

        <div v-if="form.custom_holidays.length === 0" class="calendar-tab__empty-holidays">
          {{ $t('calendarTab.noHolidays') }}
        </div>

        <div
          v-for="(holiday, idx) in form.custom_holidays"
          :key="idx"
          class="calendar-tab__holiday-row"
        >
          <span class="calendar-tab__holiday-name">{{ holiday.name }}</span>
          <span class="calendar-tab__holiday-date">{{ holiday.date }}</span>
          <button
            class="calendar-tab__remove-btn"
            @click="removeHoliday(idx)"
          >
            {{ $t('calendarTab.removeHoliday') }}
          </button>
        </div>

        <div class="calendar-tab__add-holiday">
          <input
            v-model="newHolidayName"
            type="text"
            class="calendar-tab__holiday-input"
            :placeholder="$t('calendarTab.holidayName')"
          />
          <input
            v-model="newHolidayDate"
            type="date"
            class="calendar-tab__holiday-date-input"
          />
          <button
            class="calendar-tab__add-btn"
            :disabled="!newHolidayName.trim() || !newHolidayDate"
            @click="addHoliday"
          >
            {{ $t('calendarTab.addHoliday') }}
          </button>
        </div>
      </div>

      <div v-if="saveError" class="calendar-tab__error">
        {{ $t('pipeSettings.saveError') }}
      </div>
    </template>
  </div>
</template>

<script>
import debounce from 'lodash/debounce'
import PipeSettingsService from '@baserow/modules/pipe/services/pipeSettings'

export default {
  name: 'PipeSettingsCalendarTab',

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
      form: {
        timezone: 'America/Sao_Paulo',
        work_start: '09:00:00',
        work_end: '18:00:00',
        working_days: [0, 1, 2, 3, 4],
        state_subdiv: 'SP',
        custom_holidays: [],
      },
      newHolidayName: '',
      newHolidayDate: '',
      // Hardcoded ISO weekday indices (0=Mon, 6=Sun) — NEVER derive from JS Date.getDay()
      weekdays: [
        { index: 0, key: 'dayMon' },
        { index: 1, key: 'dayTue' },
        { index: 2, key: 'dayWed' },
        { index: 3, key: 'dayThu' },
        { index: 4, key: 'dayFri' },
        { index: 5, key: 'daySat' },
        { index: 6, key: 'daySun' },
      ],
    }
  },

  computed: {
    showSaved() {
      return Date.now() - this.savedAt < 2000
    },
  },

  async mounted() {
    try {
      const { data } = await PipeSettingsService(this.$client).getWorkCalendar({
        pipeId: this.pipeId,
      })
      // Convert HH:MM:SS to HH:MM for time inputs
      this.form = {
        ...this.form,
        timezone: data.timezone || 'America/Sao_Paulo',
        work_start: data.work_start ? data.work_start.slice(0, 5) : '09:00',
        work_end: data.work_end ? data.work_end.slice(0, 5) : '18:00',
        working_days: data.working_days || [0, 1, 2, 3, 4],
        state_subdiv: data.state_subdiv || 'SP',
        custom_holidays: data.custom_holidays || [],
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
    toggleDay(dayIndex) {
      const idx = this.form.working_days.indexOf(dayIndex)
      if (idx >= 0) {
        this.form.working_days = this.form.working_days.filter((d) => d !== dayIndex)
      } else {
        this.form.working_days = [...this.form.working_days, dayIndex].sort()
      }
      this.debouncedSave()
    },

    addHoliday() {
      if (!this.newHolidayName.trim() || !this.newHolidayDate) return
      this.form.custom_holidays = [
        ...this.form.custom_holidays,
        { name: this.newHolidayName.trim(), date: this.newHolidayDate },
      ]
      this.newHolidayName = ''
      this.newHolidayDate = ''
      this.save()
    },

    removeHoliday(idx) {
      this.form.custom_holidays = this.form.custom_holidays.filter((_, i) => i !== idx)
      this.save()
    },

    async save() {
      if (this.saving) return
      this.saving = true
      this.saveError = false
      try {
        // Convert HH:MM back to HH:MM:SS for the API
        const data = {
          ...this.form,
          work_start: this.form.work_start.length === 5
            ? `${this.form.work_start}:00`
            : this.form.work_start,
          work_end: this.form.work_end.length === 5
            ? `${this.form.work_end}:00`
            : this.form.work_end,
        }
        await PipeSettingsService(this.$client).updateWorkCalendar({
          pipeId: this.pipeId,
          data,
        })
        this.savedAt = Date.now()
        // Reset showSaved after 2s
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
.calendar-tab {
  padding: 20px 24px;
  position: relative;
}

.calendar-tab__loading {
  padding: 32px;
  text-align: center;
  color: #94a3b8;
  font-size: 1.3rem;
}

.calendar-tab__saved-indicator {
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

.calendar-tab__section {
  margin-bottom: 20px;
}

.calendar-tab__section-title {
  font-size: 1.4rem;
  font-weight: 650;
  color: #0f172a;
  margin: 0 0 4px;
  letter-spacing: -0.02em;
}

.calendar-tab__section-subtitle {
  font-size: 1.2rem;
  color: #64748b;
  margin: 0;
  font-weight: 450;
}

.calendar-tab__field {
  margin-bottom: 20px;
}

.calendar-tab__label {
  display: block;
  font-size: 1.25rem;
  font-weight: 600;
  color: #334155;
  margin-bottom: 8px;
}

.calendar-tab__select {
  width: 100%;
  max-width: 360px;
  padding: 8px 12px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.3rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  cursor: pointer;
  transition: border-color 0.2s;
}

.calendar-tab__select:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
}

.calendar-tab__days {
  border: 1.5px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
}

.calendar-tab__day-row {
  display: flex;
  align-items: center;
  padding: 10px 14px;
  border-bottom: 1px solid #f1f5f9;
  gap: 16px;
}

.calendar-tab__day-row:last-child {
  border-bottom: none;
}

.calendar-tab__day-label {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  min-width: 100px;
}

.calendar-tab__checkbox {
  width: 16px;
  height: 16px;
  cursor: pointer;
  accent-color: #0d9488;
}

.calendar-tab__day-name {
  font-size: 1.25rem;
  font-weight: 500;
  color: #334155;
}

.calendar-tab__time-pickers {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.calendar-tab__time-label {
  font-size: 1.15rem;
  color: #64748b;
  font-weight: 450;
}

.calendar-tab__time-input {
  padding: 5px 8px;
  border: 1.5px solid #e2e8f0;
  border-radius: 6px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
}

.calendar-tab__time-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.calendar-tab__empty-holidays {
  font-size: 1.2rem;
  color: #94a3b8;
  font-weight: 450;
  font-style: italic;
  padding: 8px 0;
}

.calendar-tab__holiday-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 12px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  margin-bottom: 6px;
}

.calendar-tab__holiday-name {
  font-size: 1.2rem;
  font-weight: 500;
  color: #334155;
  flex: 1;
}

.calendar-tab__holiday-date {
  font-size: 1.15rem;
  color: #64748b;
  font-weight: 450;
}

.calendar-tab__remove-btn {
  padding: 4px 10px;
  background: transparent;
  color: #ef4444;
  border: 1px solid #fecaca;
  border-radius: 6px;
  font-size: 1.15rem;
  cursor: pointer;
  transition: background 0.15s;
}

.calendar-tab__remove-btn:hover {
  background: #fef2f2;
}

.calendar-tab__add-holiday {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
}

.calendar-tab__holiday-input {
  flex: 1;
  padding: 8px 12px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
}

.calendar-tab__holiday-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.calendar-tab__holiday-date-input {
  padding: 8px 12px;
  border: 1.5px solid #e2e8f0;
  border-radius: 8px;
  font-size: 1.2rem;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s;
}

.calendar-tab__holiday-date-input:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 2px rgba(13, 148, 136, 0.1);
}

.calendar-tab__add-btn {
  padding: 8px 14px;
  background: #0d9488;
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s;
}

.calendar-tab__add-btn:hover:not(:disabled) {
  background: #0f766e;
}

.calendar-tab__add-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.calendar-tab__error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 10px 14px;
  font-size: 1.2rem;
  color: #991b1b;
  margin-top: 12px;
}
</style>
