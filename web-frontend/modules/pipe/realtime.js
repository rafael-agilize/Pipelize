/**
 * Registers WebSocket event handlers for pipe kanban real-time updates.
 * Called from plugin.js with the $realtime instance.
 */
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
      card: data.card,
      phaseId: data.card.current_phase_id,
    })
  })

  realtime.registerEvent('card_updated', ({ store }, data) => {
    store.commit('pipe/kanban/UPDATE_CARD', { card: data.card })
  })

  realtime.registerEvent('card_deleted', ({ store }, data) => {
    store.commit('pipe/kanban/REMOVE_CARD', { cardId: data.card_id })
  })
}
