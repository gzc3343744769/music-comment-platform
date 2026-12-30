<template>
  <div class="dashboard-page">
    <h1 class="page-title">
      蹿升热评榜 <small>拉链表 SCD Type 2 · 点赞增速</small>
    </h1>
    <!-- 增速柱状图 -->
    <Widget
      :title="chartTitle"
      custom-header
    >
      <VChart
        :option="barOption"
        autoresize
        :style="{ height: chartHeight }"
      />
    </Widget>

    <!-- 榜单 -->
    <Widget
      
      title="<h5>正在发酵的热评</h5>"
      custom-header
    >
      <div class="d-flex align-items-center gap-2 flex-wrap mb-2">
        <span class="small fw-semi-bold">数据来源</span>
        <BFormSelect
          v-model="source"
          size="sm"
          style="max-width: 180px"
          :options="[
            { value: 'all', text: '统一查看' },
            { value: 'auto', text: '自动采集（定时）' },
            { value: 'manual', text: '手动采集' },
          ]"
        />
        <small class="text-muted">按拉链快照批次的采集来源过滤</small>
      </div>
      <div class="table-responsive">
        <table class="table table-lg mb-0 requests-table">
          <thead>
            <tr class="text-muted">
              <th>#</th>
              <th>用户</th>
              <th>评论内容</th>
              <th class="num">点赞变化</th>
              <th class="num">增速/小时</th>
              <th>资源</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, idx) in rows"
              :key="row.comment_id"
            >
              <td>
                <span
                  class="rank-pill fw-semi-bold"
                  :style="{ backgroundColor: rankColorLight(idx, rows.length, 0.72), color: rankColorDark(idx, rows.length) }"
                >{{ idx + 1 }}</span>
              </td>
              <td class="text-nowrap">
                <span class="fw-semi-bold">{{ row.user_nickname }}</span>
              </td>
              <td>
                <span class="content-clamp" :title="row.content">{{ row.content }}</span>
              </td>
              <td class="text-nowrap num">
                <span class="text-muted">{{ row.prev_liked.toLocaleString() }}</span>
                <i
                  class="la la-arrow-right mx-1 rotate-315"
                  :style="{ color: rankColor(idx, rows.length) }"
                />
                <span class="fw-semi-bold">{{ row.cur_liked.toLocaleString() }}</span>
                <BBadge
                  class="ms-1"
                  :style="{ backgroundColor: rankColorLight(idx, rows.length, 0.78), color: rankColorDark(idx, rows.length) }"
                >+{{ row.likes_gained.toLocaleString() }}</BBadge>
              </td>
              <td class="num">
                <span
                  class="fw-semi-bold"
                  :style="{ color: rankColorDark(idx, rows.length) }"
                >{{ Number(row.likes_per_hour).toFixed(1) }}<small class="speed-unit">/h</small></span>
              </td>
              <td class="text-nowrap">
                <span
                  class="d-inline-block me-1 align-middle"
                  :style="{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: threadColor(row.thread_id) }"
                />
                <span class="resource-name">{{ row.resource_name ?? threadName(row.thread_id) }}</span>
              </td>
            </tr>
            <tr v-if="!rows.length">
              <td colspan="6">
                <div class="empty-state">
                  <i class="la la-music empty-icon" />
                  暂无发酵中的热评，换个数据来源试试
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="d-flex align-items-center justify-content-between gap-2 mt-2 mb-0">
        <BPagination
          v-model="page"
          :total-rows="total"
          :per-page="PER_PAGE"
          size="sm"
          class="mb-0"
        />
        <div class="d-flex align-items-center gap-1 small text-muted text-nowrap">
          <span>共 {{ total }} 条 / {{ totalPages }} 页</span>
          <BFormInput
            v-model="jumpPage"
            size="sm"
            style="width: 52px"
            class="text-center"
            @keyup.enter="doJump"
          />
          <span>页，回车跳转</span>
        </div>
      </div>
      <SqlSnippet
        class="mt-3"
        :sql="risingQuerySql"
        op="SELECT"
        label="查询 —— 蹿升榜（/api/rising，source=all）"
      />
      <SqlSnippet
        class="mt-2"
        :sql="risingViewSql"
        op="VIEW"
        label="视图定义 —— v_rising_comments（拉链表 + LAG 点赞增速）"
      />
    </Widget>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import Widget from '@/components/Widget/Widget.vue'
import SqlSnippet from '@/components/SqlSnippet/SqlSnippet.vue'
import VChart from 'vue-echarts'
import { setupEcharts } from './echartsSetup'
import { musicApi, type RisingRow } from '@/api/music'
import { useResourceFilterStore } from '@/store/resourceFilter'
import { storeToRefs } from 'pinia'
import { threads } from './mock'
import { rankColor, rankColorDark, rankColorLight } from './rankColors'

setupEcharts()

