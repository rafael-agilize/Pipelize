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
  gap: 14px;
  padding: 14px 24px;
  background: #ffffff;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  flex-shrink: 0;
}

.kanban-filter-bar__search {
  flex: 1;
  max-width: 380px;
}

.kanban-filter-bar__input {
  width: 100%;
  padding: 9px 14px;
  border: 1.5px solid #e8eaed;
  border-radius: 10px;
  font-size: 1.35rem;
  font-weight: 400;
  color: #1a1d21;
  background: #f8f9fa;
  outline: none;
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
  letter-spacing: -0.01em;
}

.kanban-filter-bar__input:hover {
  background: #f3f4f6;
  border-color: #d0d5dd;
}

.kanban-filter-bar__input:focus {
  border-color: #6366f1;
  background: #ffffff;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.kanban-filter-bar__input::placeholder {
  color: #9ca3af;
  font-weight: 400;
}

.kanban-filter-bar__select {
  padding: 9px 32px 9px 14px;
  border: 1.5px solid #e8eaed;
  border-radius: 10px;
  font-size: 1.35rem;
  font-weight: 500;
  color: #374151;
  background: #f8f9fa;
  cursor: pointer;
  outline: none;
  transition: border-color 0.2s, background 0.2s;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg width='10' height='6' viewBox='0 0 10 6' fill='none' xmlns='http://www.w3.org/2000/svg'%3E%3Cpath d='M1 1L5 5L9 1' stroke='%236b7280' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  letter-spacing: -0.01em;
}

.kanban-filter-bar__select:hover {
  background-color: #f3f4f6;
  border-color: #d0d5dd;
}

.kanban-filter-bar__select:focus {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}
</style>
