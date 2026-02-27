export default (client) => ({
  getWorkCalendar({ pipeId }) {
    return client.get(`/pipe/pipes/${pipeId}/work-calendar/`)
  },
  updateWorkCalendar({ pipeId, data }) {
    return client.put(`/pipe/pipes/${pipeId}/work-calendar/`, data)
  },
  getSLAPolicy({ pipeId }) {
    return client.get(`/pipe/pipes/${pipeId}/sla-policy/`)
  },
  updateSLAPolicy({ pipeId, data }) {
    return client.put(`/pipe/pipes/${pipeId}/sla-policy/`, data)
  },
  getStartFormConfig({ pipeId }) {
    return client.get(`/pipe/pipe/${pipeId}/start-form/`)
  },
  updateStartFormConfig({ pipeId, data }) {
    return client.patch(`/pipe/pipe/${pipeId}/start-form/`, data)
  },
  listPhaseRules({ phaseId }) {
    return client.get(`/pipe/pipe/phases/${phaseId}/rules/`)
  },
  createPhaseRule({ phaseId, data }) {
    return client.post(`/pipe/pipe/phases/${phaseId}/rules/`, data)
  },
  updatePhaseRule({ phaseId, ruleId, data }) {
    return client.patch(`/pipe/pipe/phases/${phaseId}/rules/${ruleId}/`, data)
  },
  deletePhaseRule({ phaseId, ruleId }) {
    return client.delete(`/pipe/pipe/phases/${phaseId}/rules/${ruleId}/`)
  },
})