const filterStore = useResourceFilterStore()
const { selected: filterSelected } = storeToRefs(filterStore)

const rows = ref<RisingRow[]>([])
const source = ref<'all' | 'auto' | 'manual'>('all')

// 分页：图表与榜单同页联动，每页 20 条，页数按后端总数计算
const PER_PAGE = 20
const page = ref(1)
const total = ref(0)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PER_PAGE)))
const jumpPage = ref('1')

function doJump() {
  const p = Math.min(totalPages.value, Math.max(1, Number(jumpPage.value) || 1))
  page.value = p
  jumpPage.value = String(p)
  fetchRows()
}

watch(page, () => {
  fetchRows()
  // 翻页后回到页面顶部，直接看新一页的图表与榜单
  document.querySelector('.content')?.scrollTo({ top: 0, behavior: 'smooth' })
})

// 当前页对应的 Top 区间：第 1 页 Top 1-20，第 2 页 Top 21-40 …
const rangeLabel = computed(() => {
  const start = (page.value - 1) * PER_PAGE
  const end = start + (rows.value.length || PER_PAGE)
  return `${start + 1}-${end}`
})

const chartTitle = computed(() =>
  `<h5>点赞增速 Top ${rangeLabel.value}</h5>`,
)

function threadName(threadId: string): string {
  const hit = threads.find((t) => t.threadId === threadId)?.name
  if (hit) return hit
  const kind = threadId.startsWith('A_PL') ? '歌单' : '歌曲'
  return `${kind} · …${threadId.slice(-4)}`
}

const chartHeight = computed(() => `${Math.min(640, Math.max(320, rows.value.length * 38 + 72))}px`)

// 歌单/歌曲归属配色：按 thread_id 稳定取色，区分不同资源（与回复树页一致）
// 暖色透明玻璃为核心（桃/琥珀），1227 条形图蓝 #25c6da 只作搭配色之一
const THREAD_COLORS = ['#e88a68', '#25c6da', '#e8b04e', '#4fb286', '#9b8fd4', '#d98cb0', '#5b8dd9', '#c2512f']
function threadColor(tid: string): string {
  // FNV-1a + 乘法散列：相近的 thread_id 也能分散到不同色（旧哈希曾把不同资源撞成同色）
  let h = 0x811c9dc5
  for (const ch of tid) {
    h ^= ch.charCodeAt(0)
    h = Math.imul(h, 0x01000193)
  }
  h = Math.imul(h ^ (h >>> 13), 0x5bd1e995)
  return THREAD_COLORS[Math.abs(h) % THREAD_COLORS.length]
}

async function fetchRows() {
  const res = await musicApi.rising(source.value, filterSelected.value, page.value, PER_PAGE)
  rows.value = res.rows
  total.value = res.total
  // 筛选变化导致总数变少时，把当前页收敛回最后一页
  const maxPage = Math.max(1, Math.ceil(res.total / PER_PAGE))
  if (page.value > maxPage) {
    page.value = maxPage
    return fetchRows()
  }
}

onMounted(() => {
  filterStore.loadOptions()
  fetchRows()
})

watch(source, () => {
  page.value = 1
  fetchRows()
})
watch(filterSelected, () => {
  page.value = 1
  fetchRows()
})

const barOption = computed(() => ({
  tooltip: { trigger: 'item', padding: [10, 14], backgroundColor: 'rgba(255,251,247,0.96)', borderColor: 'rgba(201,144,110,0.35)', textStyle: { color: '#2a2e35', fontSize: 12.5 }, extraCssText: 'border-radius:12px;box-shadow:0 12px 32px rgba(60,40,25,.18);', formatter: (x: any) => { const r = rows.value[x.dataIndex]; return r ? `<b>#${x.dataIndex + 1} ${r.user_nickname}</b><br/>增速 <b>${Number(r.likes_per_hour).toFixed(1)}</b> 点赞/小时<br/>${r.prev_liked.toLocaleString()} → ${r.cur_liked.toLocaleString()}` : '' } },
  grid: { left: 138, right: 64, top: 14, bottom: 30 },
  xAxis: {
    type: 'value',
    name: '点赞/小时',
    axisLabel: { color: '#1f232b', fontWeight: 550, textBorderColor: 'rgba(255,255,255,0.95)', textBorderWidth: 1.25 },
    nameTextStyle: { color: '#1f232b', fontWeight: 550, textBorderColor: 'rgba(255,255,255,0.95)', textBorderWidth: 1.25 },
    splitLine: { lineStyle: { color: 'rgba(90,70,55,0.15)' } },
  },
  yAxis: {
    type: 'category',
    inverse: true,
    data: rows.value.map((r, i) => `${i + 1}  ${r.user_nickname}`),
    // 用户名（纵轴类目标签）白色，适配深色玻璃卡
    axisLabel: { color: '#1f232b', fontWeight: 550, textBorderColor: 'rgba(255,255,255,0.95)', textBorderWidth: 1.25 },
  },
  series: [{
    type: 'bar',
    // 每条评论按名次取递进色（榜首陶土最热 → 桃/琥珀/玫瑰/紫/蓝 → 薄荷），
    // 与下方榜单的名次胶囊、徽章同色对应；数值标签用同色深一档保证可读
    data: rows.value.map((r, idx) => ({
      value: r.likes_per_hour,
      itemStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 1, y2: 0,
          colorStops: [
            { offset: 0, color: rankColorLight(idx, rows.value.length) },
            { offset: 1, color: rankColor(idx, rows.value.length) },
          ],
        },
        borderRadius: [0, 7, 7, 0],
      },
      label: { color: rankColorDark(idx, rows.value.length), textBorderColor: 'rgba(255,255,255,0.95)', textBorderWidth: 1.25 },
    })),
    barWidth: 14,
    label: { show: true, position: 'right', fontWeight: 700, formatter: (x: any) => Number(x.value).toFixed(1), textBorderColor: 'rgba(255,255,255,0.95)', textBorderWidth: 1.25 },
    emphasis: { itemStyle: { shadowBlur: 10, shadowColor: 'rgba(120,70,40,0.3)' } },
  }],
}))

