<template>
  <div class="panel" style="padding:16px;">
    <h2 style="margin:4px 0 12px;">学术论坛</h2>
    <form @submit.prevent="createPost" style="display:grid; gap:8px; margin-bottom:16px;">
      <input v-model="title" placeholder="帖子标题"
        style="padding:10px 12px; border-radius:10px; border:1px solid #2a335b; background:#0b1020; color:#e5e7eb;" />
      <textarea v-model="content" placeholder="内容..." rows="4"
        style="padding:10px 12px; border-radius:10px; border:1px solid #2a335b; background:#0b1020; color:#e5e7eb;"></textarea>
      <div>
        <button :disabled="loading" style="padding:10px 14px; border-radius:10px; background:linear-gradient(135deg,#6ee7ff,#a685ff); border:none; color:#0b1020; font-weight:700;">
          {{ loading ? '发布中...' : '发布' }}
        </button>
      </div>
    </form>

    <div style="display:grid; gap:10px;">
      <div v-for="p in posts" :key="p.id" class="panel" style="padding:12px;">
        <div style="font-weight:700;">{{ p.title }}</div>
        <div style="opacity:.8; white-space:pre-wrap;">{{ p.content }}</div>
        <div style="margin-top:8px; display:flex; gap:8px;">
          <button @click="remove(p.id)" style="padding:6px 10px; border-radius:8px; background:#2a335b; color:#e5e7eb; border:1px solid rgba(255,255,255,.08)">删除</button>
        </div>
      </div>
    </div>

    <div style="display:flex; gap:8px; justify-content:center; margin-top:12px;">
      <button @click="prev" :disabled="offset===0" style="padding:8px 12px; border-radius:8px; background:#2a335b; color:#e5e7eb; border:1px solid rgba(255,255,255,.08)">上一页</button>
      <button @click="next" style="padding:8px 12px; border-radius:8px; background:#2a335b; color:#e5e7eb; border:1px solid rgba(255,255,255,.08)">下一页</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import axios from 'axios'
import { onMounted, ref } from 'vue'

// HARDCODED for guaranteed connectivity
const API_BASE = 'http://localhost:8000/api'
const posts = ref<any[]>([])
const title = ref('')
const content = ref('')
const loading = ref(false)
const limit = 20
const offset = ref(0)

async function fetchPosts() {
  const { data } = await axios.get(`${API_BASE}/forum/posts?offset=${offset.value}&limit=${limit}`)
  posts.value = data
}

async function createPost() {
  if (!title.value || !content.value) return
  loading.value = true
  try {
    await axios.post(`${API_BASE}/forum/posts`, { title: title.value, content: content.value })
    title.value = ''
    content.value = ''
    await fetchPosts()
  } finally {
    loading.value = false
  }
}

async function remove(id: number) {
  await axios.delete(`${API_BASE}/forum/posts/${id}`)
  await fetchPosts()
}

function next() { offset.value += limit; fetchPosts() }
function prev() { offset.value = Math.max(0, offset.value - limit); fetchPosts() }

onMounted(fetchPosts)
</script>

<style scoped>
</style>



