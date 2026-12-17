import { defineStore } from 'pinia'
import { login as loginApi, getMe } from '../api/user'

export const useUserStore = defineStore('user', {
  state: () => ({
    access: localStorage.getItem('access_token') || '',
    refresh: localStorage.getItem('refresh_token') || '',
    userInfo: null,
  }),

  actions: {
    async login(form) {
      const data = await loginApi(form)
      this.access = data.access
      this.refresh = data.refresh
      localStorage.setItem('access_token', data.access)
      localStorage.setItem('refresh_token', data.refresh)
      await this.fetchMe()
    },

    async fetchMe() {
      this.userInfo = await getMe()
    },

    logout() {
      this.access = ''
      this.refresh = ''
      this.userInfo = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
    },
  },
})