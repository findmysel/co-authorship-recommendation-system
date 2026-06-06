<template>
  <div class="graph-page">
    <!-- Search Section -->
    <div class="search-section panel" style="padding: 24px; margin-bottom: 24px;">
      <h2 style="margin-top:0; margin-bottom:16px; font-size:1.5rem;">学术合著网络分析</h2>
      <div style="display:flex; gap:12px;">
        <input 
          v-model="searchQuery" 
          @keyup.enter="() => handleSearch(1)"
          placeholder="请输入作者姓名 (例如: 李伟, 王平)" 
          class="input" 
          style="flex:1; font-size:1rem;"
        />
        <button @click="() => handleSearch(1)" class="btn">搜索</button>
      </div>
    </div>

    <!-- Results List -->
    <div v-if="viewMode === 'list'" class="results-section">
      <div v-if="loading" class="text-muted" style="text-align:center; padding:40px;">正在加载...</div>
      
      <div v-else class="results-container">
        <!-- Pagination Controls -->
        <div class="panel" style="padding:12px; margin-bottom:16px; display:flex; justify-content:space-between; align-items:center;">
           <span class="text-secondary text-sm">
             共 {{ totalItems }} 位学者 (当前第 {{ currentPage }} 页)
           </span>
           <div style="display:flex; gap:8px;">
             <button :disabled="currentPage <= 1" @click="changePage(-1)" class="btn btn-sm btn-outline">上一页</button>
             <button :disabled="results.length < itemsPerPage && (totalItems > 0 ? currentPage * itemsPerPage >= totalItems : true)" @click="changePage(1)" class="btn btn-sm btn-outline">下一页</button>
           </div>
        </div>

        <div v-if="results.length === 0" class="text-muted" style="text-align:center; padding:40px;">
           未找到相关作者。
        </div>

        <div v-else class="results-grid">
           <!-- Items -->
        <div v-for="author in results" :key="author.authorId" class="panel result-card" @click="selectAuthor(author)">
          <div style="font-weight:700; font-size:1.1rem; color:var(--primary); margin-bottom:4px;">
            {{ author.name }}
          </div>
          <div class="text-sm text-secondary">
            论文数: <span style="font-weight:600; color:var(--accent);">{{ author.paperCount }}</span>
          </div>
          <div class="text-sm text-muted" style="margin-top:4px;">ID: {{ author.authorId }}</div>
          <div style="margin-top:8px; display:flex; gap:8px;">
             <button @click.stop="viewDetails(author.authorId)" class="btn btn-sm btn-outline">查看推荐/详情</button>
          </div>
        </div>
      </div>
    </div>
    </div>

    <!-- Graph View -->
    <div v-show="viewMode === 'graph'" class="graph-container panel" style="position:relative; height:700px;">
      <div style="position:absolute; top:16px; left:16px; z-index:10; display:flex; gap:12px;">
        <button @click="viewMode = 'list'" class="btn btn-secondary text-sm">← 返回</button>
        <div class="panel" style="padding:4px 12px; display:flex; align-items:center; gap:8px;">
            <label style="display:flex; align-items:center; font-size:0.9rem; cursor:pointer; user-select:none;">
                <input type="checkbox" :checked="showInternalEdges" @change="toggleInternalEdges" style="margin-right:6px;">
                显示邻居间关系
            </label>
        </div>
      </div>
      <div ref="chartRef" style="width:100%; height:100%;"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import * as echarts from 'echarts'
import { onMounted, ref, nextTick } from 'vue'
import axios from 'axios'
import { useRouter } from 'vue-router'

const router = useRouter()
// HARDCODED for guaranteed connectivity
const API_BASE = 'http://localhost:8000/api'

// State
const searchQuery = ref('')
const viewMode = ref<'list' | 'graph'>('list')
const results = ref<any[]>([])
const loading = ref(false)
const chartRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

// Pagination State
const currentPage = ref(1)
const totalItems = ref(0)
const itemsPerPage = ref(20)

// Graph Data
const nodeSet = new Set<string>()
const edgesSet = new Set<string>()

// Graph Controls
const showInternalEdges = ref(false) // Default to clean star view
const currentRootId = ref('')

