import KanbanService from '@baserow/modules/pipe/services/kanban'
import { GroupTaskQueue } from '@baserow/modules/core/utils/queue'

// Shared drag queue to serialize concurrent drag-drop operations
const dragQueue = new GroupTaskQueue()

export const state = () => ({
  pipeId: null,
  phases: [], // ordered Phase objects [{id, name, order, is_done_phase}]
  stacks: {}, // { [phase_id]: { count, late_count, expired_count, results: [], loading: false } }
  fields: [], // PipeField definitions [{id, name, field_type, order, required, options}]
  draggingCard: null,
  draggingSourcePhaseId: null,
  filters: {}, // { 'filter__field_{id}': value }
  orderBy: 'order',
  boardLoading: false,
  pendingComment: null, // { cardId, comment } for CardDetailPanel live-append
  highlightedPhaseIds: {}, // { [phaseId]: true } for header flash animation
  deletedPhaseId: null, // integer, set when a phase is deleted via WS (drag conflict detection)
})

export const getters = {
  getDraggingCard(state) {
    return state.draggingCard
  },

  getStack: (state) => (phaseId) => {
    return (
      state.stacks[phaseId] || {
        count: 0,
        results: [],
        loading: false,
        late_count: 0,
        expired_count: 0,
      }
    )
  },

  getPhases(state) {
    return state.phases
  },

  getFields(state) {
    return state.fields
  },

  isBoardLoading(state) {
    return state.boardLoading
  },
}

