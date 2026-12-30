<template>
  <div class="dashboard-page">
    <h1 class="page-title">
      回复树 <small>自引用外键 · WITH RECURSIVE</small>
    </h1>
    <!-- 热门讨论 -->
    <Widget
      title="<h5>引发讨论最多的评论</h5>"
      custom-header
    >
      <div class="d-flex align-items-center gap-2 mb-2">
        <BFormInput
          v-model="hotSearch"
          size="sm"
          placeholder="搜索用户名…"
          style="max-width: 280px" aria-label="搜索用户名"
        />
        <button
          v-if="hotSearch"
          type="button"
          class="btn btn-sm btn-outline-secondary"
          @click="hotSearch = ''"
        >
          清除
        </button>
        <small v-if="hotSearch" class="text-muted">找到 {{ hotTotal }} 条</small>
      </div>
      <div class="table-responsive">
        <table class="table table-sm mb-0 hot-table">
          <colgroup><col style="width: 56px"><col style="width: 190px"><col><col style="width: 84px"></colgroup>
          <thead>
            <tr class="text-muted">
              <th>序号</th>
              <th>歌单/歌曲归属</th>
              <th>评论</th>
              <th class="num">回复数</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, idx) in replyHot"
              :key="row.comment_id"
              class="hot-row"
              :class="{ 'is-selected': row.comment_id === selectedRoot }"
              @click="selectedRoot = row.comment_id"
            >
              <td>
                <span
                  class="rank-pill fw-semi-bold"
                  :style="{ backgroundColor: rankColorLight(idx, replyHot.length, 0.72), color: rankColorDark(idx, replyHot.length) }"
                >{{ (hotPage - 1) * HOT_PER_PAGE + idx + 1 }}</span>
              </td>
              <td class="text-nowrap">
                <span
                  class="d-inline-block me-1 align-middle"
                  :style="{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: threadColor(row.thread_id) }"
                />
                <span class="resource-name">{{ row.resource_name || row.thread_id }}</span>
              </td>
              <td>
                <span class="fw-semi-bold">{{ row.user_nickname }}：</span>
                <span class="preview">{{ row.content_preview }}</span>
              </td>
              <td class="num">
                <BBadge class="reply-badge" :style="{ backgroundColor: rankColorLight(idx, replyHot.length, 0.78), color: rankColorDark(idx, replyHot.length) }">{{ row.reply_total }}</BBadge>
              </td>
            </tr>
            <tr v-if="!replyHot.length">
              <td colspan="4">
                <div class="empty-state">
                  <i class="la la-comments empty-icon" />
                  没有找到这个用户，换个昵称试试
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-if="totalPages > 1" class="d-flex align-items-center justify-content-between gap-2 mt-2 mb-0">
        <BPagination
          v-model="hotPage"
          :total-rows="hotTotal"
          :per-page="HOT_PER_PAGE"
          size="sm"
          class="mb-0"
        />
        <div class="d-flex align-items-center gap-1 small text-muted text-nowrap">
          <span>共 {{ hotTotal }} 条 / {{ totalPages }} 页</span>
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
    </Widget>

    <!-- 树图 -->
    <Widget
      
      title="<h5>楼中楼完整回复树</h5>"
      custom-header
    >
      <div class="d-flex align-items-center gap-3 mb-2">
        <span class="small fw-semi-bold text-nowrap">楼主</span>
        <BFormSelect
          v-model="selectedRoot"
          size="sm"
          class="flex-grow-1"
          style="min-width: 0; max-width: 560px"
          :options="rootOptions"
        />
        <span class="meta-chip">深度 {{ maxDepth }}</span><span class="meta-chip">节点 {{ nodeCount }}</span>
      </div>
      <BAlert
        v-if="nodeCount <= 1"
        :model-value="true"
        variant="warning"
        class="small py-2 mb-2"
      >
        <small>该根评论暂无回复链，重新采集后会自动展开。</small>
      </BAlert>
      <VChart
        :option="treeOption"
        autoresize
        :style="{ height: treeHeight }"
      />
      <div class="d-flex align-items-center justify-content-between flex-wrap gap-2 mt-1">
        <small class="text-muted">滚轮缩放 · 拖拽平移 · 点击节点折叠/展开</small>
        <span class="depth-legend">
          <span v-for="(c, i) in DEPTH_COLORS" :key="i"><i :style="{ background: c }" />{{ ['楼主', '一级', '二级', '三级', '四级+'][i] }}</span>
        </span>
      </div>
      <SqlSnippet
        class="mt-3"
        :sql="treeQuerySql"
        op="WITH RECURSIVE"
        label="递归查询 —— 楼中楼回复链展开（/api/reply-tree）"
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
import { musicApi, type ReplyNode } from '@/api/music'
import { useResourceFilterStore } from '@/store/resourceFilter'
import { storeToRefs } from 'pinia'
import { rankColorDark, rankColorLight } from './rankColors'

