import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from './api'
export const useAuth = defineStore('auth', () => {
  const user = ref(null)
  const ready = ref(false)
  const unread = ref(0)
  async function load() {
    if (localStorage.getItem('access')) {
      try {user.value = await api.get('me/', {silent: true})} catch {clear()}
    }
    ready.value = true
  }
  function clear() {user.value = null; unread.value = 0; localStorage.removeItem('access'); localStorage.removeItem('refresh')}
  async function login(form) {
    const data = await api.post('auth/login/', form)
    localStorage.setItem('access', data.access); localStorage.setItem('refresh', data.refresh); user.value = data.user
  }
  async function logout() {
    try {await api.post('auth/logout/', {refresh: localStorage.getItem('refresh')})} finally {clear()}
  }
  async function refreshUnread() {
    if (!user.value) return
    try {unread.value = (await api.get('notifications/unread-count/', {silent: true})).count} catch {}
  }
  return {user, ready, unread, load, clear, login, logout, refreshUnread}
})
