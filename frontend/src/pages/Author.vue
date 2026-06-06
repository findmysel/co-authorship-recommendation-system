<template>
  <div class="panel" style="padding:16px;">

    <h2 style="margin:4px 0 12px;">作者详情</h2>
    <div style="display:flex; gap:16px; flex-wrap:wrap;">
      <div style="flex:2; min-width:280px;">
        <div style="opacity:.75;">ID: {{ id }}</div>
        <div style="opacity:.75;">姓名: {{ author?.name || '正在加载...' }}</div>
        <div v-if="apiVersion" style="margin-top:20px; font-size:0.7rem; opacity:0.3;">API Version: {{ apiVersion }}</div>
      </div>
      <div style="flex:3; min-width:280px;">
        <h3 style="margin:0 0 12px; display:flex; align-items:center;">
          <span style="font-size:1.5rem; margin-right:8px;">🧠</span> 
          GNN 智能推荐 / 潜在合作者
          <span title="推荐机制：采用混合推荐模型。优先基于图结构进行预测；其次进行语义匹配；最后由领域专家补位。确保结果不为空。" style="cursor:help; margin-left:8px; font-size:0.9rem; opacity:0.6;">(算法说明)</span>
        </h3>
        
        <div v-if="loadingRecs" class="text-muted" style="padding:20px;">推荐引擎计算中...</div>
        
        <ul v-else-if="recos.length > 0" style="list-style:none; padding:0; margin:0; display:grid; gap:8px;">
          <li v-for="r in recos" :key="r.authorId" class="panel" style="padding:10px 12px; display:flex; justify-content:space-between; align-items:center; border-left: 4px solid var(--accent); transition: transform 0.2s;" onmouseover="this.style.transform='translateX(5px)'" onmouseout="this.style.transform='translateX(0)'">
            <div style="display:flex; flex-direction:column;">
               <b style="font-size:1.1rem;">{{ r.name || r.authorId }}</b>
               <span v-if="r.reason" class="text-xs" style="color:var(--primary); font-weight:600; margin-top:2px;">{{ r.reason }}</span>
               <span class="text-xs text-muted">ID: {{ r.authorId }}</span>
            </div>
            <div style="text-align:right;">
              <span style="font-size:1.2rem; font-weight:800; color:var(--primary);">{{ r.score }}</span>
              <div style="font-size:0.75rem; color:#94a3b8;">匹配指数</div>
            </div>
          </li>
        </ul>
        
        <div v-else style="color:#94a3b8; padding:20px; text-align:center; font-style:italic; border:1px dashed #cbd5e1; border-radius:8px;">
           暂无推荐结果。 (Debug: {{ debugInfo || 'None' }})
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import axios from 'axios'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const id = route.params.id as string
// HARDCODED for guaranteed connectivity
const API_BASE = 'http://localhost:8000/api'
const author = ref<any>(null)
const recos = ref<any[]>([])
const loadingRecs = ref(false)
const apiVersion = ref('')
const debugInfo = ref('')

const initData = async () => {
  try {
    const targetUrl = `${API_BASE}/graph/recommend/${id}`
    debugInfo.value = `请求中: ${targetUrl}`
    
    // 1. Fetch Basic Info 
    axios.get(`${API_BASE}/graph/author/${id}`).then(res => {
        author.value = res.data
    }).catch(err => {
        console.error("Author fetch failed", err)
    })

    // 2. Fetch Recos
    loadingRecs.value = true
    const recRes = await axios.get(targetUrl)
    recos.value = recRes.data.recommendations || []
    apiVersion.value = recRes.data.version || 'v2-legacy'
    debugInfo.value = `Success (${apiVersion.value})`
  } catch (e: any) {
    console.error("Fetch Error:", e)
    const status = e.response?.status || 'Network'
    const msg = e.message || 'Error'
    debugInfo.value = `${status}: ${msg} | URL: ${API_BASE}/graph/recommend/${id}`
  } finally {
    loadingRecs.value = false
  }
}

onMounted(() => {
  initData()
})
</script>

<style scoped>
</style>



