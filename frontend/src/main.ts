import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import './style.css'
import App from './App.vue'
import GraphPage from './pages/Graph.vue'
import AuthorPage from './pages/Author.vue'
import ForumPage from './pages/Forum.vue'
import LoginPage from './pages/Login.vue'
import RegisterPage from './pages/Register.vue'
import AnalysisPage from './pages/Analysis.vue'
import { getToken } from './api/http'

const router = createRouter({
	history: createWebHashHistory(),
	routes: [
		{ path: '/', component: GraphPage },
		{ path: '/analysis', component: AnalysisPage },
		{ path: '/author/:id', component: AuthorPage },
		{ path: '/forum', component: ForumPage, meta: { requiresAuth: false } },
		{ path: '/login', component: LoginPage },
		{ path: '/register', component: RegisterPage }
	]
})

router.beforeEach((to, _from, next) => {
	if (to.meta?.requiresAuth && !getToken()) return next('/login')
	next()
})

createApp(App).use(router).mount('#app')



