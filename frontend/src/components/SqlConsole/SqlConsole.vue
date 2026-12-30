<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { sqlLogApi, type SqlLogEntry, type SqlLogStats } from '@/api/sqlLog'
import { useSqlConsole } from '@/composables/useSqlConsole'

/**
 * SQL 运行日志控制台（自由浮动窗口）
 * 视觉对齐 WorkBuddy「运行日志」终端；交互上窗口可任意拖动、八向缩放、最大化、复位，
 * 位置与尺寸记忆在 localStorage，刷新后保持原位。
 * 实时通道优先 SSE（/api/db-logs/stream），断线自动降级为 1s 轮询。
 */

const { open, liveTotal, qps, connected, toggle } = useSqlConsole()

const MAX_ROWS = 400
const entries = ref<SqlLogEntry[]>([])
const stats = ref<SqlLogStats | null>(null)
const lastId = ref(0)
const paused = ref(false)
const autoScroll = ref(true)
const levelFilter = ref<'' | 'INFO' | 'WARN' | 'ERROR'>('')
const opFilter = ref('')
const keyword = ref('')
const status = ref<'connecting' | 'live' | 'polling' | 'offline'>('connecting')
const bodyRef = ref<HTMLElement | null>(null)

const OP_ORDER = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'EXPLAIN', 'DDL']

const statusText = computed(() => ({
  connecting: '连接中',
  live: '实时 · 已连接',
  polling: '轮询 1s',
  offline: '离线',
}[status.value]))

const opOptions = computed(() => {
  const byOp = stats.value?.by_op ?? {}
  const seen = new Set(entries.value.map((item) => item.op))
  return OP_ORDER.filter((op) => seen.has(op) || byOp[op]).map((op) => ({ op, count: byOp[op] ?? 0 }))
})

const filtered = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return entries.value.filter((item) => {
    if (levelFilter.value && item.level !== levelFilter.value) return false
    if (opFilter.value && item.op !== opFilter.value) return false
    if (kw) {
      const hay = `${item.sql} ${item.table} ${item.api}`.toLowerCase()
      if (!hay.includes(kw)) return false
    }
    return true
  })
})

const lastPreview = computed(() => {
  const last = entries.value[entries.value.length - 1]
  return last ? `${last.time}  ${last.op}  ${last.sql}` : '等待数据库操作…'
})

const errorCount = computed(() => entries.value.filter((item) => item.level === 'ERROR').length)

// SQL 语法高亮：先转义再套色，避免用户输入里的尖括号被当成 HTML
const SQL_KEYWORDS = /\b(SELECT|FROM|WHERE|GROUP BY|ORDER BY|LIMIT|OFFSET|INSERT INTO|INSERT IGNORE|UPDATE|DELETE|REPLACE INTO|LEFT JOIN|INNER JOIN|RIGHT JOIN|JOIN|ON|AND|OR|AS|VALUES|SET|CASE|WHEN|THEN|ELSE|END|DESC|ASC|UNION ALL|UNION|WITH RECURSIVE|EXPLAIN|CREATE|VIEW|PROCEDURE|EVENT|TRIGGER|DISTINCT|NULL|IS NOT|IS|NOT IN|IN|LIKE|BETWEEN|HAVING)\b/gi
const SQL_FUNCS = /\b(COUNT|SUM|AVG|MAX|MIN|ROUND|COALESCE|IFNULL|DATE_FORMAT|NOW|CURDATE|LAG|ROW_NUMBER|RANK|DENSE_RANK|LENGTH|CHAR_LENGTH|CAST|CONVERT|SUBSTRING|GROUP_CONCAT)\s*(?=\()/gi

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

function highlightSql(sql: string): string {
  return escapeHtml(sql)
    .replace(SQL_KEYWORDS, '<span class="kw">$1</span>')
    .replace(SQL_FUNCS, '<span class="fn">$1</span>')
}

// 单条复制：答辩截图 / 课后整理时直接把这行 SQL + 耗时贴进报告
const copiedId = ref<number | null>(null)
let copiedTimer: number | undefined

async function copyRow(item: SqlLogEntry) {
  const text = `[${item.time}] ${item.level} ${item.op} ${item.table} → ${item.rows} 行 / ${item.elapsed} ms / ${item.method} ${item.api}\n${item.sql}`
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    // 非安全上下文兜底
    const ta = document.createElement('textarea')
    ta.value = text
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    document.body.removeChild(ta)
  }
  copiedId.value = item.id
  if (copiedTimer !== undefined) window.clearTimeout(copiedTimer)
  copiedTimer = window.setTimeout(() => { copiedId.value = null }, 1200)
}

