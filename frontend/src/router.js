import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from './store'
const router = createRouter({history: createWebHistory(), scrollBehavior: () => ({top: 0}), routes: [
  {path: '/', component: () => import('./views/Home.vue')},
  {path: '/spots/:id', component: () => import('./views/Spot.vue')},
  {path: '/login', component: () => import('./views/Auth.vue')},
  {path: '/trips', component: () => import('./views/Trips.vue'), meta: {auth: true}},
  {path: '/trips/:id', component: () => import('./views/Trip.vue'), meta: {auth: true}},
  {path: '/notes', component: () => import('./views/Notes.vue')},
  {path: '/notes/create', component: () => import('./views/NoteEditor.vue'), meta: {auth: true}},
  {path: '/notes/:id/edit', component: () => import('./views/NoteEditor.vue'), meta: {auth: true}},
  {path: '/notes/:id', component: () => import('./views/Note.vue')},
  {path: '/profile', component: () => import('./views/Profile.vue'), meta: {auth: true}},
  {path: '/admin', component: () => import('./views/Admin.vue'), meta: {auth: true, admin: true}},
  {path: '/:pathMatch(.*)*', component: () => import('./views/NotFound.vue')},
]})
router.beforeEach(async to => {
  const auth = useAuth()
  if (!auth.ready) await auth.load()
  if (to.meta.auth && !auth.user) return {path: '/login', query: {redirect: to.fullPath}}
  if (to.meta.admin && auth.user?.role !== 'admin') return '/'
})
router.afterEach(() => useAuth().refreshUnread())
export default router
