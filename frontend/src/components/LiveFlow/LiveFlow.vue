<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

/**
 * 实时声量流（1227 完整版首页动效，适配暖色透明玻璃主题）
 * Canvas 实时绘制多层流动声波带，指针靠近时曲线被“吸”向光标并留下涟漪，
 * 点击扩散一圈脉冲。纯 Canvas 手写无新依赖；页面隐藏/滚出屏自动停帧，
 * prefers-reduced-motion 时只画一帧静态波形。数据只用总览 summary 已有字段。
 */

const props = withDefaults(defineProps<{
  total?: number
  likes?: number
  users?: number
  hint?: string
}>(), {
  total: 0,
  likes: 0,
  users: 0,
  hint: '移动鼠标 —— 声波会跟着指针起伏',
})

const stats = computed(() => [
  { num: props.total.toLocaleString(), cap: '评论记录' },
  { num: props.likes.toLocaleString(), cap: '累计点赞' },
  { num: props.users.toLocaleString(), cap: '采集用户' },
])

const hostRef = ref<HTMLElement | null>(null)
const canvasRef = ref<HTMLCanvasElement | null>(null)

type Ribbon = {
  base: number
  amp: number
  freq: number
  speed: number
  phase: number
  stroke: string
  fill: [string, string]
}

/* 暖色调三带 + 1227 蓝作搭配色（不作核心色） */
const RIBBONS: Ribbon[] = [
  {
    base: 0.58,
    amp: 0.1,
    freq: 1.6,
    speed: 0.42,
    phase: 0,
    stroke: 'rgba(217, 111, 78, 0.95)',
    fill: ['rgba(232, 138, 104, 0.42)', 'rgba(232, 138, 104, 0.02)'],
  },
  {
    base: 0.46,
    amp: 0.08,
    freq: 2.2,
    speed: -0.32,
    phase: 1.7,
    stroke: 'rgba(21, 147, 173, 0.9)',
    fill: ['rgba(37, 198, 218, 0.34)', 'rgba(37, 198, 218, 0.02)'],
  },
  {
    base: 0.68,
    amp: 0.055,
    freq: 3.1,
    speed: 0.24,
    phase: 3.4,
    stroke: 'rgba(217, 164, 65, 0.85)',
    fill: ['rgba(232, 169, 78, 0.28)', 'rgba(232, 169, 78, 0.02)'],
  },
]

type Dot = { x: number; y: number; v: number; r: number; a: number }
let dots: Dot[] = []

type Pulse = { x: number; y: number; t0: number; color: string }
let pulses: Pulse[] = []

let raf = 0
let running = false
let mounted = false

const pointer = { x: -9999, y: -9999, active: false }

let cssW = 0
let cssH = 0
let dpr = 1

const reduced = typeof window !== 'undefined'
  && window.matchMedia('(prefers-reduced-motion: reduce)').matches

function resize() {
  const host = hostRef.value
  const canvas = canvasRef.value
  if (!host || !canvas) return
  const rect = host.getBoundingClientRect()
  cssW = Math.max(1, rect.width)
  cssH = Math.max(1, rect.height)
  dpr = Math.min(window.devicePixelRatio || 1, 2)
  canvas.width = Math.round(cssW * dpr)
  canvas.height = Math.round(cssH * dpr)
  canvas.style.width = `${cssW}px`
  canvas.style.height = `${cssH}px`

  const count = Math.max(14, Math.min(46, Math.round(cssW / 34)))
  dots = Array.from({ length: count }, (_, i) => ({
    x: (cssW / count) * i + Math.random() * 26,
    y: 0.2 + Math.random() * 0.6,
    v: 8 + Math.random() * 18,
    r: 0.8 + Math.random() * 1.6,
    a: 0.35 + Math.random() * 0.5,
  }))
}

