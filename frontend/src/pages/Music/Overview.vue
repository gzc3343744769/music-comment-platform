<template>
  <div class="dashboard-page">
    <h1 class="page-title">
      分析总览 <small>资源热度榜 · stats_daily 物化</small>
    </h1>

    <!-- 1227 完整版动态波形：数据只用 summary 已有字段，不新增接口 -->
    <LiveFlow
      :total="summary.total_comments"
      :likes="summary.total_likes"
      :users="summary.total_users"
    />

    <BRow>
      <!-- 统计卡：1227 完整版 KPI 卡（柱状 / 面积折线 / 头像网络 / 区间滑杆） -->
      <BCol
        v-for="card in statCards"
        :key="card.title"
        xl="3"
        sm="6"
        xs="12"
      >
        <div
          class="pb-xlg h-100 kpi-card"
          :class="`kpi-card--${card.kind}`"
        >
          <Widget
            class="h-100 mb-0"
            :title="card.title"
          >
            <div class="kpi-inner">
              <div class="kpi-top">
                <h2 class="stat-value">{{ card.display }}</h2>
                <svg
                  v-if="card.kind === 'bars'"
                  class="kpi-spark"
                  viewBox="0 0 132 46"
                  aria-hidden="true"
                >
                  <path
                    d="M8 15H64L118 33"
                    fill="none"
                    stroke="rgba(34,38,44,0.28)"
                    stroke-width="2"
                  />
                  <circle
                    cx="8"
                    cy="15"
                    r="6"
                    fill="#ffffff"
                    stroke="rgba(34,38,44,0.3)"
                    stroke-width="1.4"
                  />
                  <circle
                    cx="118"
                    cy="33"
                    r="5.5"
                    fill="#25c6da"
                  />
                </svg>
                <i
                  v-else-if="card.kind === 'area'"
                  class="la la-heart kpi-heart"
                />
              </div>

              <div
                v-if="card.kind === 'bars'"
                class="kpi-bars"
                role="img"
                aria-label="最近 9 天每日新增评论迷你柱状图"
              >
                <i
                  v-for="(bar, i) in commentBars"
                  :key="i"
                  :style="{ height: `${bar.h}%`, background: bar.color }"
                />
              </div>

              <svg
                v-else-if="card.kind === 'area'"
                class="kpi-area"
                viewBox="0 0 200 70"
                preserveAspectRatio="none"
                role="img"
                aria-label="各资源累计点赞面积折线"
              >
                <defs>
                  <linearGradient
                    id="kpiAreaFill"
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop
                      offset="0%"
                      stop-color="#e88a68"
                      stop-opacity="0.5"
                    />
                    <stop
                      offset="100%"
                      stop-color="#e88a68"
                      stop-opacity="0"
                    />
                  </linearGradient>
                </defs>
                <path
                  :d="likeAreaFill"
                  fill="url(#kpiAreaFill)"
                />
                <path
                  :d="likeAreaLine"
                  fill="none"
                  stroke="#d96f4e"
                  stroke-width="2"
                  stroke-linejoin="round"
                />
                <circle
                  v-for="(pt, i) in likeAreaDots"
                  :key="i"
                  :cx="pt.x"
                  :cy="pt.y"
                  r="2.6"
                  fill="#ffffff"
                  stroke="#d96f4e"
                  stroke-width="1.4"
                />
              </svg>

              <svg
                v-else-if="card.kind === 'net'"
                class="kpi-net"
                viewBox="0 0 200 82"
                preserveAspectRatio="xMidYMid meet"
                aria-hidden="true"
              >
                <g
                  stroke="rgba(34,38,44,0.3)"
                  stroke-width="1.4"
                  fill="none"
                >
                  <path d="M38 40L96 26 154 22" />
                  <path d="M96 26L120 62" />
                  <path d="M120 62L164 48" />
                  <path d="M96 26L164 48" />
                </g>
                <circle
                  cx="96"
                  cy="26"
                  r="4.5"
                  fill="#ffffff"
                />
                <circle
                  cx="164"
                  cy="48"
                  r="6"
                  fill="#ffffff"
                />
                <circle
                  cx="164"
                  cy="48"
                  r="2.4"
                  fill="#8a6fb8"
                />
                <circle
                  cx="120"
                  cy="62"
                  r="9"
                  fill="#7fc8a9"
                />
                <circle
                  cx="38"
                  cy="40"
                  r="13"
                  fill="#ffffff"
                />
                <circle
                  cx="38"
                  cy="36"
                  r="4.6"
                  fill="#8c7a63"
                />
                <path
                  d="M28.6 48.4c1.6-5 5.2-7 9.4-7s7.8 2 9.4 7z"
                  fill="#8c7a63"
                />
                <circle
                  cx="158"
                  cy="18"
                  r="12"
                  fill="#ffffff"
                />
                <circle
                  cx="158"
                  cy="14"
                  r="4.2"
                  fill="#7f6a52"
                />
                <path
                  d="M149.4 25.6c1.5-4.6 4.8-6.4 8.6-6.4s7.1 1.8 8.6 6.4z"
                  fill="#7f6a52"
                />
              </svg>

              <div
                v-else-if="card.kind === 'slider'"
                class="kpi-slider"
                role="img"
                :aria-label="`平均情感分 ${card.display}，区间 -1 到 1`"
              >
                <div class="kpi-slider-scale">
                  <span>负面 -1</span>
                  <span>中性 0</span>
                  <span>正面 +1</span>
                </div>
                <div class="kpi-track">
                  <i
                    class="kpi-fill"
                    :style="{ width: `${sentimentPercent}%` }"
                  />
                  <i
                    class="kpi-knob"
                    :style="{ left: `${sentimentPercent}%` }"
                  />
                </div>
              </div>

              <div class="kpi-sub">
                <h6 class="stat-sub">{{ card.sub }}</h6>
                <p class="text-muted mb-0">
                  <small>{{ card.subLabel }}</small>
                </p>
              </div>
            </div>
          </Widget>
        </div>
      </BCol>

      <!-- 热度趋势 -->
      <BCol xs="12">
        <Widget
          title="<h5>热度 <span class='fw-semi-bold'>趋势</span></h5>"
          custom-header
          close
          collapse
        >
          <div class="d-flex align-items-center justify-content-between mb-3 gap-2 flex-wrap">
            <span class="text-muted small">
              跟随右上角「资源筛选」：选中 {{ trendResources.length }} 个资源，各画一条热度曲线 ·
              {{ granularity === 'day' ? '最近 30 天 · 数据来源 stats_daily（存储过程 + Event 每日 01:00 刷新）'
                                   : '最近 48 小时 · 数据来源 comment 表按小时聚合' }}
            </span>
            <div
              class="btn-group btn-group-sm"
              role="group"
              aria-label="趋势粒度"
            >
              <button
                type="button"
                class="btn"
                :class="granularity === 'day' ? 'btn-primary' : 'btn-outline-secondary'"
                @click="granularity = 'day'"
              >
                天
              </button>
              <button
                type="button"
                class="btn"
                :class="granularity === 'hour' ? 'btn-primary' : 'btn-outline-secondary'"
                @click="granularity = 'hour'"
              >
                小时
              </button>
            </div>
          </div>
          <VChart
            :option="trendOption"
            autoresize
            style="height: 480px"
          />
          <SqlSnippet
            class="mt-3"
            :sql="trendSql"
            op="SELECT"
            label="查询 —— stats_daily 热度物化表（/api/trend）"
          />
        </Widget>
      </BCol>
    </BRow>

    <BRow>
      <!-- 点赞构成 donut -->
      <BCol
        xs="12"
        lg="5"
        class="d-flex"
      >
        <Widget
          class="w-100 h-100 mb-0"
          title="<h5>点赞总量 <span class='fw-semi-bold'>构成</span></h5>"
          custom-header
          close
        >
          <VChart
            :option="donutOption"
            autoresize
            style="height: 340px"
          />
        </Widget>
      </BCol>

      <!-- 资源热度榜 -->
      <BCol
        xs="12"
        lg="7"
        class="d-flex"
      >
        <Widget
          class="w-100 h-100 mb-0"
          title="<h5>资源 <span class='fw-semi-bold'>热度榜</span></h5>"
          body-class="widget-table-overflow"
          custom-header
        >
          <div class="table-responsive">
            <table class="table table-lg mb-0 requests-table">
              <thead>
                <tr class="text-muted">
                  <th>资源</th>
                  <th>类型</th>
                  <th>评论量</th>
                  <th>点赞总量</th>
                  <th>正面占比</th>
                  <th>热度指数</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in displayedRows"
                  :key="row.thread_id"
                >
                  <td class="fw-semi-bold">
                    {{ row.name }}
                  </td>
                  <td>
                    <BBadge :variant="row.resource_type === 'playlist' ? 'info' : 'primary'">
                      {{ row.resource_type === 'playlist' ? '歌单' : '歌曲' }}
                    </BBadge>
                  </td>
                  <td>{{ row.comment_count }}</td>
                  <td>{{ row.liked_total.toLocaleString() }}</td>
                  <td style="min-width: 120px">
                    <div
                      class="pos-bar"
                      role="progressbar"
                      :aria-valuenow="Math.round(row.pos_ratio * 100)"
                      aria-valuemin="0"
                      aria-valuemax="100"
                    >
                      <div
                        class="pos-bar-fill"
                        :style="{ width: Math.round(row.pos_ratio * 100) + '%', background: posGradient(row.pos_ratio) }"
                      />
                    </div>
                    <small class="text-muted">{{ (row.pos_ratio * 100).toFixed(1) }}%</small>
                  </td>
                  <td>
                    <span class="fw-semi-bold">{{ row.heat_score }}</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <SqlSnippet
            class="m-3 mb-2"
            :sql="overviewSql"
            op="SELECT"
            label="查询 —— 总览榜单（/api/overview）"
          />
          <SqlSnippet
            class="m-3 mt-0"
            :sql="viewDefSql"
            op="VIEW"
            label="视图定义 —— v_resource_overview 资源聚合"
          />
        </Widget>
      </BCol>
    </BRow>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import Widget from '@/components/Widget/Widget.vue'
