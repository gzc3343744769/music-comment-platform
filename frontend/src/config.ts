// 课设后端：Flask 监听 5000，dev 走 vite 代理 /api → http://localhost:5000
const baseURLApi = "/api"

/* 主题颜色色板：暖色玻璃系（替代模板深蓝灰），与壁纸/桃色主色同调 */
export const themeColors = [
  ['dark', '#4a3226'],
  ['light', '#2b1d16'],
  ['sea', '#7a5a44'],
  ['sky', '#a34a24'],
  ['rain', '#d96f4e'],
  ['middle', '#1593ad'],
] as const

export type ThemeColor = typeof themeColors[number][0]

export default {
  baseURLApi,
  themeColors,
}
