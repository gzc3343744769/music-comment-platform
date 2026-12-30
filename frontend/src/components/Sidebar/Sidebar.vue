<script setup lang="ts">
import { computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useLayoutStore } from '@/store/layout'
import { useSqlConsole } from '@/composables/useSqlConsole'
import NavLink from './NavLink/NavLink.vue'
import { sidebarIcons } from './icons'

const route = useRoute()
const layoutStore = useLayoutStore()
const { open: sqlConsoleOpen, liveTotal, connected, toggle: toggleSqlConsole } = useSqlConsole()

const sidebarOpened = computed(() => !layoutStore.sidebarStatic)
const activeItem = computed(() => layoutStore.sidebarActiveElement)
const sidebarPosition = computed(() => layoutStore.sidebarPosition)

function setActiveByRoute() {
  const paths = route.fullPath.split('/')
  paths.pop()
  layoutStore.changeSidebarActive(paths.join('/') as unknown as number)
}

onMounted(() => {
  setActiveByRoute()
})

watch(() => route.fullPath, () => {
  setActiveByRoute()
})
</script>

<template>
  <BCollapse
    id="sidebar-collapse"
    class="sidebar-collapse"
    :visible="sidebarOpened"
  >
    <nav
      :class="{ sidebar: true, 'sidebar-right': sidebarPosition === 'right' }"
      aria-label="主导航"
    >
      <header class="logo">
        <router-link to="/app">
          <img
            class="logo-lockup"
            src="/brand/logo-lockup.png"
            alt="网易云 评论分析"
          >
        </router-link>
      </header>

      <ul class="nav">
        <h5 class="navTitle groupTitle">
          数据洞察
        </h5>
        <NavLink
          :active-item="activeItem"
          header="分析总览"
          link="/app/main"
          :icon-svg="sidebarIcons.dashboard"
          index="main"
          :children-links="[
            { header: '总览热度榜', link: '/app/main/analytics' },
          ]"
        />
        <NavLink
          :active-item="activeItem"
          header="蹿升热评榜"
          link="/app/main/rising"
          :icon-svg="sidebarIcons.charts"
          index="rising"
          is-header
        />
        <NavLink
          :active-item="activeItem"
          header="回复树"
          link="/app/main/reply-tree"
          :icon-svg="sidebarIcons.uiElements"
          index="reply-tree"
          is-header
        />
        <NavLink
          :active-item="activeItem"
          header="IP 属地分布"
          link="/app/main/ip-map"
          :icon-svg="sidebarIcons.maps"
          index="ip-map"
          is-header
        />
        <h5 class="navTitle">
          用户与采集
        </h5>
        <NavLink
          :active-item="activeItem"
          header="采集任务管理"
          link="/app/crawl/tasks"
          :icon-svg="sidebarIcons.ecommerce"
          index="crawl-tasks"
          is-header
        />
      </ul>

      <!-- 数据库运行日志入口（底部控制台） -->
      <div class="sidebarConsole">
        <button
          type="button"
          class="consoleEntry"
          :class="{ 'is-open': sqlConsoleOpen }"
          :aria-expanded="sqlConsoleOpen"
          aria-label="打开或关闭 SQL 运行日志"
          @click="toggleSqlConsole"
        >
          <span class="entryIcon"><i class="la la-terminal" /></span>
          <span class="entryText">
            <span class="entryTitle">SQL 运行日志</span>
            <span class="entrySub">
              <i
                class="entryDot"
                :class="connected ? 'is-live' : 'is-idle'"
              />
              {{ connected ? '实时监听' : '等待连接' }} · 已执行 {{ liveTotal }} 条
            </span>
          </span>
          <i :class="sqlConsoleOpen ? 'la la-angle-down' : 'la la-angle-up'" />
        </button>
      </div>
    </nav>
  </BCollapse>
</template>

<style src="./Sidebar.scss" lang="scss" scoped />