import SqlSnippet from '@/components/SqlSnippet/SqlSnippet.vue'
import LiveFlow from '@/components/LiveFlow/LiveFlow.vue'
import VChart from 'vue-echarts'
import { setupEcharts } from './echartsSetup'
import { musicApi, type OverviewRow } from '@/api/music'
import { useResourceFilterStore } from '@/store/resourceFilter'
import { storeToRefs } from 'pinia'
import * as mock from './mock'

setupEcharts()

const filterStore = useResourceFilterStore()
const { selected: filterSelected } = storeToRefs(filterStore)

const rows = ref<OverviewRow[]>(mock.overview)
const summary = ref(mock.summary)

// 全局资源筛选：只影响资源榜单与环形图，统计卡保持全平台口径
const displayedRows = computed(() =>
  filterSelected.value.length
    ? rows.value.filter((r) => filterSelected.value.includes(r.thread_id))
    : rows.value,
)

const statCards = computed(() => [
  // 1227 完整版四卡：kind 决定卡内可视化（bars 迷你柱 / area 面积折线 / net 头像网络 / slider 区间滑杆）
  // 指标均来自仓库版 /api/overview 的 summary；原「采集总量」由「平均情感分」替代（summary.avg_sentiment）
  { title: '评论总量', display: String(summary.value.total_comments), kind: 'bars', sub: `${summary.value.fresh_resources} 个资源新鲜`, subLabel: 'TTL < 24h' },
  { title: '点赞总量', display: summary.value.total_likes.toLocaleString(), kind: 'area', sub: `${summary.value.stale_resources} 个资源待重采`, subLabel: 'TTL 过期' },
  { title: '收录用户', display: String(summary.value.total_users), kind: 'net', sub: '昵称脱敏入库', subLabel: 'user 表' },
  { title: '平均情感分', display: Number(summary.value.avg_sentiment ?? 0).toFixed(2), kind: 'slider', sub: '词典 + 规则打标', subLabel: '[-1, 1]' },
])

