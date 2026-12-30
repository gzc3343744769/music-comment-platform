<template>
  <div class="dashboard-page">
    <h1 class="page-title">
      IP 属地分布 <small>生成列提取 · 省份地图</small>
    </h1>
    <div class="split-layout">
      <div class="split-left">
        <Widget
          class="h-100"
          title="<h5>评论 <span class='fw-semi-bold'>来源省份</span></h5>"
          custom-header
          close
        >
          <div
            ref="chartdiv"
            class="ip-map"
          />
          <div class="text-muted small mt-2 px-2">
            数据范围：{{ scopeText }}（在右上角「资源筛选」中勾选歌单 / 歌曲）
          </div>
        </Widget>
      </div>
      <div class="split-right">
        <Widget
          class="h-100"
          title="<h5>Top 15 <span class='fw-semi-bold'>省份</span></h5>"
          body-class="widget-table-overflow"
          custom-header
          close
        >
          <div class="table-responsive">
            <table class="table table-sm mb-0">
              <thead>
                <tr class="text-muted">
                  <th>省份</th>
                  <th>评论量</th>
                  <th style="width: 40%">占比</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="(row, i) in topList"
                  :key="row.ip_location"
                >
                  <td class="fw-semi-bold">
                    <span
                      class="rank-chip"
                      :style="{ backgroundColor: rankColorLight(i, topList.length, 0.72), color: rankColorDark(i, topList.length) }"
                    >{{ i + 1 }}</span>{{ row.ip_location }}
                  </td>
                  <td>{{ row.comment_count }}</td>
                  <td>
                    <div
                      class="rank-bar"
                      role="progressbar"
                      :aria-valuenow="pct(row)"
                      aria-valuemin="0"
                      aria-valuemax="100"
                    >
                      <div
                        class="rank-bar-fill"
                        :style="{ width: pct(row) + '%', background: `linear-gradient(90deg, ${rankColorLight(i, topList.length, 0.35)}, ${rankColor(i, topList.length)})` }"
                      />
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </Widget>
      </div>
    </div>

    <Widget
      class="mt-xlg"
          title="<h5>演唱会选址 <span class='fw-semi-bold'>潜力榜</span></h5>"
          body-class="widget-table-overflow"
          custom-header
          close
        >
          <div class="table-responsive">
            <table class="table table-sm mb-0">
              <thead>
                <tr class="text-muted">
                  <th>#</th>
                  <th>省份</th>
                  <th>建议城市</th>
                  <th>潜力指数</th>
                  <th>评论量</th>
                </tr>
              </thead>
              <tbody>
                <template
                  v-for="(row, i) in potentialTop15"
                  :key="row.ip_location"
                >
                  <tr
                    class="potential-row"
                    :title="'点击展开 ' + row.ip_location + ' 的各资源评论量'"
                    @click="toggleProvince(row.ip_location)"
                  >
                    <td class="fw-semi-bold">{{ i + 1 }}</td>
                    <td class="fw-semi-bold">
                      {{ row.ip_location }}
                      <i :class="expandedProvinces.includes(row.ip_location) ? 'la la-angle-up' : 'la la-angle-down'" />
                    </td>
                    <td>{{ cityOf(row.ip_location) }}</td>
                    <td>
                      {{ row.score.toFixed(2) }}
                      <div
                        class="rank-bar"
                        role="progressbar"
                        :aria-valuenow="pctOfScore(row.score)"
                        aria-valuemin="0"
                        aria-valuemax="100"
                      >
                        <div
                          class="rank-bar-fill"
                          :style="{ width: pctOfScore(row.score) + '%', background: `linear-gradient(90deg, ${rankColorLight(i, potentialTop15.length, 0.35)}, ${rankColor(i, potentialTop15.length)})` }"
                        />
                      </div>
                    </td>
                    <td>{{ row.comment_count }}</td>
                  </tr>
                  <tr
                    v-if="expandedProvinces.includes(row.ip_location)"
                    class="province-detail-row"
                  >
                    <td
                      colspan="5"
                      class="province-detail"
                    >
                      <table class="table table-sm mb-0">
                        <thead>
                          <tr class="text-muted">
                            <th>资源</th>
                            <th>评论量</th>
                            <th style="width: 45%">占该省比例</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr
                            v-for="(item, di) in provinceDetail(row.ip_location)"
                            :key="item.thread_id"
                          >
                            <td>{{ item.name }}</td>
                            <td>{{ item.comment_count }}</td>
                    <td>
                      {{ item.pct }}%
                      <div
                        class="rank-bar"
                        role="progressbar"
                        :aria-valuenow="item.pct"
                        aria-valuemin="0"
                        aria-valuemax="100"
                      >
                        <div
                          class="rank-bar-fill"
                          :style="{ width: item.pct + '%', background: `linear-gradient(90deg, ${rankColorLight(di, provinceDetail(row.ip_location).length, 0.35)}, ${rankColor(di, provinceDetail(row.ip_location).length)})` }"
                        />
                      </div>
                    </td>
                          </tr>
                        </tbody>
                      </table>
                    </td>
                  </tr>
                </template>
              </tbody>
            </table>
          </div>
          <div class="text-muted small px-2 mt-2">
            潜力指数 = 0.4·LN(1+评论量) + 0.3·LN(1+点赞总量) + 0.3·正面占比（与热度指数同口径）；
            建议城市为省份对应的代表性举办地（属地数据仅到省级）
          </div>
          <SqlSnippet
            class="m-3 mb-2"
            :sql="ipDistSql"
            op="SELECT"
            label="查询 —— 省份分布（/api/ip-dist，/api/concert-potential）"
          />
          <SqlSnippet
            class="m-3 mt-0"
            :sql="ipViewSql"
            op="VIEW"
            label="视图定义 —— v_ip_distribution 省份聚合"
          />
        </Widget>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, useTemplateRef, watch } from 'vue'
