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

  createCard({ pipeId, phaseId, data = {} }) {
    return client.post(`/pipe/pipe/${pipeId}/phases/${phaseId}/cards/`, {
      phase_id: phaseId,
      data,
    })
  },

  createCardComment({ cardId, message, parentId = null }) {
    return client.post(`/pipe/pipe/cards/${cardId}/comments/`, {
      message,
      parent_id: parentId,
    })
  },

  // Field management
  fetchFields({ pipeId }) {
    return client.get(`/pipe/pipe/${pipeId}/fields/`)
  },

  createField({ pipeId, ...fieldData }) {
    return client.post(`/pipe/pipe/${pipeId}/fields/`, fieldData)
  },

  updateField({ fieldId, data }) {
    return client.patch(`/pipe/pipe/fields/${fieldId}/`, data)
  },

  deleteField({ fieldId }) {
    return client.delete(`/pipe/pipe/fields/${fieldId}/`)
  },

  // Phase management
  createPhase({ pipeId, name }) {
    return client.post(`/pipe/pipe/${pipeId}/phases/`, { name })
  },

  updatePhase({ phaseId, data }) {
    return client.patch(`/pipe/pipe/phases/${phaseId}/`, data)
  },

  deletePhase({ phaseId }) {
    return client.delete(`/pipe/pipe/phases/${phaseId}/`)
  },

  reorderPhases({ pipeId, phaseIds }) {
    return client.post(`/pipe/pipe/${pipeId}/phases/order/`, {
      phase_ids: phaseIds,
    })
  },
})
