import request from './request'

export const register = (data) => request.post('/users/register/', data)
export const login = (data) => request.post('/users/login/', data)
export const refreshToken = (data) => request.post('/users/refresh/', data)
export const getMe = () => request.get('/users/me/')