import { storeToRefs } from 'pinia'
import Widget from '@/components/Widget/Widget.vue'
import SqlSnippet from '@/components/SqlSnippet/SqlSnippet.vue'
import * as am5 from '@amcharts/amcharts5'
import * as am5map from '@amcharts/amcharts5/map'
import am5geodata_chinaLow from '@amcharts/amcharts5-geodata/chinaLow'
import { musicApi, type ConcertPotentialRow } from '@/api/music'
import { useResourceFilterStore } from '@/store/resourceFilter'
import * as mock from './mock'
import { rankColor, rankColorLight, rankColorDark } from './rankColors'

interface IpRow { thread_id: string; ip_location: string; comment_count: number }

const filterStore = useResourceFilterStore()
const { selected: selectedThreads } = storeToRefs(filterStore)

const rows = ref<IpRow[]>(mock.ipDist)
const potential = ref<ConcertPotentialRow[]>(mock.concertPotential())
// 逐资源的原始行（未按省份聚合），用于潜力榜下钻
const rawRows = ref<IpRow[]>([])
// 当前展开的省份（支持多行同时展开，再次点击收起）
const expandedProvinces = ref<string[]>([])

function toggleProvince(province: string) {
  expandedProvinces.value = expandedProvinces.value.includes(province)
    ? expandedProvinces.value.filter((p) => p !== province)
    : [...expandedProvinces.value, province]
}

// 该省在各资源下的评论量拆分（真实采集数据，跟随全局筛选）
function provinceDetail(province: string) {
  const list = rawRows.value.filter((r) => r.ip_location === province)
  const total = list.reduce((s, r) => s + r.comment_count, 0) || 1
  return list
    .map((r) => ({
      thread_id: r.thread_id,
      name: filterStore.options.find((o) => o.value === r.thread_id)?.label ?? r.thread_id,
      comment_count: r.comment_count,
      pct: Math.round((r.comment_count / total) * 100),
    }))
    .sort((a, b) => b.comment_count - a.comment_count)
}

const scopeText = computed(() =>
  selectedThreads.value.length ? `已选 ${selectedThreads.value.length} 个资源` : '全部资源',
)

const topList = computed(() =>
  [...rows.value].sort((a, b) => b.comment_count - a.comment_count).slice(0, 15),
)

