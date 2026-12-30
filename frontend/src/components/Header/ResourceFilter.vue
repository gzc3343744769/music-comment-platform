<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useResourceFilterStore } from '@/store/resourceFilter'

const route = useRoute()
const store = useResourceFilterStore()

// 采集任务管理页自带资源管理，不显示全局筛选
const hidden = computed(() => route.path.startsWith('/app/crawl'))

const playlists = computed(() => store.options.filter((o) => o.resource_type === 'playlist'))
const songs = computed(() => store.options.filter((o) => o.resource_type === 'song'))

const summaryText = computed(() =>
  store.selected.length ? `已选 ${store.selected.length} 个资源` : '全部资源',
)

onMounted(() => {
  store.loadOptions()
})
</script>

<template>
  <BNavItemDropdown
    v-if="!hidden"
    right
    auto-close="outside"
    menu-class="py-2 resource-filter-menu"
  >
    <template #button-content>
      <i class="fa-solid fa-filter me-1" />
      <span class="small d-none d-lg-inline">资源筛选</span>
      <BBadge
        pill
        :variant="store.selected.length ? 'primary' : 'secondary'"
        class="ms-1 count-badge"
      >
        {{ store.selected.length }}
      </BBadge>
    </template>

    <BDropdownText class="small text-muted py-1">
      {{ summaryText }} · 勾选要分析的歌单 / 歌曲（不选 = 全部，点空白处收起）：
    </BDropdownText>

    <BDropdownForm class="px-3">
      <BFormCheckbox
        v-for="opt in playlists"
        :key="opt.value"
        :model-value="store.selected.includes(opt.value)"
        class="mb-1"
        @update:model-value="store.toggle(opt.value)"
      >
        <i class="fa-solid fa-list-ul me-2 text-primary" />{{ opt.label }}
      </BFormCheckbox>
      <BFormCheckbox
        v-for="opt in songs"
        :key="opt.value"
        :model-value="store.selected.includes(opt.value)"
        class="mb-1"
        @update:model-value="store.toggle(opt.value)"
      >
        <i class="fa-solid fa-music me-2" style="color: #d96f4e" />{{ opt.label }}
      </BFormCheckbox>
    </BDropdownForm>

    <BDropdownDivider />
    <div class="d-flex justify-content-between px-3 pb-1">
      <BDropdownItemButton
        size="sm"
        class="text-primary"
        @click="store.selectAll()"
      >
        全选
      </BDropdownItemButton>
      <BDropdownItemButton
        size="sm"
        class="text-danger"
        @click="store.clear()"
      >
        清空
      </BDropdownItemButton>
    </div>
  </BNavItemDropdown>
</template>

<style lang="scss" scoped>
/* 徽标固定最小宽度，数字增减时按钮宽度不跳动 */
.count-badge {
  min-width: 1.7rem;
  text-align: center;
}
</style>

<style lang="scss">
/* 菜单被 teleport 到 body，scoped 样式无法命中，需全局规则；
   加 !important 压过 Bootstrap 的 .dropdown-menu min-width 变量规则 */
ul.dropdown-menu.resource-filter-menu {
  min-width: 340px !important;
  max-height: 420px;
  overflow-y: auto;
}
</style>
