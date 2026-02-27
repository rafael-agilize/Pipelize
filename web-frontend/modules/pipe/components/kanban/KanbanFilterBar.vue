<template>
  <div class="kanban-filter-bar">
    <div class="kanban-filter-bar__search">
      <svg class="kanban-filter-bar__search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <circle cx="11" cy="11" r="8"/>
        <path d="m21 21-4.3-4.3"/>
      </svg>
      <input
        v-model="searchQuery"
        type="text"
        class="kanban-filter-bar__input"
        :placeholder="$t('kanban.filterPlaceholder')"
        @input="onSearchInput"
      />
      <button
        v-if="searchQuery"
        class="kanban-filter-bar__clear"
        @click="clearSearch"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <path d="M18 6 6 18M6 6l12 12"/>
        </svg>
      </button>
    </div>

    <div class="kanban-filter-bar__sort">
      <svg class="kanban-filter-bar__sort-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
        <path d="M3 6h18M3 12h12M3 18h6"/>
      </svg>
      <select
        v-model="selectedOrder"
        class="kanban-filter-bar__select"
        @change="onOrderChange"
      >
        <option value="order">Order</option>
        <option value="card_number">Card #</option>
        <option value="created_on">Created</option>
        <option value="updated_on">Updated</option>
      </select>
    </div>

    <button
      class="kanban-filter-bar__settings-btn"
      :title="$t('pipeSettings.title')"
      @click="$emit('open-settings')"
    >
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
        <path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>
        <circle cx="12" cy="12" r="3"/>
      </svg>
    </button>
  </div>
</template>

<script>
import debounce from 'lodash/debounce'

export default {
  name: 'KanbanFilterBar',

  emits: ['open-settings'],

  data() {
    return {
      searchQuery: '',
      selectedOrder: 'order',
    }
  },

  created() {
    this.debouncedSearch = debounce(this.applyFilters, 300)
  },

  beforeDestroy() {
    if (this.debouncedSearch) {
      this.debouncedSearch.cancel()
    }
  },

  methods: {
    onSearchInput() {
      this.debouncedSearch()
    },

    onOrderChange() {
      this.applyFilters()
    },

    clearSearch() {
      this.searchQuery = ''
      this.applyFilters()
    },

    applyFilters() {
      const filters = {}
      if (this.searchQuery.trim()) {
        filters['search'] = this.searchQuery.trim()
      }

      this.$store.dispatch('pipe/kanban/applyFilters', {
        filters,
        orderBy: this.selectedOrder,
      })
    },
  },
}
</script>

<style scoped>
.kanban-filter-bar {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 24px;
  background: #ffffff;
  border-bottom: 1px solid #e2e5ea;
  flex-shrink: 0;
}

.kanban-filter-bar__search {
  position: relative;
  flex: 1;
  max-width: 360px;
  display: flex;
  align-items: center;
}

.kanban-filter-bar__search-icon {
  position: absolute;
  left: 12px;
  color: #94a3b8;
  pointer-events: none;
  flex-shrink: 0;
  transition: color 0.2s, transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.kanban-filter-bar__search:focus-within .kanban-filter-bar__search-icon {
  color: #0d9488;
  transform: scale(1.1) rotate(-10deg);
}

.kanban-filter-bar__input {
  width: 100%;
  padding: 8px 34px 8px 36px;
  border: 1.5px solid #e2e5ea;
  border-radius: 8px;
  font-size: 1.3rem;
  font-weight: 450;
  color: #0f172a;
  background: #f8fafc;
  outline: none;
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
  letter-spacing: -0.01em;
}

.kanban-filter-bar__input:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.kanban-filter-bar__input:focus {
  border-color: #0d9488;
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1), 0 0 20px rgba(13, 148, 136, 0.06);
  animation: searchFocusGlow 2s ease-in-out infinite;
}

@keyframes searchFocusGlow {
  0%, 100% { box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1), 0 0 20px rgba(13, 148, 136, 0.06); }
  50% { box-shadow: 0 0 0 4px rgba(13, 148, 136, 0.12), 0 0 28px rgba(13, 148, 136, 0.08); }
}

.kanban-filter-bar__input::placeholder {
  color: #94a3b8;
  font-weight: 400;
}

.kanban-filter-bar__clear {
  position: absolute;
  right: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  transition: color 0.2s, background 0.2s, transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
  animation: clearBtnAppear 0.25s cubic-bezier(0.34, 1.56, 0.64, 1);
}

@keyframes clearBtnAppear {
  from { opacity: 0; transform: scale(0.5) rotate(-90deg); }
  to { opacity: 1; transform: scale(1) rotate(0deg); }
}

.kanban-filter-bar__clear:hover {
  background: #f1f5f9;
  color: #475569;
  transform: rotate(90deg) scale(1.1);
}

.kanban-filter-bar__clear:active {
  transform: rotate(90deg) scale(0.85);
}

.kanban-filter-bar__sort {
  position: relative;
  display: flex;
  align-items: center;
}

.kanban-filter-bar__sort-icon {
  position: absolute;
  left: 10px;
  color: #94a3b8;
  pointer-events: none;
}

.kanban-filter-bar__select {
  padding: 8px 32px 8px 30px;
  border: 1.5px solid #e2e5ea;
  border-radius: 8px;
  font-size: 1.3rem;
  font-weight: 500;
  color: #334155;
  background: #f8fafc;
  cursor: pointer;
  outline: none;
  transition: border-color 0.2s, background 0.2s;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg width='10' height='6' viewBox='0 0 10 6' fill='none' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M1 1L5 5L9 1' stroke='%2364748b' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 10px center;
  letter-spacing: -0.01em;
}

.kanban-filter-bar__select:hover {
  background-color: #f1f5f9;
  border-color: #cbd5e1;
}

.kanban-filter-bar__select:focus {
  border-color: #0d9488;
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
}

.kanban-filter-bar__settings-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  border: 1.5px solid #e2e5ea;
  border-radius: 8px;
  background: #f8fafc;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.kanban-filter-bar__settings-btn:hover {
  background: #f1f5f9;
  border-color: #cbd5e1;
  color: #0d9488;
}

.kanban-filter-bar__settings-btn:hover svg {
  animation: gearSpin 0.6s ease;
}

@keyframes gearSpin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(60deg); }
}
</style>
