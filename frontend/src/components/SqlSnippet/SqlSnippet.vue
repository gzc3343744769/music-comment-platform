<template>
  <details class="sql-snippet" :open="defaultOpen">
    <summary>
      <i class="la la-database me-1" />
      <span
        v-if="opMeta"
        class="op-badge"
        :style="{ color: opMeta.color, borderColor: opMeta.color }"
      >{{ op }}</span>
      <span class="op-label" :title="label">{{ label }}</span>
      <i class="la la-angle-down op-chev" />
    </summary>
    <pre class="mb-0"><code v-html="highlighted" /></pre>
  </details>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  sql: string
  label?: string
  /** 操作类型徽标：SELECT / VIEW / WITH RECURSIVE / INSERT / UPDATE / DELETE / DDL */
  op?: string
  defaultOpen?: boolean
}>(), {
  label: '对应 SQL',
  op: '',
  defaultOpen: false,
})

// 操作类型 → 徽标 CSS 类与配色
const OP_META: Record<string, { cls: string; color: string }> = {
  'SELECT': { cls: 'select', color: '#1593ad' },
  'VIEW': { cls: 'view', color: '#9b8fd4' },
  'WITH RECURSIVE': { cls: 'recursive', color: '#d96f4e' },
  'INSERT': { cls: 'insert', color: '#4fb286' },
  'UPDATE': { cls: 'update', color: '#e8a94e' },
  'DELETE': { cls: 'delete', color: '#d95f6e' },
  'DDL': { cls: 'ddl', color: '#e88a68' },
}

const opMeta = computed(() => OP_META[props.op] ?? null)

// 轻量语法高亮（与 SQL 日志同色板）：注释弱灰、字符串暖黄、关键字浅桃
const highlighted = computed(() => {
  const esc = props.sql.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  return esc
    .replace(/(--[^^\n]*)/g, '<span class="sql-comment">$1</span>')
    .replace(/('[^']*')/g, '<span class="sql-string">$1</span>')
    .replace(/\b(SELECT|FROM|WHERE|JOIN|LEFT|RIGHT|INNER|ON|GROUP BY|ORDER BY|LIMIT|OFFSET|INSERT INTO|VALUES|UPDATE|SET|DELETE|CREATE|VIEW|WITH RECURSIVE|UNION ALL|AS|AND|OR|NOT|NULL|CASE|WHEN|THEN|ELSE|END|CALL|IN|LIKE|DESC|ASC)\b/g,
      '<span class="sql-kw">$1</span>')
})
</script>

<style lang="scss" scoped>
.sql-snippet {
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 6px;
  overflow: hidden;
  font-size: 0.8rem;

  summary {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 0.5rem 0.75rem;
    cursor: pointer;
    user-select: none;
    background: rgba(255, 255, 255, 0.04);
    color: inherit;
    font-weight: 600;

    .op-badge {
      flex-shrink: 0;
      padding: 1px 8px;
      font-size: 0.7rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      border-radius: 999px;
      border: 1px solid;
      background: rgba(255, 251, 247, 0.55);
    }

    .op-chev {
      flex-shrink: 0;
      opacity: 0.55;
      transition: transform 0.17s ease;
    }

    .op-label {
      flex: 1;
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &[open] .op-chev { transform: rotate(180deg); }

  pre {
    padding: 14px 16px;
    margin: 0;
    background: rgba(0, 0, 0, 0.35);
    overflow-x: auto;
    color: #b4b5bf;
    line-height: 1.65;

    :deep(.sql-kw) { color: #f0c0a8; font-weight: 600; }
    :deep(.sql-string) { color: #f2c879; }
    :deep(.sql-comment) { color: rgba(220, 200, 185, 0.55); font-style: italic; }
  }
}
</style>
