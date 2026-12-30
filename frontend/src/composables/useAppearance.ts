import { ref } from 'vue'

export type AppTheme = 'glass'

export interface Wallpaper {
  id: string
  name: string
  url: string
  /** 亮壁纸：卡外白字需要更强的暗色衬底（自动加深 scrim/字影，不改用户字色选择） */
  bright?: boolean
}

/**
 * 壁纸清单：1227 完整版 6–12 号人物氛围感高清主题（原图烘焙的时间/日期字样已抹除），
 * 顺序即选图面板顺序；默认 9 号「树荫白衫」。
 */
export const WALLPAPERS: Wallpaper[] = [
  { id: 'sunny-girl', name: '晴空少女', url: '/wallpapers/sunny-girl.jpg', bright: true },
  { id: 'alley-girl', name: '林荫白裙', url: '/wallpapers/alley-girl.jpg' },
  { id: 'beach-girl', name: '海边回眸', url: '/wallpapers/beach-girl.jpg', bright: true },
  { id: 'shade-girl', name: '树荫白衫', url: '/wallpapers/shade-girl.jpg', bright: true },
  { id: 'bokeh-girl', name: '光斑和风', url: '/wallpapers/bokeh-girl.jpg' },
  { id: 'court-girl', name: '蓝天羽球', url: '/wallpapers/court-girl.jpg', bright: true },
  { id: 'paper-girl', name: '剪报少女', url: '/wallpapers/paper-girl.jpg' },
]

/* v4：相册换 1227 版 6–12 号主题、默认 9 号树荫白衫；
   透明度键 v4：默认浓度改为 0%（卡片全透、高清壁纸氛围拉满，文字靠光晕系统保可读），
   让新默认对已有浏览器生效一次，之后滑块 0~100% 仍可自由调并持久化 */
const WALLPAPER_KEY = 'mc-appearance-wallpaper-v4'
const GLASS_ALPHA_KEY = 'mc-appearance-glass-alpha-v4'
const TEXT_COLOR_KEY = 'mc-appearance-text-color'

const DEFAULT_WALLPAPER_ID = 'shade-girl'

export const wallpaperId = ref<string>(DEFAULT_WALLPAPER_ID)
/** 玻璃面板浓度：0 = 卡片完全透明（文字直接压壁纸），1 = 完整版原浓度 */
/** 默认 0%：卡片全透、高清壁纸氛围拉满；文字/元素靠 _glass.scss 的光晕系统
    （随浓度降低自动增强）保可读。滑块可调 0~100%，拉高即回到磨砂玻璃 */
export const glassAlpha = ref<number>(0)
/** 全站字体颜色：壁纸偏亮时选深色字，避免白字融进背景 */
export const textColor = ref<string>('#f2f4f8')

function currentWallpaper(): Wallpaper {
  return WALLPAPERS.find((w) => w.id === wallpaperId.value)
    ?? WALLPAPERS.find((w) => w.id === DEFAULT_WALLPAPER_ID)
    ?? WALLPAPERS[0]
}

/**
 * 玻璃主题类挂在 <html> 上而不是 <body>：
 * store/layout.ts 的 updateRootCss() 会把 body 的 class 整体覆盖成
 * `light-blue theme--xxx`，挂在 body 上会被清掉。
 */
function apply() {
  const html = document.documentElement
  html.classList.add('theme-glass')
  html.dataset.wall = currentWallpaper().id
  html.dataset.wallBright = currentWallpaper().bright ? '1' : '0'
  html.style.setProperty('--app-wallpaper', `url("${currentWallpaper().url}")`)
  html.style.setProperty('--glass-alpha', String(glassAlpha.value))
  html.style.setProperty('--app-text', textColor.value)
}

function persist(key: string, value: string) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* 无痕模式下忽略 */
  }
}

export function setWallpaper(id: string) {
  wallpaperId.value = id
  persist(WALLPAPER_KEY, id)
  apply()
}

export function setGlassAlpha(value: number) {
  const clamped = Math.min(1, Math.max(0, value))
  glassAlpha.value = clamped
  persist(GLASS_ALPHA_KEY, String(clamped))
  apply()
}

export function setTextColor(color: string) {
  textColor.value = color
  persist(TEXT_COLOR_KEY, color)
  apply()
}

/** 入口调用一次：读出上次的壁纸/透明度/字色并立刻落到 <html>，避免刷新后闪一下旧配色 */
export function initAppearance() {
  try {
    const savedWallpaper = localStorage.getItem(WALLPAPER_KEY)
    if (savedWallpaper && WALLPAPERS.some((w) => w.id === savedWallpaper)) {
      wallpaperId.value = savedWallpaper
    }
    const savedAlphaRaw = localStorage.getItem(GLASS_ALPHA_KEY)
    const savedAlpha = Number(savedAlphaRaw)
    if (savedAlphaRaw !== null && Number.isFinite(savedAlpha)) {
      glassAlpha.value = Math.min(1, Math.max(0, savedAlpha))
    }
    const savedText = localStorage.getItem(TEXT_COLOR_KEY)
    if (savedText && /^#[0-9a-fA-F]{6}$/.test(savedText)) {
      textColor.value = savedText
    }
  } catch {
    /* 忽略 */
  }
  apply()
}

export function useAppearance() {
  return {
    wallpaperId,
    glassAlpha,
    textColor,
    wallpapers: WALLPAPERS,
    setWallpaper,
    setGlassAlpha,
    setTextColor,
  }
}