function toggleInternalEdges() {
    showInternalEdges.value = !showInternalEdges.value
    if (currentRootId.value) loadGraph(currentRootId.value)
}

function handleZoom(ratio: number) {
    if (!chart) return
    const currentOption = chart.getOption() as any
    // ECharts dispatchAction can be used for zoom, or just re-set option with zoom
    // But easier to use the API:
    chart.dispatchAction({
        type: 'dataZoom',
        start: 0,
        end: 100
        // This is for cartesian. For graph roam, it's different.
    })
    // Actually, simple dispatch 'roam' is hard.
    // Let's use getOption -> setOption with zoom level or center.
    // OR simpler: just use toolbar dataZoom if available?
    // Let's stick to mouse roam for now, maybe add explicit buttons later if requested.
    // The user asked for "presentation form optimization", clearing the hairball is #1.
}

// Initial Load
onMounted(() => {
    handleSearch()
})

async function handleSearch(newPage = 1) {
  loading.value = true
  viewMode.value = 'list'
  
  // If new search query (not page change), reset to page 1
  if (newPage === 1) currentPage.value = 1
  else currentPage.value = newPage

  try {
    const params: any = { 
        page: currentPage.value, 
        limit: itemsPerPage.value 
    }
    if (searchQuery.value.trim()) {
        params.name = searchQuery.value
    }

    const { data } = await axios.get(`${API_BASE}/graph/search`, { params })
    
    // Check if response is paginated or list (backward compatibility)
    if (Array.isArray(data)) {
        results.value = data
        totalItems.value = data.length
    } else {
        results.value = data.items
        totalItems.value = data.total
    }
  } catch (e) {
    console.error(e)
    results.value = []
  } finally {
    loading.value = false
  }
}

function changePage(delta: number) {
    const newPage = currentPage.value + delta
    if (newPage >= 1) handleSearch(newPage)
}

async function selectAuthor(author: any) {
  viewMode.value = 'graph'
  await nextTick()
  initChart()
  loadGraph(author.authorId)
}

function viewDetails(id: string) {
    router.push(`/author/${id}`)
}

function initChart() {
  if (!chartRef.value) return
  if (!chart) {
    chart = echarts.init(chartRef.value)
    chart.on('click', handleGraphClick)
  }
  chart.resize()
}

async function loadGraph(rootId: string) {
  currentRootId.value = rootId
  chart?.showLoading()
  nodeSet.clear()
  edgesSet.clear()
  try {
    const { data } = await axios.get(`${API_BASE}/graph/author/${rootId}?limit=40`) // Increase limit
    const nodes: any[] = []
    const edges: any[] = []
    const categories: any[] = [
       { name: '核心作者', itemStyle: { color: '#dc2626' } },
       { name: '直接合作者', itemStyle: { color: '#2563eb' } },
       { name: '间接合作者', itemStyle: { color: '#059669' } }
    ]

    const addNode = (id: string, name?: string, cat = 1, size = 20) => {
      if (nodeSet.has(id)) return
      nodeSet.add(id)
      nodes.push({
        id,
        name: name || id,
        symbolSize: size,
        value: size,
        category: cat,
        label: { show: size > 15 } // Show label for important nodes
      })
    }
    const addEdge = (s: string, t: string, w: number, extras: any = {}) => {
      const key = `${s}->${t}`
      if (edgesSet.has(key)) return
      edgesSet.add(key)
      edges.push({ 
          source: s, 
          target: t, 
          value: w, 
          ...extras,
          lineStyle: { width: 1 + Math.log(w || 1) * 2 } 
      })
    }

    // Process Backend Data
    // Root
    addNode(data.authorId, data.authorId, 0, 50) 
    
    // Neighbors
    for (const n of data.neighbors) {
      addNode(n.authorId, n.name, 1, 20 + Math.min(25, (n.weight || 1)))
    }
    
    // Edges (Induced Subgraph - from backend)
    // Edges (Induced Subgraph - from backend)
    // Filter internal edges if toggle is off
    const isDirectWithRoot = (u: string, v: string) => u === data.authorId || v === data.authorId

    if (data.edges) {
        for (const e of data.edges) {
            if (!showInternalEdges.value && !isDirectWithRoot(e.source, e.target)) {
                 continue 
            }
            addEdge(e.source, e.target, e.weight, { paperTitles: e.paperTitles })
        }
    } else {
        // Fallback for old API response (though backend is updated)
        for (const n of data.neighbors) {
           // Direct edges always added
           const s = data.authorId
           const t = n.authorId
           addEdge(s, t, n.weight, { paperTitles: n.paperTitles })
        }
    }

    // Helper map for names
    const nameMap = new Map<string, string>();
    nodes.forEach(n => nameMap.set(n.id, n.name));

    // Update edges with names for tooltip
    edges.forEach(e => {
        e.sourceName = nameMap.get(e.source) || e.source;
        e.targetName = nameMap.get(e.target) || e.target;
    });

    renderChart(nodes, edges, categories)
  } finally {
    chart?.hideLoading()
  }
}

