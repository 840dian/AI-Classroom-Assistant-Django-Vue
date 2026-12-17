import request from './request'

export const getConversations = () => request.get('/chat/conversations/')
export const createConversation = (data) => request.post('/chat/conversations/', data)
export const getConversationDetail = (id) => request.get(`/chat/conversations/${id}/`)
export const sendMessage = (id, content) =>
  request.post(`/chat/conversations/${id}/send/`, { content })
export const sendDirectMessage = (data) => request.post('/chat/direct/send/', data)
export const getDirectHistory = (userId) => request.get(`/chat/direct/history/${userId}/`)
export const getDirectContacts = () => request.get('/chat/direct/contacts/')
export const getDirectConversations = () => request.get('/chat/direct/conversations/')
export const deleteDirectConversation = (userId) =>
  request.delete(`/chat/direct/conversations/${userId}/`)
export const getDirectUnread = () => request.get('/chat/direct/unread/')