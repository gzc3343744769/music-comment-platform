<template>
  <details class="sql-snippet" :open="defaultOpen">
    <summary>
      <i class="la la-database me-1" />
      <span
        v-if="opMeta"
        class="op-badge"
        :style="{ backgroundColor: opMeta.color }"
      >{{ op }}</span>
      <span class="op-label">{{ label }}</span>
    </summary>
    <pre class="mb-0"><code>{{ sql }}</code></pre>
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
  'SELECT': { cls: 'select', color: '#7f8b9c' },
  'VIEW': { cls: 'view', color: '#b08fc4' },
  'WITH RECURSIVE': { cls: 'recursive', color: '#d96f4e' },
  'INSERT': { cls: 'insert', color: '#8fae78' },
  'UPDATE': { cls: 'update', color: '#e8b04e' },
  'DELETE': { cls: 'delete', color: '#d01432' },
  'DDL': { cls: 'ddl', color: '#d97b72' },
}

const opMeta = computed(() => OP_META[props.op] ?? null)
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
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.04em;
      border-radius: 999px;
      color: #fff;
      background: #595d78;
    }

    .op-label {
      flex: 1;
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  pre {
    padding: 0.75rem;
    margin: 0;
    background: rgba(0, 0, 0, 0.35);
    overflow-x: auto;
    color: #b4b5bf;
    line-height: 1.5;
  }
}
</style>