/** 卡一迷你柱：聚合已拉取的趋势数据，最近 9 天每日新增评论（全部资源合计） */
const commentBars = computed(() => {
  const series = Object.values(trendMap.value).map((t) => t.comments ?? [])
  const len = Math.max(...series.map((a) => a.length), 0)
  const daily = Array.from({ length: len }, (_, i) => series.reduce((sum, a) => sum + (a[i] ?? 0), 0))
  const values = daily.slice(-9)
  if (!values.length) return []
  const max = Math.max(...values, 1)
  const avg = values.reduce((sum, v) => sum + v, 0) / values.length
  return values.map((v) => ({
    h: Math.max(14, Math.round((v / max) * 100)),
    color: v === max ? '#1593ad' : (v >= avg ? '#25c6da' : 'rgba(90, 140, 160, 0.35)'),
  }))
})

/** 卡二面积折线：各资源点赞量升序累加（与 1227 版同口径，数据来自 rows） */
const likeAreaPoints = computed(() => {
  const sorted = [...rows.value].map((r) => r.liked_total || 0).sort((a, b) => a - b)
  const cum: number[] = [0]
  sorted.forEach((v) => cum.push(cum[cum.length - 1] + v))
  const total = cum[cum.length - 1] || 1
  const stepX = 200 / Math.max(cum.length - 1, 1)
  return cum.map((v, i) => ({
    x: +(i * stepX).toFixed(1),
    y: +(62 - (v / total) * 54).toFixed(1),
  }))
})
const likeAreaLine = computed(() => likeAreaPoints.value.map((pt, i) => `${i ? 'L' : 'M'}${pt.x} ${pt.y}`).join(' '))
const likeAreaFill = computed(() => `${likeAreaLine.value} L200 70 L0 70 Z`)
const likeAreaDots = computed(() => likeAreaPoints.value.filter((_, i) => i > 0))

