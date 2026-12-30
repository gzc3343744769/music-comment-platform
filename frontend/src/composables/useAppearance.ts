import { ref } from 'vue'

export type AppTheme = 'glass'

export interface Wallpaper {
  id: string
  name: string
  url: string
}

/**
 * 壁纸清单：顺序即选图面板顺序；默认主题为照片壁纸「山水·暮色·栈桥」
 * （对齐完整版的照片壁纸桌面，卡通壁纸上白字标题不可读）。
 */
export const WALLPAPERS: Wallpaper[] = [
  { id: 'rain-cloud', name: '下雨·云层（卡通）', url: '/wallpapers/rain-cloud.jpg' },
  { id: 'home-wear', name: '休闲穿搭·居家场景', url: '/wallpapers/home-wear.jpg' },
  { id: 'itt-cloud', name: 'itt光影·云朵', url: '/wallpapers/itt-cloud.jpg' },
  { id: 'itt-sea', name: 'itt光影·云海', url: '/wallpapers/itt-sea.jpg' },
  { id: 'city-skyline', name: '城市天际线·护栏', url: '/wallpapers/city-skyline.jpg' },
  { id: 'lake-dusk', name: '山水·暮色·栈桥', url: '/wallpapers/lake-dusk.jpg' },
]

/* v3：默认改中间的人物氛围感高清壁纸（休闲穿搭·居家场景），让新默认对已有浏览器生效一次；
   透明度键保持 v2，用户已调的透明度不被重置 */
const WALLPAPER_KEY = 'mc-appearance-wallpaper-v3'
const GLASS_ALPHA_KEY = 'mc-appearance-glass-alpha-v2'
const TEXT_COLOR_KEY = 'mc-appearance-text-color'

const DEFAULT_WALLPAPER_ID = 'home-wear'

export const wallpaperId = ref<string>(DEFAULT_WALLPAPER_ID)
/** 玻璃面板浓度：0 = 卡片完全透明（文字直接压壁纸），1 = 完整版原浓度（默认） */
/** 默认 65%：高清壁纸能透过卡片看清，卡内文字仍保持深墨可读；滑块可调 0~100% */
export const glassAlpha = ref<number>(0.65)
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
