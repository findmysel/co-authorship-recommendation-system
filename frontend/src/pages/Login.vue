<template>
  <div class="panel" style="padding:24px; max-width:400px; margin: 40px auto; text-align: center;">
    <h2 style="margin:0 0 24px; font-weight:800; color:var(--primary);">登录</h2>
    <form @submit.prevent="submit" style="display:grid; gap:16px;">
      <input v-model="email" type="email" placeholder="邮箱" class="input" />
      <input v-model="password" type="password" placeholder="密码" class="input" />
      <button :disabled="loading" class="btn">
        {{ loading ? '登录中...' : '登录' }}
      </button>
    </form>
    <div style="margin-top:16px; font-size:14px;">
      <router-link to="/register" style="color:var(--primary); text-decoration:none;">没有账号？去注册</router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { http, setToken } from '../api/http'

const router = useRouter()
const email = ref('')
const password = ref('')
const loading = ref(false)

async function submit() {
  if (!email.value || !password.value) {
    alert('请填写邮箱和密码')
    return
  }
  loading.value = true
  try {
    const { data } = await http.post('/auth/login', { email: email.value, password: password.value })
    setToken(data.access_token)
    router.push('/')
  } catch (err: any) {
    console.error('Login error:', err)
    let msg = '登录失败，请检查网络或凭据'
    const detail = err.response?.data?.detail
    if (detail) {
      msg = Array.isArray(detail) 
        ? detail.map(d => typeof d === 'string' ? d : (d.msg || JSON.stringify(d))).join('; ')
        : detail
    }
    alert(msg)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
</style>
