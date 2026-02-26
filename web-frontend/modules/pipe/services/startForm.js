export default (client) => {
  return {
    getMetaInformation(token) {
      return client.get(`/pipe/start-form/${token}/`)
    },
    submit(token, values) {
      return client.post(`/pipe/start-form/${token}/submit/`, { data: values })
    },
  }
}
