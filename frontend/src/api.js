import axios from 'axios'
const api = axios.create({ baseURL: 'http://localhost:8000' })
export const analyze = (files) => {
  const form = new FormData()
  files.forEach((f) => form.append('files', f))
  return api.post('/analyze', form).then((r) => r.data)
}
export const getMetrics = () => api.get('/metrics').then((r) => r.data)
export const saveReview = (body) => api.post('/review', body)
