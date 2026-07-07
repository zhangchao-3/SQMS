<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  title: {
    type: String,
    default: '',
  },
  columns: {
    type: Array,
    default: () => [],
  },
  rows: {
    type: Array,
    default: () => [],
  },
  total: {
    type: Number,
    default: 0,
  },
  pageSize: {
    type: Number,
    default: 10,
  },
  currentPage: {
    type: Number,
    default: 1,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  showPagination: {
    type: Boolean,
    default: false,
  },
  border: {
    type: Boolean,
    default: true,
  },
  stripe: {
    type: Boolean,
    default: true,
  },
})

const emit = defineEmits(['page-change', 'size-change'])

const internalPage = ref(props.currentPage)
const internalSize = ref(props.pageSize)

watch(() => props.currentPage, (val) => { internalPage.value = val })
watch(() => props.pageSize, (val) => { internalSize.value = val })

const paginationTotal = computed(() => props.total || props.rows.length)

function handleCurrentChange(page) {
  internalPage.value = page
  emit('page-change', page)
}

function handleSizeChange(size) {
  internalSize.value = size
  emit('size-change', size)
}
</script>

<template>
  <article class="panel-card table-card">
    <div class="panel-card__header">
      <h3>{{ title }}</h3>
      <p v-if="!showPagination">共 {{ rows.length }} 条数据</p>
    </div>

    <div class="table-card__wrap">
      <el-table
        v-loading="loading"
        :data="rows"
        :border="border"
        :stripe="stripe"
        class="table-card__table"
        style="width: 100%"
        :row-style="{ height: '0.92cm' }"
        :header-cell-style="{ background: '#f7f8fa', color: '#626b7c', fontWeight: 600 }"
      >
        <el-table-column
          v-for="column in columns"
          :key="column.key"
          :prop="column.key"
          :label="column.label"
          :width="column.width"
          :min-width="column.minWidth"
          :sortable="column.sortable"
          :fixed="column.fixed"
          :align="column.align || 'left'"
          show-overflow-tooltip
        >
          <template #default="{ row, $index }">
            <slot
              :name="`cell-${column.key}`"
              :row="row"
              :index="$index"
              :value="row[column.key]"
            >
              <span v-if="column.formatter">{{ column.formatter(row[column.key], row) }}</span>
              <span v-else>{{ row[column.key] }}</span>
            </slot>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div v-if="showPagination" class="table-card__pagination">
      <el-pagination
        :current-page="internalPage"
        :page-size="internalSize"
        :page-sizes="[10, 30, 50]"
        :total="paginationTotal"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @current-change="handleCurrentChange"
        @size-change="handleSizeChange"
      />
    </div>
  </article>
</template>

<style scoped>
.table-card {
  overflow: hidden;
}

.table-card__wrap {
  overflow-x: auto;
  max-height: 520px;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: #949fb1 transparent;
}

.table-card__wrap::-webkit-scrollbar {
  height: 10px;
}

.table-card__wrap::-webkit-scrollbar-track {
  background: #f1f5f9;
  border-radius: 5px;
}

.table-card__wrap::-webkit-scrollbar-thumb {
  background: #949fb1;
  border-radius: 5px;
  border: 2px solid #f1f5f9;
}

.table-card__wrap::-webkit-scrollbar-thumb:hover {
  background: #626b7c;
}

:deep(.table-card__table .el-table__cell) {
  padding-top: 8px;
  padding-bottom: 8px;
}

:deep(.table-card__table .cell) {
  line-height: 1.35;
}

.table-card__pagination {
  display: flex;
  justify-content: flex-end;
  padding: 16px 0 0;
  border-top: 1px solid #e5e7eb;
  margin-top: 12px;
}
</style>