function renderChart(nodes: any[], links: any[], categories: any[] = []) {
  if (!categories.length) {
      categories = [{name:'节点'}]
  }
  chart?.setOption({
    backgroundColor: '#ffffff',
    title: { 
        text: '学术合著网络图谱', 
        left: 'center', 
        top: 10,
        textStyle: { color: '#1e293b', fontSize: 16 }
    },
    tooltip: {
        trigger: 'item',
        formatter: (params: any) => {
            if (params.dataType === 'edge') {
                const sName = params.data.sourceName || params.data.source;
                const tName = params.data.targetName || params.data.target;
                
                let titles = params.data.paperTitles || [];
                let titleHtml = titles.length > 0 
                    ? '<br/><span style="font-weight:600; color:#cbd5e1;">合作论文:</span><br/>' + titles.map((t:string) => `• ${t}`).join('<br/>') 
                    : '<br/><span style="color:#94a3b8;">(无具体合作论文记录)</span>';
                
                return `<div style="text-align:left;">
                          <span style="font-weight:bold; color:#f8fafc;">${sName}</span> 
                          <span style="color:#94a3b8;">与</span> 
                          <span style="font-weight:bold; color:#f8fafc;">${tName}</span>
                          <br/>
                          合作频次: <span style="color:#fbbf24; font-weight:bold;">${params.data.value}</span>
                          ${titleHtml}
                        </div>`;
            }
            const catName = params.data.category === 0 ? '核心作者' : (params.data.category === 1 ? '直接合作者' : '间接合作者');
            return `<div style="text-align:left;">
                      <span style="font-size:1.1em; font-weight:bold; color:#f8fafc;">${params.name}</span><br/>
                      <span style="color:#94a3b8;">类型:</span> ${catName}<br/>
                      <span style="color:#94a3b8;">ID:</span> ${params.data.id}
                    </div>`
        },
        backgroundColor: 'rgba(15, 23, 42, 0.9)',
        borderColor: '#334155',
        textStyle: { color: '#f1f5f9' }
    },
    legend: { 
        data: categories.map(c => c.name), 
        bottom: 20,
        textStyle: { color: '#64748b' }
    },
    animationDuration: 1500,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      layout: 'force',
      categories: categories,
      force: {
        repulsion: 2500, // Massive increase to spread nodes
        edgeLength: [120, 300],
        gravity: 0.2, // Stronger gravity to keep cluster centered but spread
        friction: 0.6
      },
      data: nodes,
      links: links,
      roam: true,
      draggable: true,
      label: {
        color: '#0f172a',
        position: 'right',
        formatter: '{b}',
        fontSize: 12,
        fontWeight: 600
      },
      lineStyle: {
        color: 'source',
        curveness: 0.2, // Curved edges
        opacity: 0.6
      },
      emphasis: {
        focus: 'adjacency',
        lineStyle: { width: 5, opacity: 1 },
        label: { show: true }
      }
    }]
  })
}

// Handle graph node click
function handleGraphClick(params: any) {
  if (params.dataType === 'node') {
    // Expand graph from this node
    loadGraph(params.data.id);
  }
}

// Resize handler
window.addEventListener('resize', () => chart?.resize())
</script>

<style scoped>
.result-card {
  padding: 16px;
  cursor: pointer;
  border-left: 4px solid transparent;
  transition: all 0.2s;
}
.result-card:hover {
  border-left-color: var(--accent);
  background: #f1f5f9;
}
.results-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}
</style>