export const mutations = {
  SET_BOARD(state, { phases, stacks, fields }) {
    state.phases = phases
    state.stacks = stacks
    if (fields) {
      state.fields = fields
    }
  },

  SET_FIELDS(state, fields) {
    state.fields = fields
  },

  ADD_FIELD(state, field) {
    state.fields.push(field)
  },

  UPDATE_FIELD(state, updatedField) {
    const idx = state.fields.findIndex((f) => f.id === updatedField.id)
    if (idx !== -1) {
      state.fields.splice(idx, 1, updatedField)
    }
  },

  REMOVE_FIELD(state, fieldId) {
    state.fields = state.fields.filter((f) => f.id !== fieldId)
  },

  SET_PIPE_ID(state, pipeId) {
    state.pipeId = pipeId
  },

  SET_BOARD_LOADING(state, loading) {
    state.boardLoading = loading
  },

  APPEND_CARDS_TO_PHASE(state, { phaseId, cards }) {
    if (state.stacks[phaseId]) {
      state.stacks[phaseId].results.push(...cards)
    }
  },

  SET_PHASE_LOADING(state, { phaseId, loading }) {
    if (state.stacks[phaseId]) {
      state.stacks[phaseId].loading = loading
    }
  },

  START_DRAG(state, { card, sourcePhaseId }) {
    state.draggingCard = card
    state.draggingSourcePhaseId = sourcePhaseId
  },

  CLEAR_DRAG_STATE(state) {
    state.draggingCard = null
    state.draggingSourcePhaseId = null
  },

  MOVE_CARD_BETWEEN_PHASES(state, { card, fromPhaseId, toPhaseId }) {
    const fromStack = state.stacks[fromPhaseId]
    const toStack = state.stacks[toPhaseId]

    if (fromStack) {
      const idx = fromStack.results.findIndex((c) => c.id === card.id)
      if (idx !== -1) {
        fromStack.results.splice(idx, 1)
      }
      fromStack.count = Math.max(0, fromStack.count - 1)
    }

    if (toStack) {
      const safeCard = { ...card, comment_count: card.comment_count ?? 0 }
      toStack.results.unshift(safeCard)
      toStack.count = (toStack.count || 0) + 1
    }
  },

  ADD_CARD_TO_PHASE(state, { card, phaseId }) {
    const stack = state.stacks[phaseId]
    if (stack) {
      const safeCard = { ...card, comment_count: card.comment_count ?? 0 }
      stack.results.unshift(safeCard)
      stack.count = (stack.count || 0) + 1
    }
  },

  UPDATE_CARD(state, { card }) {
    for (const phaseId of Object.keys(state.stacks)) {
      const stack = state.stacks[phaseId]
      const idx = stack.results.findIndex((c) => c.id === card.id)
      if (idx !== -1) {
        Object.assign(stack.results[idx], card)
        return
      }
    }
  },

  REMOVE_CARD(state, { cardId }) {
    for (const phaseId of Object.keys(state.stacks)) {
      const stack = state.stacks[phaseId]
      const idx = stack.results.findIndex((c) => c.id === cardId)
      if (idx !== -1) {
        stack.results.splice(idx, 1)
        stack.count = Math.max(0, stack.count - 1)
        return
      }
    }
  },

  ADD_PHASE(state, phase) {
    state.phases.push(phase)
    state.stacks[phase.id] = {
      count: 0,
      late_count: 0,
      expired_count: 0,
      results: [],
      loading: false,
    }
  },

  REMOVE_PHASE(state, phaseId) {
    state.phases = state.phases.filter((p) => p.id !== phaseId)
    delete state.stacks[phaseId]
  },

  REORDER_PHASES(state, phaseIds) {
    const phaseMap = {}
    state.phases.forEach((p) => {
      phaseMap[p.id] = p
    })
    state.phases = phaseIds
      .map((id) => phaseMap[id])
      .filter(Boolean)
  },

  UPDATE_PHASE(state, updatedPhase) {
    const idx = state.phases.findIndex((p) => p.id === updatedPhase.id)
    if (idx !== -1) {
      state.phases.splice(idx, 1, { ...state.phases[idx], ...updatedPhase })
    }
  },

  SET_FILTERS(state, filters) {
    state.filters = filters
  },

  SET_ORDER_BY(state, orderBy) {
    state.orderBy = orderBy
  },

  // WS event support mutations

  RELOCATE_CARDS_FROM_PHASE(state, { fromPhaseId }) {
    const deletedStack = state.stacks[fromPhaseId]
    if (!deletedStack || deletedStack.results.length === 0) return

    const fallbackPhase = state.phases.find((p) => p.id !== fromPhaseId)
    if (!fallbackPhase) return

    const fallbackStack = state.stacks[fallbackPhase.id]
    if (!fallbackStack) return

    deletedStack.results.forEach((card) => {
      fallbackStack.results.unshift(card)
    })
    fallbackStack.count = (fallbackStack.count || 0) + deletedStack.results.length
  },

  INCREMENT_CARD_COMMENT_COUNT(state, { cardId }) {
    for (const phaseId of Object.keys(state.stacks)) {
      const stack = state.stacks[phaseId]
      const card = stack.results.find((c) => c.id === cardId)
      if (card) {
        card.comment_count = (card.comment_count || 0) + 1
        return
      }
    }
  },

  SET_PENDING_COMMENT(state, { cardId, comment }) {
    state.pendingComment = { cardId, comment }
  },

  CLEAR_PENDING_COMMENT(state) {
    state.pendingComment = null
  },

  SET_PHASE_HIGHLIGHT(state, { phaseId }) {
    state.highlightedPhaseIds = { ...state.highlightedPhaseIds, [phaseId]: true }
  },

  CLEAR_PHASE_HIGHLIGHT(state, { phaseId }) {
    const updated = { ...state.highlightedPhaseIds }
    delete updated[phaseId]
    state.highlightedPhaseIds = updated
  },

  SET_DELETED_PHASE_ID(state, { phaseId }) {
    state.deletedPhaseId = phaseId
  },

  CLEAR_DELETED_PHASE_ID(state) {
    state.deletedPhaseId = null
  },
}

