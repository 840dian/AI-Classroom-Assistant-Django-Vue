import request from './request'

export const createSummary = (data) => request.post('/ai/summaries/', data)
export const getSummary = (id) => request.get(`/ai/summaries/${id}/`)