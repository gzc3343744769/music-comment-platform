<template>
  <div class="dashboard-page">
    <h1 class="page-title">
      回复树 <small>自引用外键 · WITH RECURSIVE</small>
    </h1>
    <!-- 热门讨论 -->
    <Widget
      title="<h5>引发讨论 <span class='fw-semi-bold'>最多的评论</span></h5>"
      custom-header
      close
    >
      <div class="d-flex align-items-center gap-2 mb-2">
        <BFormInput
          v-model="hotSearch"
          size="sm"
          placeholder="搜索用户名…"
          style="max-width: 240px"
        />
        <i
          v-if="hotSearch"
          class="la la-remove text-muted"
          style="cursor: pointer"
          @click="hotSearch = ''"
        />
      </div>
      <div class="table-responsive">
        <table class="table table-sm mb-0">
          <thead>
            <tr class="text-muted">
              <th>序号</th>
              <th>歌单/歌曲归属</th>
              <th>评论</th>
              <th>回复数</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(row, idx) in replyHot"
              :key="row.comment_id"
              :style="{ backgroundColor: threadColor(row.thread_id) + '1f' }"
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
                <span class="text-muted small">{{ row.resource_name || row.thread_id }}</span>
              </td>
              <td style="max-width: 200px">
                <span class="fw-semi-bold">{{ row.user_nickname }}：</span>
                <span class="text-muted small">{{ row.content_preview }}</span>
              </td>
              <td>
                <BBadge :style="{ backgroundColor: rankColorLight(idx, replyHot.length, 0.78), color: rankColorDark(idx, replyHot.length) }">{{ row.reply_total }}</BBadge>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="d-flex align-items-center justify-content-between gap-2 mt-2 mb-0">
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
            style="width: 64px"
            class="text-center"
            @keyup.enter="doJump"
          />
          <span>页，回车跳转</span>
        </div>
      </div>
    </Widget>

    <!-- 树图 -->
    <Widget
      class="mt-xlg"
      title="<h5>楼中楼 <span class='fw-semi-bold'>完整回复树</span></h5>"
      custom-header
      close
    >
      <div class="d-flex align-items-center gap-3 mb-2">
        <span class="text-muted small text-nowrap">楼主：</span>
        <BFormSelect
          v-model="selectedRoot"
          size="sm"
          class="flex-grow-1"
          style="min-width: 0"
          :options="rootOptions"
        />
        <span class="text-muted small text-nowrap">depth = {{ maxDepth }}，节点 {{ nodeCount }} 个（递归保险丝 depth&lt;20 防环）</span>
      </div>
      <BAlert
        v-if="nodeCount <= 1"
        :model-value="true"
        variant="warning"
        class="small py-2 mb-2"
      >
        <small>
          该根评论暂无回复链。采集端已接入官方评论时间线通道
          （beReplied 指向即时父评论，可还原"回复-回复"的孙子链），
          重新执行一次采集后，此树会自动展开完整回复链。
        </small>
      </BAlert>
      <VChart
        :option="treeOption"
        autoresize
        style="height: 560px"
      />
      <SqlSnippet
        class="m-3 mb-2"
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
  fetchReplyHot(1)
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
const nodeCount = computed(() => countNodes(tree.value))

// 各层级节点配色：楼主蓝 / 一级回复绿 / 二级橙 / 三级紫 / 四级及以上红
const DEPTH_COLORS = ['#e88a68', '#25c6da', '#e8b04e', '#b08fc4', '#7fc8a9']

function toEchartsNode(n: ReplyNode): Record<string, unknown> {
  return {
    name: n.user_nickname,
    value: n.content,
    depth: n.depth,
    liked: n.liked_count,
    itemStyle: { color: DEPTH_COLORS[Math.min(n.depth, DEPTH_COLORS.length - 1)], borderColor: '#fff', borderWidth: 2, shadowBlur: 8, shadowColor: 'rgba(120,70,40,0.35)' },
    label: { formatter: `{a|${n.user_nickname}}\n{b|${n.content.slice(0, 14)}${n.content.length > 14 ? '…' : ''}}`, rich: { a: { fontWeight: 'bold', fontSize: 12, color: '#23272f', lineHeight: 20, textBorderColor: 'rgba(255,255,255,0.92)', textBorderWidth: 3 }, b: { fontSize: 10, color: '#3d434e', lineHeight: 16, textBorderColor: 'rgba(255,255,255,0.92)', textBorderWidth: 3 } } },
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
    backgroundColor: 'rgba(24, 28, 52, 0.96)',   // 适配页面深色主题
    borderColor: '#e88a68',
    borderWidth: 1,
    padding: [10, 14],
    textStyle: { color: '#2a2e35' },
    extraCssText: 'white-space: normal; word-break: break-word; box-shadow: 0 4px 16px rgba(0,0,0,.4);',
    // 排版：用户名置顶（层级色）→ 评论内容框（定宽、超限滚动、未超自适应）→ 点赞/层数置底
    formatter: (p: any) => {
      const color = DEPTH_COLORS[Math.min(p.data.depth, DEPTH_COLORS.length - 1)]
      return (
        `<div style="width: 300px;">`
        + `<div style="font-weight: 700; font-size: 14px; color: ${color}; margin-bottom: 6px;">${escHtml(p.data.name)}</div>`
        + `<div style="background: rgba(255,255,255,.07); border-radius: 6px; padding: 8px 10px; max-height: 120px; overflow-y: auto; font-size: 12px; line-height: 1.6; color: #dfe3f2;">${escHtml(p.data.value)}</div>`
        + `<div style="margin-top: 6px; font-size: 11px; color: #8a93ab;">赞 ${p.data.liked} · 第 ${p.data.depth} 层</div>`
        + `</div>`
      )
    },
  },
  series: [{
    type: 'tree',
    data: [toEchartsNode(tree.value)],
    // 纵向布局：父节点在上，子节点横向平铺在下方
    orient: 'TB',
    left: '4%',
    right: '4%',
    top: '10%',
    bottom: '14%',
    symbol: 'circle',
    symbolSize: 14,
    roam: true,          // 滚轮缩放 + 拖拽平移，看清多层级内容
    expandAndCollapse: true,
    initialTreeDepth: 3,
    lineStyle: { width: 2, curveness: 0.4, color: 'rgba(163,74,36,0.45)' },
    label: { position: 'top', distance: 10, color: '#23272f', textBorderColor: 'rgba(255,255,255,0.92)', textBorderWidth: 3 },
    leaves: { label: { position: 'bottom', distance: 10, color: '#23272f', textBorderColor: 'rgba(255,255,255,0.92)', textBorderWidth: 3 } },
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
  min-width: 26px;
  height: 26px;
  padding: 0 7px;
  border-radius: 999px;
  font-variant-numeric: tabular-nums;
}
</style>