export const actions = {
  async fetchBoard({ commit, state: s }, { pipeId }) {
    commit('SET_BOARD_LOADING', true)
    commit('SET_PIPE_ID', pipeId)
    try {
      const { $client } = useNuxtApp()
      const { data } = await KanbanService($client).fetchBoard({
        pipeId,
        filters: s.filters,
        orderBy: s.orderBy,
      })

      // Transform response dict into phases array (sorted by order) and stacks dict
      const phases = []
      const stacks = {}

      for (const phaseId of Object.keys(data)) {
        // Skip non-phase keys (e.g. "fields")
        if (phaseId === 'fields') continue
        const col = data[phaseId]
        phases.push({
          id: col.id,
          name: col.name,
          order: col.order,
          is_done_phase: col.is_done_phase,
          has_rules: col.has_rules || false,
        })
        stacks[col.id] = {
          count: col.count,
          late_count: col.late_count || 0,
          expired_count: col.expired_count || 0,
          results: col.results || [],
          loading: false,
        }
      }

      phases.sort((a, b) => a.order - b.order)
      const fields = data.fields || []
      commit('SET_BOARD', { phases, stacks, fields })
    } finally {
      commit('SET_BOARD_LOADING', false)
    }
  },

  async fetchMoreForPhase({ commit, state: s }, { phaseId }) {
    const stack = s.stacks[phaseId]
    if (!stack || stack.loading || stack.results.length >= stack.count) return

    commit('SET_PHASE_LOADING', { phaseId, loading: true })
    try {
      const { $client } = useNuxtApp()
      const { data } = await KanbanService($client).fetchMoreForPhase({
        pipeId: s.pipeId,
        phaseId,
        offset: stack.results.length,
      })
      commit('APPEND_CARDS_TO_PHASE', {
        phaseId,
        cards: data.results || [],
      })
    } finally {
      commit('SET_PHASE_LOADING', { phaseId, loading: false })
    }
  },

  startDrag({ commit }, { card, sourcePhaseId }) {
    commit('START_DRAG', { card, sourcePhaseId })
  },

  async stopDrag({ commit, state: s }, { targetPhaseId }) {
    if (!s.draggingCard || !s.draggingSourcePhaseId) {
      commit('CLEAR_DRAG_STATE')
      return
    }

    if (targetPhaseId === s.draggingSourcePhaseId) {
      commit('CLEAR_DRAG_STATE')
      return
    }

    const card = s.draggingCard

    // Use queue to serialize concurrent drag operations
    await dragQueue.add(async () => {
      try {
        const { $client } = useNuxtApp()
        const { data } = await KanbanService($client).moveCard({
          cardId: card.id,
          toPhaseId: targetPhaseId,
        })
        commit('MOVE_CARD_BETWEEN_PHASES', {
          card: data,
          fromPhaseId: s.draggingSourcePhaseId,
          toPhaseId: targetPhaseId,
        })
      } catch (error) {
        commit('CLEAR_DRAG_STATE')
        throw error
      }
    })

    commit('CLEAR_DRAG_STATE')
  },

  async createCard({ commit, state: s }, { phaseId }) {
    const { $client } = useNuxtApp()
    const { data } = await KanbanService($client).createCard({
      pipeId: s.pipeId,
      phaseId,
    })
    commit('ADD_CARD_TO_PHASE', { card: data, phaseId })
    return data
  },

  async createField({ commit, state: s }, { name, fieldType, required = false, options = {} }) {
    const { $client } = useNuxtApp()
    const { data } = await KanbanService($client).createField({
      pipeId: s.pipeId,
      name,
      field_type: fieldType,
      required,
      options,
    })
    commit('ADD_FIELD', data)
    return data
  },

  async updateField({ commit }, { fieldId, data: fieldData }) {
    const { $client } = useNuxtApp()
    const { data } = await KanbanService($client).updateField({
      fieldId,
      data: fieldData,
    })
    commit('UPDATE_FIELD', data)
    return data
  },

  async deleteField({ commit }, { fieldId }) {
    const { $client } = useNuxtApp()
    await KanbanService($client).deleteField({ fieldId })
    commit('REMOVE_FIELD', fieldId)
  },

  async createPhase({ commit, state: s }, { name }) {
    const { $client } = useNuxtApp()
    const { data } = await KanbanService($client).createPhase({
      pipeId: s.pipeId,
      name,
    })
    commit('ADD_PHASE', data)
    return data
  },

  async deletePhase({ commit }, { phaseId }) {
    const { $client } = useNuxtApp()
    await KanbanService($client).deletePhase({ phaseId })
    commit('REMOVE_PHASE', phaseId)
  },

  async reorderPhases({ commit, state: s }, { phaseIds }) {
    const previousPhases = [...s.phases]
    commit('REORDER_PHASES', phaseIds)
    try {
      const { $client } = useNuxtApp()
      await KanbanService($client).reorderPhases({
        pipeId: s.pipeId,
        phaseIds,
      })
    } catch (error) {
      // Rollback on failure
      commit('REORDER_PHASES', previousPhases.map((p) => p.id))
      throw error
    }
  },

  async updatePhase({ commit }, { phaseId, data }) {
    const { $client } = useNuxtApp()
    const { data: updated } = await KanbanService($client).updatePhase({
      phaseId,
      data,
    })
    commit('UPDATE_PHASE', updated)
    return updated
  },

  async applyFilters({ commit, dispatch, state: s }, { filters = {}, orderBy = 'order' }) {
    commit('SET_FILTERS', filters)
    commit('SET_ORDER_BY', orderBy)
    if (s.pipeId) {
      await dispatch('fetchBoard', { pipeId: s.pipeId })
    }
  },
}

export default {
  namespaced: true,
  state,
  getters,
  mutations,
  actions,
}