function ribbonY(r: Ribbon, t: number, xRatio: number) {
  let y = r.base + Math.sin(xRatio * r.freq * Math.PI * 2 + t * r.speed + r.phase) * r.amp
  // 指针吸附：以指针为高斯中心，把曲线拉向光标高度，形成可交互的起伏
  if (pointer.active) {
    const dx = (xRatio * cssW - pointer.x) / 150
    const influence = Math.exp(-dx * dx) * 0.5
    y += (pointer.y / cssH - y) * influence
  }
  return Math.min(0.94, Math.max(0.08, y))
}

function draw(t: number) {
  const canvas = canvasRef.value
  const ctx = canvas?.getContext('2d')
  if (!canvas || !ctx) return

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, cssW, cssH)

  const step = Math.max(3, Math.round(cssW / 260))

  for (const ribbon of RIBBONS) {
    const grad = ctx.createLinearGradient(0, 0, 0, cssH)
    grad.addColorStop(0, ribbon.fill[0])
    grad.addColorStop(1, ribbon.fill[1])

    ctx.beginPath()
    ctx.moveTo(0, cssH)
    for (let x = 0; x <= cssW; x += step) {
      const y = ribbonY(ribbon, t, x / cssW) * cssH
      ctx.lineTo(x, y)
    }
    ctx.lineTo(cssW, cssH)
    ctx.closePath()
    ctx.fillStyle = grad
    ctx.fill()

    // 白色宽描边打底（光晕），彩色细线在上：0% 全透压照片也读得清
    for (const [width, style] of [[3.5, 'rgba(255,255,255,0.45)'], [2, ribbon.stroke]] as const) {
      ctx.beginPath()
      for (let x = 0; x <= cssW; x += step) {
        const xr = x / cssW
        const y = ribbonY(ribbon, t, xr) * cssH
        if (x === 0) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      }
      ctx.strokeStyle = style
      ctx.lineWidth = width
      ctx.stroke()
    }
  }

  // 沿主曲线漂移的“评论粒子”：白芯桃边，亮/暗背景都看得见
  const lead = RIBBONS[0]
  for (const dot of dots) {
    dot.x += dot.v * 0.016
    if (dot.x > cssW + 20) {
      dot.x = -20
      dot.y = 0.16 + Math.random() * 0.66
    }
    const xr = Math.min(1, Math.max(0, dot.x / cssW))
    const y = ribbonY(lead, t, xr) * cssH + (dot.y - 0.5) * 34
    ctx.beginPath()
    ctx.arc(dot.x, y, dot.r, 0, Math.PI * 2)
    ctx.fillStyle = `rgba(255, 255, 255, ${dot.a})`
    ctx.fill()
    ctx.strokeStyle = 'rgba(217, 111, 78, 0.55)'
    ctx.lineWidth = 0.8
    ctx.stroke()
  }

  // 点击涟漪
  const now = performance.now()
  pulses = pulses.filter((p) => now - p.t0 < 900)
  for (const p of pulses) {
    const k = (now - p.t0) / 900
    ctx.beginPath()
    ctx.arc(p.x, p.y, 10 + k * 120, 0, Math.PI * 2)
    ctx.strokeStyle = p.color.replace('ALPHA', String((1 - k) * 0.45))
    ctx.lineWidth = 1.4
    ctx.stroke()
  }
}

let last = 0
function loop(now: number) {
  if (!running) return
  raf = requestAnimationFrame(loop)
  // 40fps 足够顺滑，省一半 CPU
  if (now - last < 25) return
  last = now
  draw(now / 1000)
}

function start() {
  if (running || reduced || !mounted) return
  running = true
  last = 0
  raf = requestAnimationFrame(loop)
}

function stop() {
  running = false
  cancelAnimationFrame(raf)
}

const readout = ref({ on: false, x: '0.0', y: '0.0', pull: '0.00' })

