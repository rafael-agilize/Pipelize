export default (client) => {
  return {
    getMetaInformation(token) {
      return client.get(`/pipe/pipe/start-form/${token}/`)
    },
    submit(token, values) {
      return client.post(`/pipe/pipe/start-form/${token}/submit/`, {
        data: values,
      })
    },
  }
}