/** 卡四滑杆：情感分 [-1,1] 映射到 0~100% */
const sentimentPercent = computed(() => {
  const v = Number(summary.value.avg_sentiment ?? 0)
  return Math.min(100, Math.max(0, ((v + 1) / 2) * 100)).toFixed(1)
})

// 歌单/歌曲归属配色：按 thread_id 稳定取色（与回复树页一致）
// 资源配色与 1227 环图同源的暖色系，替代模板蓝紫绿彩虹色
// 暖色透明玻璃为核心（桃/琥珀），1227 条形图蓝 #25c6da 只作搭配色之一
const THREAD_COLORS = ['#e88a68', '#25c6da', '#e8b04e', '#4fb286', '#9b8fd4', '#d98cb0', '#5b8dd9', '#c2512f']
// 正面占比条：按数值在玫红→琥珀→薄荷之间渐变，不再三档平色
function posGradient(ratio: number): string {
  if (ratio >= 0.6) return 'linear-gradient(90deg, #7fc8a9, #1f9d8f)'
  if (ratio >= 0.4) return 'linear-gradient(90deg, #f2c879, #e8a94e)'
  return 'linear-gradient(90deg, #eda0a8, #d95f6e)'
}

// 按资源在榜单中的顺序取色：同页不同资源必不同色（哈希取色曾让两个资源撞成同款薄荷绿）
function resourceColor(tid: string): string {
  const idx = rows.value.findIndex((r) => r.thread_id === tid)
  return THREAD_COLORS[(idx >= 0 ? idx : 0) % THREAD_COLORS.length]
}

// 热度趋势跟随顶部全局资源筛选：选中几个资源就画几条折线，未选则显示全部
// 粒度：天（stats_daily 物化）/ 小时（comment 表按小时聚合，最近 48h）
const granularity = ref<'day' | 'hour'>('day')
const trendMap = ref<Record<string, { dates: string[]; heat: number[]; comments: number[] }>>({})
const trendResources = computed(() =>
  filterSelected.value.length ? filterSelected.value : rows.value.map((r) => r.thread_id),
)

async function fetchTrends() {
  const ids = trendResources.value
  const results = await Promise.all(ids.map((id) => musicApi.trend(id, 30, granularity.value)))
  const map: Record<string, { dates: string[]; heat: number[]; comments: number[] }> = {}
  ids.forEach((id, i) => {
    map[id] = { dates: results[i].dates, heat: results[i].heat, comments: results[i].comments ?? [] }
  })
  trendMap.value = map
}