function onPointerMove(event: PointerEvent) {
  const host = hostRef.value
  if (!host) return
  const rect = host.getBoundingClientRect()
  const x = event.clientX - rect.left
  const y = event.clientY - rect.top
  // 平滑跟随，避免曲线抖动
  pointer.x = pointer.active ? pointer.x + (x - pointer.x) * 0.5 : x
  pointer.y = pointer.y < 0 ? y : pointer.y + (y - pointer.y) * 0.18
  pointer.active = true

  // 读数只在变化明显时更新，避免每条 pointermove 都触发重渲染
  const xp = (x / rect.width) * 100
  const yp = (y / rect.height) * 100
  const pull = Math.max(0, 1 - Math.abs(yp - 55) / 55)
  const next = { on: true, x: xp.toFixed(1), y: yp.toFixed(1), pull: pull.toFixed(2) }
  const cur = readout.value
  if (!cur.on || Math.abs(parseFloat(next.x) - parseFloat(cur.x)) > 0.4 || next.pull !== cur.pull) {
    readout.value = next
  }
}

function onPointerLeave() {
  pointer.active = false
  pointer.x = -9999
  pointer.y = -9999
  readout.value = { ...readout.value, on: false }
}

function onPointerDown(event: PointerEvent) {
  const host = hostRef.value
  if (!host) return
  const rect = host.getBoundingClientRect()
  pulses.push({
    x: event.clientX - rect.left,
    y: event.clientY - rect.top,
    t0: performance.now(),
    color: 'rgba(232, 138, 104, ALPHA)',
  })
}

function onVisibility() {
  if (document.hidden) stop()
  else start()
}

let ro: ResizeObserver | null = null
let io: IntersectionObserver | null = null

onMounted(() => {
  mounted = true
  resize()
  draw(1.2)
  if (reduced) return

  ro = new ResizeObserver(() => {
    resize()
    draw(performance.now() / 1000)
  })
  if (hostRef.value) ro.observe(hostRef.value)

  io = new IntersectionObserver((list) => {
    const visible = list.some((item) => item.isIntersecting)
    if (visible) start()
    else stop()
  }, { threshold: 0.05 })
  if (hostRef.value) io.observe(hostRef.value)

  document.addEventListener('visibilitychange', onVisibility)
  start()
})

onBeforeUnmount(() => {
  mounted = false
  stop()
  ro?.disconnect()
  io?.disconnect()
  document.removeEventListener('visibilitychange', onVisibility)
})
</script>

<template>
  <section
    ref="hostRef"
    class="live-flow"
    @pointermove="onPointerMove"
    @pointerleave="onPointerLeave"
    @pointerdown="onPointerDown"
  >
    <canvas
      ref="canvasRef"
      class="live-flow-canvas"
      aria-hidden="true"
    />

    <div class="live-flow-copy">
      <p class="live-flow-eyebrow">
        <span class="dot-live" />LIVE · 实时评论流
      </p>
      <h3 class="live-flow-title">
        声量在流动，数据库在跳动
      </h3>
      <p class="live-flow-desc">
        每一次读库、采集、删除都会写进左下角的 SQL 日志 —— 页面上的曲线，就是 comment 表的脉搏。
      </p>
      <p class="live-flow-hint">
        {{ hint }}
      </p>
    </div>

    <!-- 指针实时读数 -->
    <div
      class="live-flow-readout"
      :class="{ 'is-on': readout.on }"
    >
      <span class="ro-item">X <b>{{ readout.x }}</b>%</span>
      <span class="ro-sep">·</span>
      <span class="ro-item">Y <b>{{ readout.y }}</b>%</span>
      <span class="ro-sep">·</span>
      <span class="ro-item">牵引 <b>{{ readout.pull }}</b></span>
    </div>

    <div class="live-flow-stats">
      <div
        v-for="stat in stats"
        :key="stat.cap"
        class="stat"
      >
        <span class="num">{{ stat.num }}</span>
        <span class="cap">{{ stat.cap }}</span>
      </div>
    </div>
  </section>
</template>

<style src="./LiveFlow.scss" lang="scss" />