function rowMeta(item: SqlLogEntry): string {
  const rows = item.op === 'INSERT' || item.op === 'UPDATE' || item.op === 'DELETE'
    ? `影响 ${item.rows} 行`
    : `${item.rows} 行返回`
  const parts = [rows, `${item.elapsed} ms`, `${item.method} ${item.api}`]
  if (item.conn) parts.push(`conn ${item.conn}`)
  return parts.join(' · ')
}

// ---------------- 面板数据 ----------------
function append(list: SqlLogEntry[]) {
  if (!list.length) return
  let added = false
  for (const item of list) {
    if (item.id <= lastId.value) continue
    entries.value.push(item)
    lastId.value = item.id
    added = true
  }
  if (!added) return
  liveTotal.value = Math.max(liveTotal.value, lastId.value)
  if (entries.value.length > MAX_ROWS) entries.value.splice(0, entries.value.length - MAX_ROWS)
  if (autoScroll.value) scrollToBottom()
}

function scrollToBottom() {
  nextTick(() => {
    const el = bodyRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function onScroll() {
  const el = bodyRef.value
  if (!el) return
  autoScroll.value = el.scrollHeight - el.scrollTop - el.clientHeight < 24
}

async function loadBacklog() {
  try {
    const page = await sqlLogApi.page(150)
    entries.value = []
    lastId.value = 0
    append(page.entries ?? [])
    stats.value = page.stats
    liveTotal.value = page.stats?.total ?? 0
  } catch {
    /* 后端未启动：保持空面板 */
  }
}

// ---------------- 实时通道：SSE 优先，轮询兜底 ----------------
let source: EventSource | null = null
let pollTimer: number | undefined
let statsTimer: number | undefined
let retry = 0
let disposed = false

function stopPolling() {
  if (pollTimer !== undefined) {
    window.clearInterval(pollTimer)
    pollTimer = undefined
  }
}

async function pullOnce() {
  try {
    const page = await sqlLogApi.page(120, lastId.value)
    append(page.entries ?? [])
    stats.value = page.stats
    liveTotal.value = page.stats?.total ?? 0
    connected.value = true
    if (status.value !== 'live') status.value = 'polling'
  } catch {
    status.value = 'offline'
    connected.value = false
  }
}

function startPolling() {
  if (pollTimer !== undefined || disposed) return
  status.value = 'polling'
  void pullOnce()
  pollTimer = window.setInterval(() => {
    if (!paused.value) void pullOnce()
  }, 1000)
}

function connect() {
  if (disposed) return
  if (typeof EventSource === 'undefined') {
    startPolling()
    return
  }
  try {
    source = new EventSource('/api/db-logs/stream')
  } catch {
    startPolling()
    return
  }
  status.value = 'connecting'
  source.onopen = () => {
    retry = 0
    connected.value = true
    status.value = 'live'
    stopPolling()
  }
  source.onmessage = (event) => {
    if (paused.value) return
    try {
      append([JSON.parse(event.data) as SqlLogEntry])
    } catch {
      /* 忽略心跳等非 JSON 帧 */
    }
  }
  source.onerror = () => {
    source?.close()
    source = null
    connected.value = false
    if (retry < 2 && !disposed) {
      retry += 1
      status.value = 'connecting'
      window.setTimeout(connect, 1200 * retry)
    } else {
      startPolling()
    }
  }
}

async function refreshStats() {
  try {
    const data = await sqlLogApi.stats()
    stats.value = data
    liveTotal.value = data.total
    qps.value = data.qps
  } catch {
    /* ignore */
  }
}

// ---------------- 交互 ----------------
function togglePause() {
  paused.value = !paused.value
  if (!paused.value) void pullOnce()
}

async function clearAll() {
  entries.value = []
  lastId.value = 0
  await sqlLogApi.clear().catch(() => undefined)
  if (stats.value) stats.value = { ...stats.value, total: 0 }
}

function onKeydown(event: KeyboardEvent) {
  if (event.ctrlKey && (event.key === '`' || event.code === 'Backquote')) {
    event.preventDefault()
    toggle()
  }
}

watch(open, (value) => {
  if (value) {
    scrollToBottom()
    void refreshStats()
  }
})

// ---------------- 窗口几何：拖动 / 缩放 / 最大化 ----------------
interface Geom { x: number; y: number; w: number; h: number }
type Dir = 'n' | 's' | 'e' | 'w' | 'ne' | 'nw' | 'se' | 'sw'

const MIN_W = 420
const MIN_H = 200
const EDGE = 12
const GEOM_KEY = 'sql-console-geom-v2'

const geom = ref<Geom>({ x: 0, y: 0, w: 760, h: 420 })
const maximized = ref(false)
const dragging = ref(false)
const resizing = ref(false)
let restoreGeom: Geom | null = null

function defaultGeom(): Geom {
  const vw = window.innerWidth
  const vh = window.innerHeight
  const w = Math.max(MIN_W, Math.min(880, vw - 80))
  const h = Math.max(MIN_H, Math.min(480, vh - 180))
  return {
    w,
    h,
    x: Math.max(EDGE, vw - w - 28),
    y: Math.max(EDGE, vh - h - 24),
  }
}

function clampGeom(g: Geom): Geom {
  const w = Math.min(Math.max(g.w, MIN_W), Math.max(MIN_W, window.innerWidth - EDGE * 2))
  const h = Math.min(Math.max(g.h, MIN_H), Math.max(MIN_H, window.innerHeight - EDGE * 2))
  return {
    w,
    h,
    x: Math.min(Math.max(g.x, EDGE), Math.max(EDGE, window.innerWidth - w - EDGE)),
    y: Math.min(Math.max(g.y, EDGE), Math.max(EDGE, window.innerHeight - h - EDGE)),
  }
}

/** 靠近视口边缘时磁吸，拖动收尾更“跟手” */
function snap(v: number, min: number, max: number): number {
  if (Math.abs(v - min) <= 10) return min
  if (Math.abs(v - max) <= 10) return max
  return v
}

function applyGeom(next: Geom) {
  geom.value = clampGeom(next)
}

let dragStart: { px: number; py: number; x: number; y: number } | null = null

function onHeaderPointerDown(event: PointerEvent) {
  if ((event.target as HTMLElement).closest('button, input, .console-file')) return
  if (maximized.value) return
  dragStart = { px: event.clientX, py: event.clientY, x: geom.value.x, y: geom.value.y }
  dragging.value = true
  document.body.classList.add('is-console-interacting')
  window.addEventListener('pointermove', onDragMove)
  window.addEventListener('pointerup', onDragEnd, { once: true })
  event.preventDefault()
}

function onDragMove(event: PointerEvent) {
  if (!dragStart) return
  const g = geom.value
  const nx = snap(dragStart.x + (event.clientX - dragStart.px), EDGE, window.innerWidth - g.w - EDGE)
  const ny = snap(dragStart.y + (event.clientY - dragStart.py), EDGE, window.innerHeight - g.h - EDGE)
  geom.value = { ...g, x: Math.max(EDGE, nx), y: Math.max(EDGE, ny) }
}

function onDragEnd() {
  dragStart = null
  dragging.value = false
  document.body.classList.remove('is-console-interacting')
  window.removeEventListener('pointermove', onDragMove)
}

let resizeStart: { dir: Dir; px: number; py: number; g: Geom } | null = null

function onResizePointerDown(dir: Dir, event: PointerEvent) {
  if (maximized.value) return
  resizeStart = { dir, px: event.clientX, py: event.clientY, g: { ...geom.value } }
  resizing.value = true
  document.body.classList.add('is-console-interacting')
  window.addEventListener('pointermove', onResizeMove)
  window.addEventListener('pointerup', onResizeEnd, { once: true })
  event.preventDefault()
  event.stopPropagation()
}

function onResizeMove(event: PointerEvent) {
  if (!resizeStart) return
  const { dir, px, py, g } = resizeStart
  const dx = event.clientX - px
  const dy = event.clientY - py
  let { x, y, w, h } = g

  if (dir.includes('e')) w = g.w + dx
  if (dir.includes('s')) h = g.h + dy
  if (dir.includes('w')) {
    w = g.w - dx
    x = g.x + dx
  }
  if (dir.includes('n')) {
    h = g.h - dy
    y = g.y + dy
  }

  // 触底最小尺寸时同步修正位移，避免窗口“漂”
  if (w < MIN_W) {
    if (dir.includes('w')) x = g.x + (g.w - MIN_W)
    w = MIN_W
  }
  if (h < MIN_H) {
    if (dir.includes('n')) y = g.y + (g.h - MIN_H)
    h = MIN_H
  }
  if (x < EDGE) {
    w += x - EDGE
    x = EDGE
  }
  if (y < EDGE) {
    h += y - EDGE
    y = EDGE
  }
  if (x + w > window.innerWidth - EDGE) w = window.innerWidth - EDGE - x
  if (y + h > window.innerHeight - EDGE) h = window.innerHeight - EDGE - y

  geom.value = { x, y, w: Math.max(MIN_W, w), h: Math.max(MIN_H, h) }
}

function onResizeEnd() {
  resizeStart = null
  resizing.value = false
  document.body.classList.remove('is-console-interacting')
  window.removeEventListener('pointermove', onResizeMove)
}

function toggleMaximize() {
  if (!open.value) open.value = true
  if (maximized.value) {
    maximized.value = false
    if (restoreGeom) applyGeom(restoreGeom)
    return
  }
  restoreGeom = { ...geom.value }
  maximized.value = true
  applyGeom({ x: EDGE, y: EDGE, w: window.innerWidth - EDGE * 2, h: window.innerHeight - EDGE * 2 })
}

function resetGeom() {
  maximized.value = false
  restoreGeom = null
  applyGeom(defaultGeom())
}

function onWindowResize() {
  if (maximized.value) {
    applyGeom({ x: EDGE, y: EDGE, w: window.innerWidth - EDGE * 2, h: window.innerHeight - EDGE * 2 })
  } else {
    applyGeom({ ...geom.value })
  }
}

function loadGeom() {
  try {
    const raw = localStorage.getItem(GEOM_KEY)
    if (raw) {
      const saved = JSON.parse(raw) as Geom
      if ([saved.x, saved.y, saved.w, saved.h].every((n) => Number.isFinite(n))) {
        applyGeom(saved)
        return
      }
    }
  } catch {
    /* 忽略脏数据 */
  }
  applyGeom(defaultGeom())
}

function saveGeom() {
  try {
    localStorage.setItem(GEOM_KEY, JSON.stringify(geom.value))
  } catch {
    /* 忽略隐私模式写入失败 */
  }
}

watch(geom, saveGeom, { deep: true })
watch(maximized, saveGeom)

const winStyle = computed(() => {
  const g = geom.value
  return {
    left: `${g.x}px`,
    top: `${g.y}px`,
    width: `${g.w}px`,
    height: `${g.h}px`,
  }
})

const sizeLabel = computed(() => `${Math.round(geom.value.w)} × ${Math.round(geom.value.h)}`)

const RESIZE_DIRS: Dir[] = ['n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw']

onMounted(() => {
  loadGeom()
  void loadBacklog()
  connect()
  statsTimer = window.setInterval(() => {
    if (open.value) void refreshStats()
  }, 5000)
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('resize', onWindowResize)
})

onBeforeUnmount(() => {
  disposed = true
  source?.close()
  stopPolling()
  if (statsTimer !== undefined) window.clearInterval(statsTimer)
  if (copiedTimer !== undefined) window.clearTimeout(copiedTimer)
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', onWindowResize)
})
</script>

<template>
  <section
    v-show="open"
    class="sql-console"
    :class="{ 'is-dragging': dragging, 'is-resizing': resizing, 'is-max': maximized }"
    :style="winStyle"
    aria-label="SQL 日志（课程设计增删改查实时监控，可拖动窗口）"
  >
    <header
      class="console-bar"
      @pointerdown="onHeaderPointerDown"
      @dblclick="toggleMaximize"
    >
      <span class="console-badge"><i class="la la-database" /></span>
      <span class="console-title">
        <b>SQL 日志</b>
        <small>课程设计 · 增删改查实时监控</small>
      </span>
      <span class="console-last">{{ lastPreview }}</span>
      <span
        class="console-state"
        :class="`state-${status}`"
      >
        <i class="pulse" />{{ statusText }}
      </span>
      <span class="console-counts">
        <b>{{ liveTotal }}</b> 条
        <span class="sep">·</span>{{ qps || stats?.qps || 0 }} ops/s
        <span class="sep">·</span>avg {{ stats?.avg_ms ?? 0 }} ms
      </span>
      <span class="win-actions">
        <button
          type="button"
          class="win-btn"
          :title="maximized ? '还原窗口' : '最大化（或双击标题栏）'"
          @pointerdown.stop
          @click.stop="toggleMaximize"
        >
          <i :class="maximized ? 'la la-compress' : 'la la-expand'" />
        </button>
        <button
          type="button"
          class="win-btn"
          title="收起（Ctrl + `）"
          @pointerdown.stop
          @click.stop="toggle"
        >
          <i class="la la-angle-down" />
        </button>
      </span>
    </header>

    <div class="console-toolbar">
      <div class="seg">
        <button
          type="button"
          class="seg-btn"
          :class="{ active: levelFilter === '' }"
          @click="levelFilter = ''"
        >
          全部级别
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: levelFilter === 'INFO' }"
          @click="levelFilter = 'INFO'"
        >
          INFO
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: levelFilter === 'WARN' }"
          @click="levelFilter = 'WARN'"
        >
          WARN
        </button>
        <button
          type="button"
          class="seg-btn"
          :class="{ active: levelFilter === 'ERROR' }"
          @click="levelFilter = 'ERROR'"
        >
          ERROR
        </button>
      </div>

      <div
        v-if="opOptions.length"
        class="seg"
      >
        <button
          type="button"
          class="seg-btn"
          :class="{ active: opFilter === '' }"
          @click="opFilter = ''"
        >
          全部操作
        </button>
        <button
          v-for="item in opOptions"
          :key="item.op"
          type="button"
          class="seg-btn"
          :class="{ active: opFilter === item.op }"
          @click="opFilter = item.op"
        >
          {{ item.op }}
        </button>
      </div>

      <input
        v-model="keyword"
        class="console-search"
        type="text"
        placeholder="过滤：表名 / 接口 / SQL 片段"
      >

      <div class="console-actions">
        <button
          type="button"
          class="ghost-btn"
          :title="paused ? '恢复实时刷新' : '暂停刷新（暂停期间仍在执行，恢复后补全）'"
          @click="togglePause"
        >
          <i :class="paused ? 'la la-play' : 'la la-pause'" />{{ paused ? '继续' : '暂停' }}
        </button>
        <button
          type="button"
          class="ghost-btn"
          title="清空当前面板与后端缓冲"
          @click="clearAll"
        >
          <i class="la la-trash" />清空
        </button>
        <button
          v-if="!autoScroll"
          type="button"
          class="ghost-btn"
          title="回到最新一条"
          @click="scrollToBottom(); autoScroll = true"
        >
          <i class="la la-arrow-down" />最新
        </button>
      </div>
    </div>

    <div
      ref="bodyRef"
      class="console-body"
      @scroll="onScroll"
    >
      <div
        v-if="!filtered.length"
        class="log-empty"
      >
        <i class="la la-database log-empty-icon" />
        <span class="log-empty-title">还没有 SQL 记录</span>
        <span>这是数据库课程设计的监控板块：在页面里做一次查询、采集、删除或取消，<br>对应的增删改查语句会实时出现在这里，方便对照前端操作与数据库执行。</span>
      </div>
      <div
        v-for="item in filtered"
        :key="item.id"
        class="log-line"
      >
        <span class="log-ts">{{ item.time }}</span>
        <span
          class="log-lvl"
          :class="`lvl-${item.level}`"
        >{{ item.level }}</span>
        <span
          class="log-tag"
          :class="`tag-${item.op.toLowerCase()}`"
        >{{ item.op }}</span>
        <span
          class="log-msg"
          :title="item.sql"
        >
          <span
            class="log-sql"
            v-html="highlightSql(item.sql)"
          />
          <span class="log-meta">→ {{ rowMeta(item) }}</span>
          <span
            v-if="item.error"
            class="log-err"
          >✖ {{ item.error }}</span>
        </span>
        <button
          type="button"
          class="log-copy"
          :title="`复制这条 SQL：${item.op} ${item.table}`"
          @click.stop="copyRow(item)"
        >
          {{ copiedId === item.id ? '已复制' : '复制' }}
        </button>
      </div>
    </div>

    <footer class="console-foot">
      <span>{{ filtered.length }} / {{ entries.length }} 条 · 错误 {{ errorCount }}</span>
      <span class="foot-hint">
        拖动标题栏移动 · 拖边角缩放 · 双击标题栏最大化
      </span>
      <span class="foot-geom">
        {{ sizeLabel }}
        <button
          type="button"
          class="ghost-mini"
          title="复位到默认位置与尺寸"
          @click="resetGeom"
        >复位</button>
      </span>
    </footer>

    <!-- 八向缩放手柄 -->
    <i
      v-for="dir in RESIZE_DIRS"
      :key="dir"
      class="rz"
      :class="`rz-${dir}`"
      @pointerdown="onResizePointerDown(dir, $event)"
    />
  </section>
</template>

<style src="./SqlConsole.scss" lang="scss" scoped />