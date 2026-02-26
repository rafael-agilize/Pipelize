import KanbanService from '@baserow/modules/pipe/services/kanban'
import { GroupTaskQueue } from '@baserow/modules/core/utils/queue'

// Shared drag queue to serialize concurrent drag-drop operations
const dragQueue = new GroupTaskQueue()

export const state = () => ({
  pipeId: null,
  phases: [], // ordered Phase objects [{id, name, order, is_done_phase}]
  stacks: {}, // { [phase_id]: { count, late_count, expired_count, results: [], loading: false } }
  draggingCard: null,
  draggingSourcePhaseId: null,
  filters: {}, // { 'filter__field_{id}': value }
  orderBy: 'order',
  boardLoading: false,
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

  isBoardLoading(state) {
    return state.boardLoading
  },
}

export const mutations = {
  SET_BOARD(state, { phases, stacks }) {
    state.phases = phases
    state.stacks = stacks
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
      toStack.results.unshift(card)
      toStack.count = (toStack.count || 0) + 1
    }
  },

  ADD_CARD_TO_PHASE(state, { card, phaseId }) {
    const stack = state.stacks[phaseId]
    if (stack) {
      stack.results.unshift(card)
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

  SET_FILTERS(state, filters) {
    state.filters = filters
  },

  SET_ORDER_BY(state, orderBy) {
    state.orderBy = orderBy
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
        const col = data[phaseId]
        phases.push({
          id: col.id,
          name: col.name,
          order: col.order,
          is_done_phase: col.is_done_phase,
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
      commit('SET_BOARD', { phases, stacks })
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

  async applyFilters({ commit, dispatch }, { filters = {}, orderBy = 'order' }) {
    commit('SET_FILTERS', filters)
    commit('SET_ORDER_BY', orderBy)
    const pipeId = useNuxtApp().$store?.state?.['pipe/kanban']?.pipeId
    if (pipeId) {
      await dispatch('fetchBoard', { pipeId })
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
