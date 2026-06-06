<template>
  <div class="analysis-page">
    <div class="panel" style="padding:24px; margin-bottom:24px;">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
        <h2 style="margin:0;">指标分析</h2>
        <button @click="printReport" class="btn btn-outline btn-sm">🖨️生成/打印报表</button>
      </div>
      <div v-if="loading" style="text-align:center; padding:40px;">加载中...</div>
      <div v-else>
        <!-- Cards -->
        <div style="display:flex; gap:24px; margin-bottom:24px;">
          <div class="card panel">
            <h3>总学者数</h3>
            <div class="number">{{ stats.overview.totalAuthors }}</div>
          </div>
          <div class="card panel">
            <h3>总合作关系</h3>
            <div class="number">{{ stats.overview.totalCollaborations }}</div>
          </div>
          <div class="card panel">
            <h3>网络密度
              <span title="实际存在的合作关系占理论上所有可能合作关系的比例。数值越大，代表学术圈子越紧密。" style="cursor:help; font-size:0.8rem; opacity:0.6;">(❓)</span>
            </h3>
            <div class="number">{{ stats.overview.density }}</div>
            <div style="font-size:0.75rem; color:#94a3b8; margin-top:4px;">反映学术圈子的紧密程度</div>
          </div>
        </div>

        <!-- Charts -->
        <div style="display:flex; gap:24px; height:400px;">
          <div class="panel" style="flex:1; padding:16px;">
            <h4>核心学者榜单 (Top 10)</h4>
            <div ref="barChartRef" style="width:100%; height:340px;"></div>
          </div>
          <div class="panel" style="flex:1; padding:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center;">
               <h4 style="margin:0;">科研活跃度分布</h4>
               <span style="font-size:0.75rem; color:#64748b;">(基于发文量统计)</span>
            </div>
            <div ref="pieChartRef" style="width:100%; height:340px;"></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

// HARDCODED for guaranteed connectivity
const API_BASE = 'http://localhost:8000/api'
const loading = ref(true)
const stats = ref<any>({ overview: {}, topScholars: [], distribution: [] })
const barChartRef = ref<HTMLDivElement|null>(null)
const pieChartRef = ref<HTMLDivElement|null>(null)

onMounted(async () => {
  try {
    const { data } = await axios.get(`${API_BASE}/graph/stats`)
    stats.value = data
    loading.value = false
    await nextTick()
    initCharts()
  } catch (e) {
    console.error(e)
    loading.value = false
  }
})

function initCharts() {
  if (barChartRef.value) {
    const barChart = echarts.init(barChartRef.value)
    barChart.setOption({
      tooltip: { trigger: 'axis' },
      toolbox: {
        feature: {
          saveAsImage: { title: '导出图片' }
        }
      },
      xAxis: { type: 'value' },
      yAxis: { type: 'category', data: stats.value.topScholars.map((s:any) => s.name).reverse() },
      series: [{
        type: 'bar',
        data: stats.value.topScholars.map((s:any) => s.value).reverse(),
        itemStyle: { color: '#3b82f6' }
      }],
      grid: { left: '15%', right: '5%', top: '5%', bottom: '5%' }
    })
  }

  if (pieChartRef.value) {
    const pieChart = echarts.init(pieChartRef.value)
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      toolbox: {
        feature: {
          saveAsImage: { title: '导出图片' }
        }
      },
      legend: { bottom: 10 },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        data: stats.value.distribution,
        itemStyle: {
           borderRadius: 10,
           borderColor: '#fff',
           borderWidth: 2
        }
      }]
    })
  }
}

function printReport() {
  window.print()
}
</script>

<style scoped>
.card {
  flex: 1;
  padding: 24px;
  text-align: center;
  background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
}
.card h3 {
  margin: 0 0 8px;
  color: #64748b;
  font-size: 1rem;
}
.number {
  font-size: 2.5rem;
  font-weight: 800;
  color: var(--primary);
}
</style>
