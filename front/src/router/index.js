import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/courses' },
  { path: '/login', component: () => import('../views/Login.vue') },
  { path: '/register', component: () => import('../views/Register.vue') },
  { path: '/courses', component: () => import('../views/CourseList.vue') },
  { path: '/courses/:id', component: () => import('../views/CourseDetail.vue') },
  { path: '/all-courses', component: () => import('../views/AllCourses.vue') },
  { path: '/timetable', component: () => import('../views/Timetable.vue') },
  { path: '/teacher-manage', component: () => import('../views/TeacherManage.vue') },
  { path: '/ai/summary', component: () => import('../views/Summary.vue') },
  { path: '/teacher/course/:id/students', component: () => import('../views/CourseStudents.vue') },
  { path: '/messages', component: () => import('../views/Messages.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('access_token')
  if (!token && to.path !== '/login' && to.path !== '/register') {
    next('/login')
  } else {
    next()
  }
})

export default router