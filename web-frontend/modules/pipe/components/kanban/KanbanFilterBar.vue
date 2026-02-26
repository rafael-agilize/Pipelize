<template>
  <div class="kanban-filter-bar">
    <div class="kanban-filter-bar__search">
      <input
        v-model="searchQuery"
        type="text"
        class="kanban-filter-bar__input"
        :placeholder="$t('kanban.filterPlaceholder')"
        @input="onSearchInput"
      />
    </div>

    <div class="kanban-filter-bar__sort">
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
    // Debounced search handler — 300ms delay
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

    applyFilters() {
      const filters = {}
      if (this.searchQuery.trim()) {
        // Filter cards by title (search across all columns)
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
  gap: 12px;
  padding: 10px 16px;
  background: var(--color-neutral-50, #f9fafb);
  border-bottom: 1px solid var(--color-neutral-200, #e5e7eb);
  flex-shrink: 0;
}

.kanban-filter-bar__search {
  flex: 1;
  max-width: 320px;
}

.kanban-filter-bar__input {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  font-size: 0.85rem;
  color: var(--color-neutral-900, #111827);
  background: #fff;
  outline: none;
  transition: border-color 0.15s;
}

.kanban-filter-bar__input:focus {
  border-color: var(--color-primary-400, #818cf8);
  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.1);
}

.kanban-filter-bar__input::placeholder {
  color: var(--color-neutral-400, #9ca3af);
}

.kanban-filter-bar__select {
  padding: 6px 10px;
  border: 1px solid var(--color-neutral-300, #d1d5db);
  border-radius: 4px;
  font-size: 0.85rem;
  color: var(--color-neutral-700, #374151);
  background: #fff;
  cursor: pointer;
  outline: none;
}

.kanban-filter-bar__select:focus {
  border-color: var(--color-primary-400, #818cf8);
}
</style>
