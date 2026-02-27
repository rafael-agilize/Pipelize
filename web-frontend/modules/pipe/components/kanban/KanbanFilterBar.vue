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
  </div>
</template>

<script>
import debounce from 'lodash/debounce'

export default {
  name: 'KanbanFilterBar',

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
  box-shadow: 0 0 0 3px rgba(13, 148, 136, 0.1);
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
  transition: color 0.15s, background 0.15s;
}

.kanban-filter-bar__clear:hover {
  background: #f1f5f9;
  color: #475569;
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
</style>