setupEcharts()

const filterStore = useResourceFilterStore()
const { selected: filterSelected } = storeToRefs(filterStore)

const EMPTY_NODE: ReplyNode = {
  comment_id: 0, user_nickname: '—', content: '暂无数据', liked_count: 0, depth: 0, children: [],
}

interface ReplyHotRow {
  comment_id: number
  thread_id: string
  user_nickname: string
  content_preview: string
  /** 长预览（去换行、最多 120 字），供楼中楼下拉显示完整评论 */
  content_full?: string
  reply_total: number
  liked_count?: number
  resource_name?: string
}

const tree = ref<ReplyNode>(EMPTY_NODE)
const replyHot = ref<ReplyHotRow[]>([])
const hotTotal = ref(0)
const hotPage = ref(1)
const hotSearch = ref('')
const selectedRoot = ref<number>(0)

const HOT_PER_PAGE = 10

// 讨论榜分页 + 用户名搜索（异步刷新）
async function fetchReplyHot(page = 1) {
  const res = await musicApi.replyHot(filterSelected.value, page, HOT_PER_PAGE, hotSearch.value)
  replyHot.value = res.rows
  hotTotal.value = res.total
}

// 楼中楼与讨论榜翻页同步：当前根评论不在本页时，切到本页第一条
function syncRootToPage() {
  if (replyHot.value.length && !replyHot.value.some((r) => r.comment_id === selectedRoot.value)) {
    selectedRoot.value = replyHot.value[0].comment_id
  }
}

watch(hotPage, async (p) => {
  await fetchReplyHot(p)
  syncRootToPage()
})

// 用户名搜索：350ms 防抖后回到第 1 页刷新
let searchTimer: ReturnType<typeof setTimeout> | undefined
watch(hotSearch, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => {
    if (hotPage.value === 1) {
      fetchReplyHot(1).then(syncRootToPage)
    } else {
      hotPage.value = 1  // watch(hotPage) 会触发新页请求
    }
  }, 350)
})

onMounted(() => {
  filterStore.loadOptions()
})

// 全局资源筛选变化：回到第 1 页并同步根评论
watch(filterSelected, () => {
  if (hotPage.value === 1) {
    fetchReplyHot(1).then(syncRootToPage)
  } else {
    hotPage.value = 1
  }
})

// 根评论下拉：跟随讨论榜当前页；用长预览字段显示完整评论，换行压成空格防撑宽
const rootOptions = computed(() =>
  replyHot.value.map((r) => ({
    value: r.comment_id,
    label: `${r.user_nickname}：${(r.content_full || r.content_preview).replace(/[\r\n]+/g, ' ')}`,
  })),
)

// 页码跳转
const jumpPage = ref('1')
const totalPages = computed(() => Math.max(1, Math.ceil(hotTotal.value / HOT_PER_PAGE)))
watch(hotPage, (p) => {
  jumpPage.value = String(p)
})
function doJump() {
  const n = Math.min(totalPages.value, Math.max(1, parseInt(jumpPage.value, 10) || 1))
  jumpPage.value = String(n)
  if (n === hotPage.value) {
    fetchReplyHot(n).then(syncRootToPage)  // 同页重按也能强制刷新
  } else {
    hotPage.value = n
  }
}

