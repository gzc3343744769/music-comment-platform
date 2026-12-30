<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useLayoutStore } from '@/store/layout'
import ResourceFilter from './ResourceFilter.vue'

const route = useRoute()
const layoutStore = useLayoutStore()

const sidebarClose = computed(() => layoutStore.sidebarStatic)

function switchSidebarMethod() {
  if (!sidebarClose.value) {
    layoutStore.toggleSidebar()
    layoutStore.changeSidebarActive(null)
  } else {
    layoutStore.toggleSidebar()
    const paths = route.fullPath.split('/')
    paths.pop()
    layoutStore.changeSidebarActive(paths.join('/') as unknown as number)
  }
}
</script>

<template>
  <BNavbar
    toggleable="md"
    class="app-header d-print-none"
  >
    <BNavbarNav class="navbar-nav-mobile ms-auto">
      <ResourceFilter />
      <BNavItem
        class="d-md-none"
        aria-label="打开或关闭导航菜单"
        aria-controls="sidebar-collapse"
        :aria-expanded="!sidebarClose"
        @click="switchSidebarMethod"
      >
        <i
          class="fa fa-bars px-1"
          aria-hidden="true"
        />
      </BNavItem>
    </BNavbarNav>
  </BNavbar>
</template>

<style src="./Header.scss" lang="scss" />