const trendOption = computed(() => {
  const ids = Object.keys(trendMap.value)
  const dates = ids.length ? trendMap.value[ids[0]].dates : []
  return {
    tooltip: { trigger: 'axis', backgroundColor: 'rgba(255,251,247,0.94)', borderColor: 'rgba(201,144,110,0.35)', textStyle: { color: '#2a2e35' } },
    // 图例与坐标轴文字白色，适配深色玻璃卡片
    legend: { type: 'scroll', top: 0, textStyle: { color: '#1f232b', fontWeight: 600, textBorderColor: 'rgba(255,255,255,0.9)', textBorderWidth: 3 } },
    grid: { left: 48, right: 56, top: 48, bottom: 32 },
    xAxis: {
      type: 'category',
      data: dates,
      axisLabel: { color: '#1f232b', fontWeight: 600, textBorderColor: 'rgba(255,255,255,0.9)', textBorderWidth: 3 },
    },
    yAxis: [
      {
        type: 'value',
        name: '热度指数',
        axisLabel: { color: '#1f232b', fontWeight: 600, textBorderColor: 'rgba(255,255,255,0.9)', textBorderWidth: 3 },
        nameTextStyle: { color: '#1f232b', fontWeight: 600, textBorderColor: 'rgba(255,255,255,0.9)', textBorderWidth: 3 },
        splitLine: { lineStyle: { color: 'rgba(90,70,55,0.3)' } },
      },
    ],
    series: ids.map((id) => ({
      name: rows.value.find((r) => r.thread_id === id)?.name ?? id,
      type: 'line',
      smooth: true,
      data: trendMap.value[id].heat,
      itemStyle: { color: resourceColor(id), borderColor: '#fff', borderWidth: 1 },
      lineStyle: { width: 2.6, shadowColor: resourceColor(id), shadowBlur: 6, shadowOffsetY: 2 },
      areaStyle: { color: resourceColor(id), opacity: 0.07 },
      symbol: 'circle',
      symbolSize: 5,
    })),
  }
})

const donutOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)', backgroundColor: 'rgba(255,251,247,0.94)', borderColor: 'rgba(201,144,110,0.35)', textStyle: { color: '#2a2e35' } },
  // 图例 ≤8 个直接平铺全显示，超过 8 个才启用翻页式图例；文字白色适配深色玻璃卡
  legend: {
    bottom: 0,
    type: displayedRows.value.length > 8 ? 'scroll' : 'plain',
    textStyle: { color: '#1f232b', fontWeight: 600, textBorderColor: 'rgba(255,255,255,0.9)', textBorderWidth: 3 },
  },
  series: [{
    type: 'pie',
    radius: ['40%', '62%'],
    center: ['50%', '42%'],
    label: { show: false },
    emphasis: { scaleSize: 6, itemStyle: { shadowBlur: 16, shadowColor: 'rgba(120,70,40,0.35)' } },
    data: displayedRows.value.map((r) => ({ name: r.name, value: r.liked_total, itemStyle: { color: resourceColor(r.thread_id), borderColor: 'rgba(255,255,255,0.8)', borderWidth: 2.5, borderRadius: 6 } })),
  }],
}))

// 与后端 /api/overview 逐字对应：视图聚合 + 关联歌单/歌曲取资源名，按热度降序
const overviewSql = `SELECT v.thread_id, v.resource_type, v.resource_id,
       COALESCE(p.name, s.name, v.thread_id) AS name,
       v.comment_count, v.liked_total, v.avg_sentiment, v.pos_ratio,
       v.heat_score, v.first_comment_at, v.last_comment_at
FROM v_resource_overview v
LEFT JOIN playlist p ON p.playlist_id = v.resource_id AND v.resource_type = 'playlist'
LEFT JOIN song s     ON s.song_id     = v.resource_id AND v.resource_type = 'song'
ORDER BY v.heat_score DESC;`

// 与 schema.sql 中的视图定义逐字一致（热度指数 = 0.4·LN(1+评论量) + 0.3·LN(1+点赞) + 0.3·正面占比）
const viewDefSql = `CREATE VIEW v_resource_overview AS
SELECT thread_id,
       MAX(resource_type)                                          AS resource_type,
       MAX(resource_id)                                            AS resource_id,
       COUNT(*)                                                    AS comment_count,
       COALESCE(SUM(liked_count), 0)                               AS liked_total,
       ROUND(AVG(sentiment_score), 4)                              AS avg_sentiment,
       ROUND(COALESCE(SUM(sentiment_score >= 0.2)
             / NULLIF(SUM(sentiment_score IS NOT NULL), 0), 0), 4) AS pos_ratio,
       ROUND(0.4 * LN(1 + COUNT(*))
             + 0.3 * LN(1 + COALESCE(SUM(liked_count), 0))
             + 0.3 * COALESCE(SUM(sentiment_score >= 0.2)
                   / NULLIF(SUM(sentiment_score IS NOT NULL), 0), 0.5), 4) AS heat_score,
       MIN(comment_time)                                           AS first_comment_at,
       MAX(comment_time)                                           AS last_comment_at
FROM comment
GROUP BY thread_id;`

