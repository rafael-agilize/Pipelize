/**
 * Registers WebSocket event handlers for pipe kanban real-time updates.
 * Called from plugin.js with the $realtime instance.
 */
import debounce from 'lodash/debounce'

const debouncedReorder = debounce((store, order) => {
  store.commit('pipe/kanban/REORDER_PHASES', order)
}, 200)

export const registerRealtimeEvents = (realtime) => {
  realtime.registerEvent('card_phase_changed', ({ store }, data) => {
    store.commit('pipe/kanban/MOVE_CARD_BETWEEN_PHASES', {
      card: data.card,
      fromPhaseId: data.from_phase_id,
      toPhaseId: data.to_phase_id,
    })
  })

  realtime.registerEvent('card_created', ({ store }, data) => {
    store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
      card: { ...data.card, comment_count: data.card.comment_count ?? 0 },
      phaseId: data.card.current_phase_id,
    })
  })

  realtime.registerEvent('card_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_CARD', { card: data.card })
  })

  realtime.registerEvent('card_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/REMOVE_CARD', { cardId: data.card_id })
  })

  realtime.registerEvent('phase_created', ({ store }, data) => {
    store.commit('pipe/kanban/ADD_PHASE', data.phase)
  })

  realtime.registerEvent('phase_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_PHASE', data.phase)
    store.commit('pipe/kanban/SET_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
    setTimeout(() => {
      store.commit('pipe/kanban/CLEAR_PHASE_HIGHLIGHT', { phaseId: data.phase.id })
    }, 1200)
  })

  realtime.registerEvent('phase_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/RELOCATE_CARDS_FROM_PHASE', { fromPhaseId: data.phase_id })
    store.commit('pipe/kanban/REMOVE_PHASE', data.phase_id)
    store.commit('pipe/kanban/SET_DELETED_PHASE_ID', { phaseId: data.phase_id })
  })

  realtime.registerEvent('phases_reordered', ({ store }, data) => {
    debouncedReorder(store, data.order)
  })

  realtime.registerEvent('card_restored', ({ store }, data) => {
    const phases = store.getters['pipe/kanban/getPhases']
    if (!phases || phases.length === 0) return

    const phaseExists = phases.some((p) => p.id === data.card.current_phase_id)
    const targetPhaseId = phaseExists ? data.card.current_phase_id : phases[0].id

    store.commit('pipe/kanban/ADD_CARD_TO_PHASE', {
      card: { ...data.card, comment_count: data.card.comment_count ?? 0 },
      phaseId: targetPhaseId,
    })
  })

  realtime.registerEvent('comment_created', ({ store }, data) => {
    store.commit('pipe/kanban/INCREMENT_CARD_COMMENT_COUNT', { cardId: data.card_id })
    store.commit('pipe/kanban/SET_PENDING_COMMENT', {
      cardId: data.card_id,
      comment: data.comment,
    })
  })
}
