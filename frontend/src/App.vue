<template>
  <div>
    <nav class="nav">
      <div class="brand">
        <span style="color:var(--accent);">GNN</span> Scholarly
      </div>
      <div class="nav-links">
        <a href="#/">网络分析</a>
        <a href="#/analysis">指标分析</a>
        <a href="#/forum">学术论坛</a>
      </div>
      <div style="margin-left:auto; display:flex; gap:16px; align-items:center;">
        <template v-if="!isLoggedIn">
          <a href="#/login" class="nav-item">登录</a>
          <a href="#/register" class="btn btn-sm" style="padding:0.4rem 0.8rem; font-size:0.9rem;">注册</a>
        </template>
        <template v-else>
           <span class="text-secondary text-sm" style="margin-right:8px;">欢迎</span>
           <a href="#/" @click.prevent="logout" class="nav-item">退出</a>
        </template>
      </div>
    </nav>
    <main style="padding: 24px; max-width: 1200px; margin: 0 auto;">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, watchEffect } from 'vue'
import { useRouter } from 'vue-router'
import { setToken, getToken } from './api/http'

const router = useRouter()
const isLoggedIn = ref(false)

// Check auth status reactively
watchEffect(() => {
  // Trigger on route change effectively
  router.currentRoute.value
  isLoggedIn.value = !!getToken()
})

function logout() {
  setToken(null)
  isLoggedIn.value = false
  router.push('/login')
}
</script>

<style scoped>
.nav {
  display: flex;
  align-items: center;
  padding: 0 24px;
  height: 64px;
  background: #fff;
  border-bottom: 1px solid var(--panel-border);
  position: sticky;
  top: 0;
  z-index: 100;
}
.brand {
  font-size: 1.25rem;
  font-weight: 800;
  color: var(--primary);
  margin-right: 48px;
  letter-spacing: -0.5px;
}
.nav-links {
  display: flex;
  gap: 24px;
}
.nav-links a, .nav-item {
  text-decoration: none;
  color: var(--text-secondary);
  font-weight: 500;
  font-size: 0.95rem;
  transition: color 0.2s;
}
.nav-links a:hover, .nav-item:hover {
  color: var(--accent);
}
.router-link-active {
  color: var(--accent) !important;
}
</style>





