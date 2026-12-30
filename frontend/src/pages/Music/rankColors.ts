// 排名颜色递进：不同评论按名次取色，榜首最“热”，往后渐次转凉。
// 暖色透明玻璃为核心（陶土→桃→琥珀），1227 条形图蓝 #25c6da 只作递进中的搭配色，
// 末段收在薄荷绿；红色不进色板（只留小点缀）。
const RANK_STOPS = [
  '#c2512f', // 陶土（榜首）
  '#e88a68', // 桃
  '#e8a94e', // 琥珀
  '#d98cb0', // 玫瑰粉
  '#9b8fd4', // 紫
  '#5b8dd9', // 蓝
  '#25c6da', // 1227 条形图蓝（搭配色）
  '#4fb286', // 薄荷
]

function hexToRgb(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16)
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}

function rgbToHex(r: number, g: number, b: number): string {
  const c = (v: number) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, '0')
  return `#${c(r)}${c(g)}${c(b)}`
}

function mix(hex: string, target: string, amount: number): string {
  const [r1, g1, b1] = hexToRgb(hex)
  const [r2, g2, b2] = hexToRgb(target)
  return rgbToHex(r1 + (r2 - r1) * amount, g1 + (g2 - g1) * amount, b1 + (b2 - b1) * amount)
}

/** 第 idx 名（0 起）共 total 条时的递进色 */
export function rankColor(idx: number, total: number): string {
  const t = total <= 1 ? 0 : idx / (total - 1)
  const pos = t * (RANK_STOPS.length - 1)
  const i = Math.min(RANK_STOPS.length - 2, Math.floor(pos))
  return mix(RANK_STOPS[i], RANK_STOPS[i + 1], pos - i)
}

/** 渐变浅端 / 徽章底色：向白色混 */
export function rankColorLight(idx: number, total: number, amount = 0.45): string {
  return mix(rankColor(idx, total), '#ffffff', amount)
}

/** 数值标签 / 徽章文字：向深墨混，保证浅色玻璃卡上可读 */
export function rankColorDark(idx: number, total: number, amount = 0.38): string {
  return mix(rankColor(idx, total), '#2a1c12', amount)
}
