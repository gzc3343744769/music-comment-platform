<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useLayoutStore, LayoutComponents } from '@/store/layout'
import { themeColors } from '@/config'
import { useAppearance } from '@/composables/useAppearance'
import Colorpicker from '../Colorpicker/Colorpicker.vue'

const layoutStore = useLayoutStore()

const helperOpened = computed(() => layoutStore.helperOpened)
const sidebarColorName = computed(() => layoutStore.sidebarColorName)

const { wallpaperId, glassAlpha, textColor, wallpapers, setWallpaper, setGlassAlpha, setTextColor } = useAppearance()

const glassAlphaPercent = computed(() => Math.round(glassAlpha.value * 100))

// 字体颜色预设：壁纸偏亮时选深色字，避免白字融进背景
const textColorPresets = [
  { name: '白色', value: '#f2f4f8' },
  { name: '米白', value: '#e7e3d8' },
  { name: '深墨', value: '#232a3d' },
  { name: '纯黑', value: '#10131c' },
]

const appConfig = {
  themeColors
}

function toggleHelper(opened: boolean) {
  layoutStore.toggleHelper(opened)
}

function updateLayoutComponentColor(event: { component: string; color: readonly [string, string] }) {
  layoutStore.updateLayoutComponentColor({
    component: LayoutComponents.NAVBAR,
    color: event.color
  })
}

// 点击面板与齿轮以外的空白处收起面板
function onDocClick(event: MouseEvent) {
  if (!layoutStore.helperOpened) return
  const target = event.target as HTMLElement | null
  if (target?.closest('.theme-helper')) return
  layoutStore.toggleHelper(false)
}

onMounted(() => document.addEventListener('click', onDocClick))
onBeforeUnmount(() => document.removeEventListener('click', onDocClick))
</script>

<template>
  <div :class="{ 'theme-helper': true, 'theme-helper-opened': helperOpened }">
    <div
      id="v-step-3"
      class="theme-helper-toggler"
      role="button"
      tabindex="0"
      aria-label="打开或关闭主题设置"
      :aria-expanded="helperOpened"
      @click="toggleHelper(!helperOpened)"
      @keydown.enter.prevent="toggleHelper(!helperOpened)"
      @keydown.space.prevent="toggleHelper(!helperOpened)"
    >
      <div class="theme-helper-spinner bg-primary text-white">
        <i class="la la-cog" />
        <i class="la la-cog fs-smaller" />
      </div>
    </div>
    <section class="widget theme-helper-content">
      <div class="widget-body mt-3">
        <h3 class="mb-3">
          主题设置
        </h3>
        <div class="theme-settings">
          <h5 id="v-step-7">
            主题颜色
          </h5>
          <Colorpicker
            :colors="appConfig.themeColors"
            :active-color="sidebarColorName"
            @change="updateLayoutComponentColor({ component: 'layoutComponent', color: $event })"
          />
        </div>
        <div class="theme-settings">
          <h5>
            壁纸相册
          </h5>
          <ul class="wallpapers-list">
            <li
              v-for="wall in wallpapers"
              :key="wall.id"
              class="wallpaper-box"
              :class="{ active: wall.id === wallpaperId }"
              :title="wall.name"
              role="button"
              tabindex="0"
              :aria-label="`壁纸：${wall.name}`"
              :aria-pressed="wall.id === wallpaperId"
              :style="{ backgroundImage: `url('${wall.url}')` }"
              @click="setWallpaper(wall.id)"
              @keydown.enter.prevent="setWallpaper(wall.id)"
              @keydown.space.prevent="setWallpaper(wall.id)"
            />
          </ul>
          <small class="wallpaper-name text-muted">
            {{ wallpapers.find(w => w.id === wallpaperId)?.name }}
          </small>
        </div>
        <div class="theme-settings">
          <h5>
            字体颜色
          </h5>
          <ul class="font-color-list">
            <li
              v-for="preset in textColorPresets"
              :key="preset.value"
              class="font-color-box"
              :class="{ active: preset.value.toLowerCase() === textColor.toLowerCase() }"
              :title="preset.name"
              role="button"
              tabindex="0"
              :aria-label="`字体颜色：${preset.name}`"
              :aria-pressed="preset.value.toLowerCase() === textColor.toLowerCase()"
              :style="{ backgroundColor: preset.value }"
              @click="setTextColor(preset.value)"
              @keydown.enter.prevent="setTextColor(preset.value)"
              @keydown.space.prevent="setTextColor(preset.value)"
            />
            <li class="font-color-custom">
              <input
                type="color"
                :value="textColor"
                title="自定义字体颜色"
                @input="setTextColor(($event.target as HTMLInputElement).value)"
              >
            </li>
          </ul>
          <small class="text-muted d-block mt-1">
            壁纸偏亮时选深墨/纯黑，避免白字融进背景；正文/标题/侧栏/表格统一跟随
          </small>
        </div>
        <div class="theme-settings">
          <h5>
            玻璃拟态透明度
          </h5>
          <div class="glass-alpha-row">
            <input
              class="glass-alpha-slider"
              type="range"
              aria-label="玻璃拟态透明度"
              min="0"
              max="1"
              step="0.05"
              :value="glassAlpha"
              @input="setGlassAlpha(Number(($event.target as HTMLInputElement).value))"
            >
            <span class="glass-alpha-value">{{ glassAlphaPercent }}%</span>
          </div>
          <small class="text-muted d-block mt-1">
            0 = 卡片完全透明（文字直接压在壁纸上），1 = 主题原色不透明；侧栏与顶栏不做玻璃
          </small>
        </div>
      </div>
    </section>
  </div>
</template>

<style src="./Helper.scss" lang="scss" />