// 与后端 /api/trend 逐字对应：天粒度走 stats_daily，小时粒度按小时桶聚合 comment（热度公式同口径）
const trendSql = `-- 天粒度（granularity=day）：stats_daily 物化表
SELECT stat_date, comment_count, heat_score
FROM stats_daily
WHERE thread_id = 'R_SO_4_1851652156'
ORDER BY stat_date DESC LIMIT 30;

-- 小时粒度（granularity=hour）：comment 表最近 48 小时按小时聚合（x 轴=日期+小时，无分钟）
SELECT DATE_FORMAT(comment_time, '%m/%d %H:00') AS bucket,
       COUNT(*)                                 AS comment_count,
       ROUND(0.4 * LN(1 + COUNT(*))
             + 0.3 * LN(1 + COALESCE(SUM(liked_count), 0))
             + 0.3 * COALESCE(SUM(sentiment_score >= 0.2)
                   / NULLIF(SUM(sentiment_score IS NOT NULL), 0), 0.5), 4) AS heat_score
FROM comment
WHERE thread_id = 'R_SO_4_1851652156' AND comment_time >= NOW() - INTERVAL 48 HOUR
GROUP BY bucket ORDER BY bucket;

-- 物化来源：CALL proc_refresh_stats_daily(p_date)
-- 由 Event evt_refresh_stats_daily 每日 01:00 自动执行（DELETE 旧批次 + INSERT 重算）`

onMounted(async () => {
  filterStore.loadOptions()
  const res = await musicApi.overview()
  rows.value = res.rows
  summary.value = res.summary
  await fetchTrends()
})

// 全局资源筛选变化 → 趋势图重新按选中资源集合拉取
watch(filterSelected, fetchTrends)
// 粒度切换（天/小时）→ 重新拉取
watch(granularity, fetchTrends)
</script>

