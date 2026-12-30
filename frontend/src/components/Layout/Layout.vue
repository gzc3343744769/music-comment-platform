<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useLayoutStore } from '@/store/layout'

import Sidebar from '@/components/Sidebar/Sidebar.vue'
import Header from '@/components/Header/Header.vue'
import Helper from '@/components/Helper/Helper.vue'
import SqlConsole from '@/components/SqlConsole/SqlConsole.vue'

import './Layout.scss'

const route = useRoute()
const layoutStore = useLayoutStore()
const content = ref<HTMLElement | null>(null)

// 侧边栏占比（%）：以拖拽把手为分界，默认 12.5%（菜单文字不换行），浮动范围 10%~15%
const sidebarPct = ref(clampPct(Number(localStorage.getItem('sidebarPct')) || 12.5))

function clampPct(v: number): number {
  return Math.min(15, Math.max(10, v))
}

function startSidebarDrag(e: PointerEvent) {
  const onMove = (ev: PointerEvent) => {
    sidebarPct.value = clampPct((ev.clientX / window.innerWidth) * 100)
  }
  const onUp = () => {
    localStorage.setItem('sidebarPct', String(sidebarPct.value))
    window.removeEventListener('pointermove', onMove)
    window.removeEventListener('pointerup', onUp)
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
  }
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', onUp)
}

// 路由 → 面包屑中文层级（与侧边栏分组保持一致；to 为空表示仅作分组展示、不可点击）
const BREADCRUMB_MAP: Record<string, { text: string; to?: string }[]> = {
  '/app/main/analytics': [
    { text: '数据洞察' },
    { text: '分析总览', to: '/app/main' },
    { text: '总览热度榜' },
  ],
  '/app/main/rising': [
    { text: '数据洞察' },
    { text: '蹿升热评榜' },
  ],
  '/app/main/reply-tree': [
    { text: '数据洞察' },
    { text: '回复树' },
  ],
  '/app/main/ip-map': [
    { text: '数据洞察' },
    { text: 'IP 属地分布' },
  ],
  '/app/users': [
    { text: '用户与采集' },
    { text: '用户画像分层' },
  ],
  '/app/crawl/tasks': [
    { text: '用户与采集' },
    { text: '采集任务管理' },
  ],
}

const breadcrumbs = computed(() => {
  const mapped = BREADCRUMB_MAP[route.path]
  if (mapped) {
    return mapped
  }
  // 兜底：未收录的路由按路径段展示
  const parts = route.path.split('/').filter(Boolean)
  let currentPath = ''
  return parts.map(part => {
    currentPath += '/' + part
    return {
      text: part.split('-').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' '),
      to: currentPath
    }
  })
})

onMounted(() => {
  // Initialize theme from store (reads localStorage and syncs store state)
  layoutStore.initializeTheme()

  if (content.value) {
    content.value.addEventListener('animationend', () => {
      content.value?.classList.remove('animated')
      content.value?.classList.remove('fadeInUp')
    })
  }
})
</script>

<template>
  <div
    :class="{
      root: true,
      'sidebar-right': layoutStore.sidebarPosition === 'right',
      'sidebar-hidden': !layoutStore.sidebarVisible
    }"
    :style="{ '--sidebar-width': sidebarPct + '%' }"
  >
    <Helper />
    <Header />
    <!-- 移动端抽屉遮罩（借鉴映序 veil）：点遮罩收起侧栏，桌面端不显示 -->
    <div
      v-if="layoutStore.sidebarVisible && !layoutStore.sidebarStatic"
      class="sidebar-veil"
      aria-hidden="true"
      @click="layoutStore.toggleSidebar()"
    />
    <Sidebar v-if="layoutStore.sidebarVisible" />
    <div
      v-if="layoutStore.sidebarVisible"
      class="sidebar-resize-handle"
      :class="{ 'sidebar-right-handle': layoutStore.sidebarPosition === 'right' }"
      title="按住拖动，调整导航栏宽度"
      @pointerdown.prevent="startSidebarDrag"
    />
    <div
      ref="content"
      class="content animated fadeInUp"
    >
      <b-breadcrumb class="content-breadcrumb">
        <b-breadcrumb-item
          v-for="(crumb, index) in breadcrumbs"
          :key="index"
          :to="crumb.to"
          :active="!crumb.to"
        >
          {{ crumb.text }}
        </b-breadcrumb-item>
      </b-breadcrumb>
      <router-view v-slot="{ Component }">
        <transition name="router-animation">
          <component :is="Component" />
        </transition>
      </router-view>
    </div>
    <SqlConsole />
  </div>
</template>

<style src="./Layout.scss" lang="scss" />
