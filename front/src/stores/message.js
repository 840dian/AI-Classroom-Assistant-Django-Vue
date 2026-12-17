import { defineStore } from 'pinia'
import { getDirectUnread } from '../api/chat'

export const useMessageStore = defineStore('message', {
  state: () => ({ unread: 0 }),
  actions: {
    async refreshUnread() {
      try {
        const data = await getDirectUnread()
        this.unread = data.unread || 0
      } catch (e) {
        this.unread = 0
      }
    },
  },
})