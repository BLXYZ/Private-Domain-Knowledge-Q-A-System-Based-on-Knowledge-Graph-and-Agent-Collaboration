import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'
import Login from './views/Login.vue'
import UserDashboard from './views/UserDashboard.vue'
import AdminDashboard from './views/AdminDashboard.vue'

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', component: Login },
  { path: '/user', component: UserDashboard, meta: { requiresAuth: true, role: 'user' } },
  { path: '/admin', component: AdminDashboard, meta: { requiresAuth: true, role: 'admin' } }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const token = localStorage.getItem('session_id')
  const userRole = localStorage.getItem('user_role')
  
  if (to.meta.requiresAuth) {
    if (!token) {
      next('/login')
      return
    }
    
    if (to.meta.role && to.meta.role !== userRole) {
      localStorage.removeItem('session_id')
      localStorage.removeItem('user_role')
      localStorage.removeItem('username')
      next('/login')
      return
    }
    
    try {
      const response = await fetch('/api/user/me', {
        headers: {
          'session-id': token
        }
      })
      
      if (response.ok) {
        const userData = await response.json()
        if (userData.id) {
          next()
        } else {
          localStorage.removeItem('session_id')
          localStorage.removeItem('user_role')
          localStorage.removeItem('username')
          next('/login')
        }
      } else {
        localStorage.removeItem('session_id')
        localStorage.removeItem('user_role')
        localStorage.removeItem('username')
        next('/login')
      }
    } catch (error) {
      console.error('验证session失败:', error)
      localStorage.removeItem('session_id')
      localStorage.removeItem('user_role')
      localStorage.removeItem('username')
      next('/login')
    }
  } else {
    if (token && to.path === '/login') {
      if (userRole === 'admin') {
        next('/admin')
      } else {
        next('/user')
      }
      return
    }
    next()
  }
})

const app = createApp(App)
app.use(router)
app.use(ElementPlus)
app.mount('#app')