<style scoped>
/* 1227 完整版四张 KPI 卡：迷你柱 / 面积折线 / 头像网络 / 区间滑杆 */
.kpi-card { min-height: 300px; }
.kpi-card :deep(.widget) { min-height: 300px; display: flex; flex-direction: column; }
.kpi-card :deep(.widget-body) { flex: 1 1 auto; display: flex; flex-direction: column; padding-top: 6px; padding-bottom: 6px; }
.kpi-inner { flex: 1 1 auto; display: flex; flex-direction: column; gap: 8px; min-height: 0; }
.kpi-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.dashboard-page .kpi-card :deep(.widget-body) h2.stat-value {
  font-size: clamp(2.3rem, 2.5vw, 3.1rem);
  font-weight: 700;
  line-height: 1.04;
  letter-spacing: -0.01em;
  font-variant-numeric: tabular-nums;
  background: linear-gradient(178deg, #4ed6e4 0%, #25c6da 44%, #1593ad 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  color: transparent;
  filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.95))) drop-shadow(0 0 calc(var(--halo, 0) * 11px) rgba(255,255,255,calc(var(--halo, 0) * 0.8))) drop-shadow(0 2px 12px rgba(21, 147, 173, 0.3));
  min-width: 0;
  white-space: nowrap;
}
.kpi-spark { flex: 0 0 auto; width: 76px; height: 28px; margin-top: 6px; }
.kpi-heart { flex: 0 0 auto; margin-top: 10px; font-size: 1.55rem; line-height: 1; color: #e05a6d; text-shadow: 0 2px 10px rgba(224, 90, 109, 0.35); }
.kpi-bars { flex: 1 1 auto; display: flex; align-items: flex-end; gap: 5px; min-height: 70px; padding: 4px 2px 3px; border-bottom: 1px solid rgba(90, 70, 55, calc(0.25 + var(--halo, 0) * 0.35)); }
.kpi-bars i { flex: 1 1 0; min-width: 0; border-radius: 2px 2px 0 0; transition: height 0.35s ease; box-shadow: inset 0 0 0 1px rgba(255,255,255,calc(var(--halo, 0) * 0.55)); filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.5))); }
.kpi-area { flex: 1 1 auto; width: 100%; min-height: 70px; filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.6))); }
.kpi-net { flex: 1 1 auto; width: 100%; min-height: 74px; filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.6))); }
.kpi-slider { flex: 1 1 auto; display: flex; flex-direction: column; justify-content: center; gap: 9px; min-height: 70px; }
.kpi-slider-scale { display: flex; justify-content: space-between; font-size: 0.7rem; font-weight: 600; color: rgba(44, 37, 30, calc(0.66 + var(--halo, 0) * 0.34)); }
.kpi-track { position: relative; height: 10px; border-radius: 999px; background: rgba(120, 105, 92, calc(0.32 + var(--halo, 0) * 0.3)); box-shadow: inset 0 1px 2px rgba(90,60,40,0.18), 0 0 0 1px rgba(255,255,255,calc(var(--halo, 0) * 0.5)); }
.kpi-fill { position: absolute; left: 0; top: 0; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #25c6da, #1f9d8f); }
.kpi-knob { position: absolute; top: 50%; width: 18px; height: 18px; margin-left: -9px; transform: translateY(-50%); border-radius: 50%; background: #fff; box-shadow: 0 1px 5px rgba(0,0,0,0.3), 0 0 0 1px rgba(0,0,0,0.05); }
.kpi-sub { margin-top: auto; }
.kpi-card .stat-sub { font-size: 1rem; }
/* 第四卡亮面白卡（1227 设计稿）：文字数字走深色；透明度拉低时由 _glass 的 --glass-alpha 统一接管卡面 */
.kpi-card--slider :deep(.widget) {
  background: linear-gradient(180deg, rgba(255,255,255,0.97), rgba(242,240,238,0.95)) !important;
  border-color: rgba(255,255,255,0.95) !important;
}
.kpi-card--slider :deep(.widget) .title,
.kpi-card--slider :deep(.widget) .title * { color: #17171b !important; }
.dashboard-page .kpi-card--slider :deep(.widget-body) h2.stat-value { background: none; -webkit-text-fill-color: #1f9d8f; color: #177a6e; filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.95))) drop-shadow(0 0 calc(var(--halo, 0) * 11px) rgba(255,255,255,calc(var(--halo, 0) * 0.8))); }
.kpi-card--slider :deep(.widget) .stat-sub { color: #2a2a30 !important; }
.kpi-card--slider :deep(.widget) .text-muted,
.kpi-card--slider :deep(.widget) .text-muted small { color: rgba(48,44,42,calc(0.7 + var(--halo, 0) * 0.3)) !important; }
/* 四卡数字各有色调（蓝/桃/紫/青），红色只保留爱心小点缀 */
.dashboard-page .kpi-card--area :deep(.widget-body) h2.stat-value { background: linear-gradient(178deg, #f4b183 0%, #e88a68 48%, #d96f4e 100%); -webkit-background-clip: text; background-clip: text; filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.95))) drop-shadow(0 0 calc(var(--halo, 0) * 11px) rgba(255,255,255,calc(var(--halo, 0) * 0.8))) drop-shadow(0 2px 12px rgba(217, 111, 78, 0.3)); }
.dashboard-page .kpi-card--net :deep(.widget-body) h2.stat-value { background: linear-gradient(178deg, #cdb2e8 0%, #b08fc4 48%, #8a6fb8 100%); -webkit-background-clip: text; background-clip: text; filter: drop-shadow(0 0 calc(var(--halo, 0) * 3px) rgba(255,255,255,calc(var(--halo, 0) * 0.95))) drop-shadow(0 0 calc(var(--halo, 0) * 11px) rgba(255,255,255,calc(var(--halo, 0) * 0.8))) drop-shadow(0 2px 12px rgba(138, 111, 184, 0.3)); }
@media (prefers-reduced-motion: reduce) { .kpi-bars i { transition: none; } }
.pos-bar { height: 6px; border-radius: 999px; background: rgba(120,90,70,0.16); box-shadow: inset 0 1px 2px rgba(90,60,40,0.14); overflow: hidden; }
.pos-bar-fill { height: 100%; border-radius: 999px; transition: width 0.5s ease; }
</style>