// 歌单归属配色：按 thread_id 稳定取色，区分不同歌单/歌曲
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

function maxDepthOf(n: ReplyNode): number {
  return n.children.length ? 1 + Math.max(...n.children.map(maxDepthOf)) : 0
}
function countNodes(n: ReplyNode): number {
  return 1 + n.children.reduce((s, c) => s + countNodes(c), 0)
}

const maxDepth = computed(() => maxDepthOf(tree.value))
const treeHeight = computed(() => `${Math.min(620, Math.max(440, 380 + maxDepth.value * 70))}px`)
const nodeCount = computed(() => countNodes(tree.value))

// 各层级节点配色：楼主蓝 / 一级回复绿 / 二级橙 / 三级紫 / 四级及以上红
const DEPTH_COLORS = ['#d96f4e', '#e88a68', '#e8a94e', '#d194ae', '#a58fd0']

function toEchartsNode(n: ReplyNode): Record<string, unknown> {
  return {
    name: n.user_nickname,
    value: n.content,
    depth: n.depth,
    liked: n.liked_count,
    symbolSize: n.depth === 0 ? 20 : Math.min(17, Math.max(11, 9 + Math.log10((n.liked_count || 0) + 10) * 2.2)),
    itemStyle: { color: DEPTH_COLORS[Math.min(n.depth, DEPTH_COLORS.length - 1)], borderColor: 'rgba(255,255,255,0.9)', borderWidth: 1.5, shadowBlur: 6, shadowColor: 'rgba(90,50,30,0.25)' },
    label: { formatter: `{a|${n.user_nickname}}\n{b|${n.content.slice(0, 18)}${n.content.length > 18 ? '…' : ''}}`, rich: { a: { fontWeight: 600, fontSize: 13, color: '#23272f', lineHeight: 20, textBorderColor: 'rgba(255,252,248,0.8)', textBorderWidth: 1.5 }, b: { fontSize: 11, color: '#2c313a', lineHeight: 16, textBorderColor: 'rgba(255,252,248,0.75)', textBorderWidth: 1.5 } } },
    children: n.children.map(toEchartsNode),
  }
}

