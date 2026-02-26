export default (client) => ({
  fetchBoard({ pipeId, limit = 50, offset = 0, filters = {}, orderBy = 'order' }) {
    const params = new URLSearchParams({
      limit,
      offset,
      order_by: orderBy,
    })
    Object.entries(filters).forEach(([k, v]) => params.append(k, v))
    return client.get(`/pipe/pipe/${pipeId}/kanban/`, { params })
  },

  fetchMoreForPhase({ pipeId, phaseId, limit = 50, offset }) {
    return client.get(`/pipe/pipe/${pipeId}/phases/${phaseId}/cards/`, {
      params: { limit, offset, order_by: 'order' },
    })
  },

  moveCard({ cardId, toPhaseId }) {
    return client.post(`/pipe/pipe/cards/${cardId}/move/`, {
      to_phase_id: toPhaseId,
    })
  },

  fetchCardDetail({ cardId }) {
    return client.get(`/pipe/pipe/cards/${cardId}/`)
  },

  updateCard({ cardId, data }) {
    return client.patch(`/pipe/pipe/cards/${cardId}/`, { data })
  },

  fetchCardHistory({ cardId }) {
    return client.get(`/pipe/pipe/cards/${cardId}/history/`)
  },

  fetchCardComments({ cardId }) {
    return client.get(`/pipe/pipe/cards/${cardId}/comments/`)
  },

  createCardComment({ cardId, message, parentId = null }) {
    return client.post(`/pipe/pipe/cards/${cardId}/comments/`, {
      message,
      parent_id: parentId,
    })
  },
})