// 与后端 /api/rising（source=all，分页）逐字对应：视图排序 + 关联歌单/歌曲取资源名
const risingQuerySql = `SELECT v.*, COALESCE(p.name, s.name) AS resource_name
FROM v_rising_comments v
LEFT JOIN playlist p ON v.thread_id LIKE 'A_PL%%'
     AND p.playlist_id = CAST(SUBSTRING_INDEX(v.thread_id,'_',-1) AS UNSIGNED)
LEFT JOIN song s     ON v.thread_id LIKE 'R_SO%%'
     AND s.song_id = CAST(SUBSTRING_INDEX(v.thread_id,'_',-1) AS UNSIGNED)
ORDER BY v.likes_per_hour DESC LIMIT 20 OFFSET 0;   -- page=1, per_page=20

-- 总数（页数按它计算）：SELECT COUNT(*) AS n FROM v_rising_comments v;
-- source=auto/manual 时额外 JOIN comment_snapshot：
--   ON cs.comment_id = v.comment_id AND cs.valid_from = v.snap_time
--      AND cs.is_current = 1 AND cs.source = 'auto' | 'manual'`

// 与 schema.sql 视图定义逐字一致：拉链表 SCD Type 2 + LAG 窗口算 24h 点赞增速
const risingViewSql = `CREATE OR REPLACE VIEW v_rising_comments AS
WITH pairs AS (
    SELECT comment_id,
           liked_count,
           valid_from,
           LAG(liked_count) OVER w AS prev_liked,
           LAG(valid_from)  OVER w AS prev_from,
           is_current
    FROM comment_snapshot
    WINDOW w AS (PARTITION BY comment_id ORDER BY valid_from)
)
SELECT p.comment_id,
       c.thread_id,
       c.user_nickname,
       c.content,
       p.prev_liked,
       p.liked_count                                       AS cur_liked,
       CAST(p.liked_count AS SIGNED) - CAST(p.prev_liked AS SIGNED)
                                                           AS likes_gained,
       TIMESTAMPDIFF(HOUR, p.prev_from, p.valid_from)      AS hours_span,
       ROUND((CAST(p.liked_count AS SIGNED) - CAST(p.prev_liked AS SIGNED))
             / GREATEST(TIMESTAMPDIFF(HOUR, p.prev_from, p.valid_from), 1), 2)
                                                           AS likes_per_hour,
       p.valid_from                                        AS snap_time
FROM pairs p
JOIN comment c ON c.comment_id = p.comment_id
WHERE p.is_current = 1
  AND p.prev_liked IS NOT NULL
  AND CAST(p.liked_count AS SIGNED) > CAST(p.prev_liked AS SIGNED);

-- 注意：liked_count 为 BIGINT UNSIGNED，必须 CAST 成 SIGNED 再相减，
--       否则"掉赞"（cur < prev）时无符号减法下溢直接报错 1690`
</script>


<style lang="scss" scoped>
/* 评论内容列：限高 + 上下滚动，长评不再撑爆行高（约 4 行） */
.content-clamp {
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
  word-break: break-word;
  line-height: 1.55;
  font-size: 13.5px;
}
.resource-name { font-size: 13px; font-weight: 500; }
.speed-unit { margin-left: 2px; font-size: 11px; font-weight: 500; opacity: 0.65; }
</style>
<style scoped>
/* 名次胶囊：底色/字色按排名递进（与柱状图同色），行内 style 注入 */
.rank-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 24px;
  height: 24px;
  padding: 0 7px;
  border-radius: 8px;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
</style>