// tooltip 内容转义：防 XSS + 换行转 <br>
function escHtml(s: string): string {
  return String(s ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
    .replace(/\r?\n/g, '<br/>')
}

const treeOption = computed(() => ({
  tooltip: {
    trigger: 'item',
    enterable: true,               // 允许鼠标进入弹窗，滚轮可滚动长内容
    confine: true,
    backgroundColor: 'rgba(43, 33, 28, 0.93)',
    borderColor: 'rgba(255,217,198,0.28)',
    borderWidth: 1,
    padding: [10, 14],
    textStyle: { color: '#2a2e35' },
    extraCssText: 'white-space: normal; word-break: break-word; border-radius: 12px; box-shadow: 0 12px 32px rgba(60,40,25,.28); backdrop-filter: blur(12px);',
    // 排版：用户名置顶（层级色）→ 评论内容框（定宽、超限滚动、未超自适应）→ 点赞/层数置底
    formatter: (p: any) => {
      const color = DEPTH_COLORS[Math.min(p.data.depth, DEPTH_COLORS.length - 1)]
      return (
        `<div style="width: 260px;">`
        + `<div style="font-weight: 700; font-size: 14px; color: ${color}; margin-bottom: 6px;">${escHtml(p.data.name)}</div>`
        + `<div style="background: rgba(255,255,255,.08); border-radius: 8px; padding: 8px 10px; max-height: 120px; overflow-y: auto; font-size: 12.5px; line-height: 1.65; color: #f3e7da;">${escHtml(p.data.value)}</div>`
        + `<div style="margin-top: 6px; font-size: 11px; color: #cbb8a8;">♥ ${Number(p.data.liked).toLocaleString()} · 第 ${p.data.depth} 层</div>`
        + `</div>`
      )
    },
  },
  series: [{
    type: 'tree',
    data: [toEchartsNode(tree.value)],
    // 纵向布局：父节点在上，子节点横向平铺在下方
    orient: 'TB',
    left: '10%',
    right: '10%',
    top: '12%',
    bottom: '16%',
    symbol: 'circle',
    symbolSize: 14,
    roam: true,          // 滚轮缩放 + 拖拽平移，看清多层级内容
    expandAndCollapse: true,
    initialTreeDepth: 3,
    lineStyle: { width: 1.5, curveness: 0.25, color: 'rgba(163,74,36,0.38)' },
    emphasis: { focus: 'ancestor', itemStyle: { borderColor: '#25c6da', borderWidth: 3 }, lineStyle: { width: 2.5, color: 'rgba(217,111,78,0.75)' } },
    label: { position: 'top', distance: 12, color: '#23272f', textBorderColor: 'rgba(255,252,248,0.8)', textBorderWidth: 1.5 },
    leaves: { label: { position: 'bottom', distance: 12, color: '#23272f', textBorderColor: 'rgba(255,252,248,0.8)', textBorderWidth: 1.5 } },
  }],
}))

onMounted(async () => {
  await fetchReplyHot(1)
  if (replyHot.value.length) {
    selectedRoot.value = replyHot.value[0].comment_id
    tree.value = await musicApi.replyTree(selectedRoot.value)
  }
})

watch(selectedRoot, async (id) => {
  if (id) {
    tree.value = await musicApi.replyTree(id)
  }
})

// 与后端 /api/reply-tree/<comment_id> 逐字对应：自引用外键 + 递归 CTE 展开完整回复链，
// 前后两遍查询分别取展示字段与 reply_to_id 父指针（后端按行序挂树）
const treeQuerySql = `-- 第一遍：取展示字段（昵称/内容/点赞/层级）
WITH RECURSIVE reply_cte AS (
    SELECT comment_id, user_nickname, content, liked_count,
           0 AS depth, comment_id AS root_id
    FROM comment WHERE comment_id = 3590252817
    UNION ALL
    SELECT c.comment_id, c.user_nickname, c.content, c.liked_count,
           r.depth + 1, r.root_id
    FROM comment c JOIN reply_cte r ON c.reply_to_id = r.comment_id
)
SELECT * FROM reply_cte ORDER BY depth, liked_count DESC;

-- 第二遍：取父指针 reply_to_id，用于在前端挂树
WITH RECURSIVE reply_cte AS (
    SELECT comment_id, reply_to_id, 0 AS depth FROM comment WHERE comment_id = 3590252817
    UNION ALL
    SELECT c.comment_id, c.reply_to_id, r.depth + 1
    FROM comment c JOIN reply_cte r ON c.reply_to_id = r.comment_id
)
SELECT comment_id, reply_to_id, depth FROM reply_cte;`
</script>

<style scoped>
/* 讨论榜名次胶囊：与热评榜同一套排名递进色，行内 style 注入 */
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
.hot-table { table-layout: fixed; }
.hot-row { cursor: pointer; }
.hot-row.is-selected { background: rgba(232, 138, 104, calc(0.1 + var(--halo, 0) * 0.1)); box-shadow: inset 3px 0 0 #d96f4e; }
.resource-name { font-size: 13px; font-weight: 500; }
.preview { font-size: 13px; color: rgba(26, 29, 34, 0.78); }
.reply-badge { min-width: 30px; }
.meta-chip { font-size: 12px; font-weight: 550; padding: 4px 10px; border-radius: 999px; background: rgba(255,251,247,calc(0.3 + var(--halo,0)*0.45)); border: 1px solid rgba(120,90,70,0.25); white-space: nowrap; }
.depth-legend { display: inline-flex; gap: 12px; font-size: 11.5px; color: var(--card-ink-dim, #555); }
.depth-legend i { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 4px; box-shadow: 0 0 0 1.5px rgba(255,255,255,0.75); }
</style>