// 潜力指数：与热度指数同口径 0.4·LN(1+评论量) + 0.3·LN(1+点赞) + 0.3·正面占比
// 展示 Top 15，与右侧「Top 15 省份」榜单对齐
const potentialTop15 = computed(() =>
  potential.value
    .map((r) => ({
      ...r,
      score: 0.4 * Math.log(1 + r.comment_count)
        + 0.3 * Math.log(1 + r.liked_total)
        + 0.3 * Number(r.pos_ratio),
    }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 15),
)

const maxScore = computed(() => potentialTop15.value[0]?.score || 1)

function pctOfScore(score: number): number {
  return Math.round((score / maxScore.value) * 100)
}

// 省份 → 建议演唱会举办城市
const cityMap: Record<string, string> = {
  广东: '广州', 江苏: '南京', 浙江: '杭州', 四川: '成都', 山东: '济南',
  河南: '郑州', 湖南: '长沙', 湖北: '武汉', 北京: '北京', 上海: '上海',
  福建: '厦门', 陕西: '西安', 安徽: '合肥', 河北: '石家庄', 重庆: '重庆',
  辽宁: '沈阳', 江西: '南昌', 云南: '昆明', 广西: '南宁', 天津: '天津',
  贵州: '贵阳', 山西: '太原', 黑龙江: '哈尔滨', 吉林: '长春', 内蒙古: '呼和浩特',
  甘肃: '兰州', 新疆: '乌鲁木齐', 海南: '三亚', 宁夏: '银川', 青海: '西宁',
  西藏: '拉萨', 香港: '香港', 台湾: '台北', 澳门: '澳门',
}

function cityOf(province: string): string {
  return cityMap[province] ?? '—'
}

function pct(row: IpRow): number {
  const max = topList.value[0]?.comment_count || 1
  return Math.round((row.comment_count / max) * 100)
}

  // 中文名 → amcharts geodata 英文名
const nameMap: Record<string, string> = {
  广东: 'Guangdong', 江苏: 'Jiangsu', 浙江: 'Zhejiang', 四川: 'Sichuan', 山东: 'Shandong',
  河南: 'Henan', 湖南: 'Hunan', 湖北: 'Hubei', 北京: 'Beijing', 上海: 'Shanghai',
  福建: 'Fujian', 陕西: 'Shaanxi', 安徽: 'Anhui', 河北: 'Hebei', 重庆: 'Chongqing',
  辽宁: 'Liaoning', 江西: 'Jiangxi', 云南: 'Yunnan', 广西: 'Guangxi Zhuang', 天津: 'Tianjin',
  贵州: 'Guizhou', 山西: 'Shanxi', 黑龙江: 'Heilongjiang', 吉林: 'Jilin', 内蒙古: 'Nei Mongol',
  甘肃: 'Gansu', 新疆: 'Xinjiang Uygur', 海南: 'Hainan', 宁夏: 'Ningxia Hui', 青海: 'Qinghai',
  西藏: 'Xizang (Tibet)', 香港: 'Hong Kong', 台湾: 'Taiwan', 澳门: 'Macau',
}

// 英文名 → 中文名（含无数据省份，保证悬停提示统一显示中文）
const cnNameMap: Record<string, string> = Object.fromEntries(
  Object.entries(nameMap).map(([cn, en]) => [en, cn]),
)

// 深拷贝 geodata，把所有省份名替换为中文（包括台湾等无数据的省份）
const chineseGeoData = JSON.parse(JSON.stringify(am5geodata_chinaLow))
for (const feature of chineseGeoData.features) {
  const cn = cnNameMap[feature.properties.name]
  if (cn) feature.properties.name = cn
}

const chartdiv = useTemplateRef<HTMLDivElement>('chartdiv')
let root: ReturnType<typeof am5.Root.new> | null = null
let polygonSeries: any = null

function renderMap() {
  if (!chartdiv.value) return
  disposeMap()
  root = am5.Root.new(chartdiv.value)

  const chart = root.container.children.push(
    am5map.MapChart.new(root, {
      projection: am5map.geoMercator(),
      panX: 'rotateX',
      panY: 'translateY',
    }),
  )

  polygonSeries = chart.series.push(
    am5map.MapPolygonSeries.new(root, {
      geoJSON: chineseGeoData,
    }),
  )

  const maxVal = Math.max(...rows.value.map((r) => r.comment_count), 1)
  polygonSeries.mapPolygons.template.setAll({
    tooltipText: '{name}: {value}',
    // 浅灰玻璃卡上：无数据省份半透明白底、浅色描边，不再用深色描边压卡面
    fill: am5.color('rgba(255, 255, 255, 0.35)'),
    stroke: am5.color('rgba(255, 255, 255, 0.75)'),
    strokeOpacity: 0.9,
    strokeWidth: 0.8,
    templateField: 'polygonSettings',
  })
  // 悬停高亮为主题桃色（借鉴映序行悬停点亮首列的反馈方式）
  polygonSeries.mapPolygons.template.states.create('hover', {
    fill: am5.color('#e88a68'),
  })

  // 数据绑定
  const data = rows.value.map((r) => ({
    id: provinceId(nameMap[r.ip_location]),
    name: r.ip_location,
    value: r.comment_count,
    polygonSettings: {
      fill: am5.color(colorFor(r.comment_count, maxVal)),
    },
  }))
  polygonSeries.data.setAll(data)

  chart.appear(1000, 100)
}

function colorFor(v: number, max: number): string {
  const t = Math.sqrt(v / max)
  // 暖色色阶为核心：奶油 -> 桃橙 -> 陶土（深端收住不发红），与透明玻璃主题同源
  const r = Math.round(248 - t * 72)
  const g = Math.round(232 - t * 128)
  const b = Math.round(214 - t * 140)
  return `rgb(${r},${g},${b})`
}

function provinceId(englishName?: string): string | undefined {
  if (!englishName) return undefined
  const feature = (am5geodata_chinaLow as any).features?.find(
    (f: any) => f.properties.name === englishName,
  )
  return feature?.id
}

function disposeMap() {
  if (root) {
    root.dispose()
    root = null
    polygonSeries = null
  }
}

// 多个资源的省份分布：后端按 thread_ids 过滤，前端按省份聚合
function aggregate(lists: IpRow[][]): IpRow[] {
  const map = new Map<string, number>()
  for (const list of lists) {
    for (const r of list) {
      map.set(r.ip_location, (map.get(r.ip_location) || 0) + r.comment_count)
    }
  }
  return [...map.entries()].map(([ip_location, comment_count]) => ({
    thread_id: 'multi',
    ip_location,
    comment_count,
  }))
}

async function fetchRows(): Promise<IpRow[]> {
  const ids = selectedThreads.value.filter((v) => v)
  // 统一走聚合：不选 = 全量结果聚合，避免 v_ip_distribution 按「资源×省份」分组的重复省份
  const lists = ids.length
    ? await Promise.all(ids.map((id) => musicApi.ipDist([id])))
    : [await musicApi.ipDist()]
  rawRows.value = lists.flat()
  return aggregate(lists)
}

async function fetchPotential() {
  potential.value = await musicApi.concertPotential(selectedThreads.value)
}

onBeforeUnmount(() => {
  window.removeEventListener('resize', onWindowResize)
  if (resizeTimer) clearTimeout(resizeTimer)
  disposeMap()
})

// 窗口尺寸变化（含 Trae 预览切换）后重绘地图，保证画布与容器同步
let resizeTimer: ReturnType<typeof setTimeout> | null = null
function onWindowResize() {
  if (resizeTimer) clearTimeout(resizeTimer)
  resizeTimer = setTimeout(() => {
    if (root) renderMap()
  }, 250)
}

onMounted(async () => {
  window.addEventListener('resize', onWindowResize)
  filterStore.loadOptions()
  rows.value = await fetchRows()
  await fetchPotential()
  renderMap()
})

watch(selectedThreads, async () => {
  rows.value = await fetchRows()
  await fetchPotential()
  renderMap()
})

// 与后端 /api/ip-dist 逐字对应：省份分布视图 + 排除海外（选中资源时按 thread_id IN 过滤）
const ipDistSql = `-- 省份分布（选中资源时）
SELECT thread_id, ip_location, comment_count FROM v_ip_distribution
WHERE thread_id IN ('R_SO_4_190072', 'A_PL_7368188750') AND ip_location <> '海外';

-- 未选中资源时：全量
SELECT thread_id, ip_location, comment_count FROM v_ip_distribution
WHERE ip_location <> '海外';

-- 演唱会选址潜力榜（/api/concert-potential）：comment 表省份级 GROUP BY 直查
SELECT ip_location,
       COUNT(*)                      AS comment_count,
       COALESCE(SUM(liked_count), 0) AS liked_total,
       ROUND(AVG(sentiment_score), 4) AS avg_sentiment,
       ROUND(COALESCE(SUM(sentiment_score >= 0.2)
             / NULLIF(SUM(sentiment_score IS NOT NULL), 0), 0), 4) AS pos_ratio
FROM comment
WHERE ip_location IS NOT NULL AND ip_location <> '' AND ip_location <> '海外'
GROUP BY ip_location;`

// 与 schema.sql 视图定义逐字一致：按「资源 × 省份」聚合评论量
const ipViewSql = `CREATE VIEW v_ip_distribution AS
SELECT thread_id, ip_location, COUNT(*) AS comment_count
FROM comment
WHERE ip_location IS NOT NULL AND ip_location <> ''
GROUP BY thread_id, ip_location;`
</script>

<style lang="scss" scoped>
.ip-map {
  width: 100%;
  height: auto;
  min-height: 460px;
  flex: 1;
  min-width: 320px;
}

/* 左右分栏（<lg 自动堆叠） */
.split-layout {
  display: flex;
  align-items: stretch;
  gap: 16px;
}

.split-left {
  flex: 0 0 66.67%;
  min-width: 0;
  display: flex;
  // amCharts 画布是绝对定位的，容器变窄时尺寸可能未同步而溢出，
  // 裁剪掉溢出部分，避免压住拖拽条和右栏（并吃掉鼠标事件）
  overflow: hidden;

  :deep(section.widget) {
    flex: 1;
    display: flex;
    flex-direction: column;
    margin-bottom: 0;
  }

  // 卡片内容区纵向撑满，地图自动填充剩余高度，消除底部空白
  :deep(.widgetBody) {
    flex: 1;
    display: flex;
    flex-direction: column;
  }
}

.split-right {
  flex: 1;
  min-width: 0;
  display: flex;

  :deep(section.widget) {
    flex: 1;
    margin-bottom: 0;
  }

  // 行高略增，让 Top15 内容自然撑满卡片，底部不留大片空白
  :deep(.table-sm) {
    th,
    td {
      padding-top: 0.45rem;
      padding-bottom: 0.45rem;
    }
  }
}

@media (max-width: 991.98px) {
  .split-layout {
    flex-direction: column;
  }

  .split-left {
    flex-basis: auto;
  }
}

.potential-row {
  cursor: pointer;
}

.potential-row:hover {
  background: rgba(57, 121, 246, 0.06);
}

.province-detail {
  // 与玻璃卡片同源：底色随「玻璃拟态透明度」滑块缩放 + 磨砂（0 = 全透压壁纸）
  background: color-mix(in srgb, var(--input-bg, #3a382f)
      calc(var(--glass-alpha, 0.55) * 100%), transparent);
  -webkit-backdrop-filter: blur(calc(var(--glass-alpha, 0.55) * 26px)) saturate(150%);
  backdrop-filter: blur(calc(var(--glass-alpha, 0.55) * 26px)) saturate(150%);
  border-radius: 8px;
  padding: 8px 12px;

  table {
    margin-bottom: 0;
  }
}

.rank-chip {
  display: inline-grid;
  place-content: center;
  width: 20px;
  height: 20px;
  margin-right: 8px;
  border-radius: 7px;
  font-size: 11px;
  font-weight: 700;
  vertical-align: -4px;
}
.rank-bar {
  height: 6px;
  border-radius: 999px;
  background: rgba(120, 90, 70, 0.16);
  box-shadow: inset 0 1px 2px rgba(90, 60, 40, 0.14);
  overflow: hidden;
}
.rank-bar-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.5s ease;
}

</style>