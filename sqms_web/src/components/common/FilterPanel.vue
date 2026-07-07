<script setup>
import { ref, watch, toValue } from 'vue'

const props = defineProps({
  items: {
    type: Array,
    default: () => [],
  },
  actions: {
    type: Array,
    default: () => [],
  },
  showLabels: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['action', 'update:items'])

// 本地维护筛选值，支持双向绑定；toValue 解包 computed/ref
const localItems = ref(props.items.map(i => ({ ...i, options: toValue(i.options) || [] })))

watch(
  () => props.items,
  (val) => {
    val.forEach((item, i) => {
      if (localItems.value[i]) {
        localItems.value[i].value = item.value
        if (item.options) localItems.value[i].options = toValue(item.options) || []
      }
    })
  },
  { deep: true }
)

function updateItemValue(index, value) {
  localItems.value[index].value = value
  emit('update:items', localItems.value)
}

function handleAction(action) {
  emit('action', { ...action, filterValues: localItems.value })
}

function handleReset() {
  localItems.value.forEach((item) => {
    if (item.type === 'date') {
      item.value = item.defaultValue !== undefined ? item.defaultValue : null
    } else if (item.type === 'date-compare') {
      item.value = item.defaultValue !== undefined ? { ...item.defaultValue } : { op: '', date: '', range: [] }
    } else if (item.multiple) {
      item.value = item.defaultValue || []
    } else {
      item.value = item.defaultValue || ''
    }
  })
  emit('update:items', localItems.value)
  emit('action', { label: '重置', type: 'default', filterValues: localItems.value })
}
</script>

<template>
  <section class="page-filter filter-panel">
    <div class="filter-panel__items">
      <template v-for="(item, index) in localItems" :key="item.key || index">
        <div class="filter-panel__field">
          <span v-if="props.showLabels" class="filter-panel__label">{{ item.label }}</span>

        <!-- 下拉选择 -->
        <el-select
          v-if="item.type === 'select'"
          :model-value="item.value"
          :multiple="item.multiple"
          :collapse-tags="item.multiple"
          :collapse-tags-tooltip="item.multiple"
          :placeholder="props.showLabels ? `请选择` : item.label"
          style="width: 140px"
          @update:model-value="(val) => updateItemValue(index, val)"
        >
          <el-option
            v-for="opt in item.options"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>

        <!-- 日期选择（范围，两个分开） -->
        <template v-else-if="item.type === 'date' && item.dateType === 'daterange'">
          <el-date-picker
            :model-value="item.value ? item.value[0] : null"
            type="date"
            :placeholder="item.startPlaceholder || '开始日期'"
            :format="item.dateFormat || 'YYYY-MM-DD'"
            :value-format="item.valueFormat || 'YYYY-MM-DD'"
            style="width: 140px"
            @update:model-value="(val) => updateItemValue(index, [val, item.value ? item.value[1] : null])"
          />
          <span style="color: #949fb1; font-size: 12px;">~</span>
          <el-date-picker
            :model-value="item.value ? item.value[1] : null"
            type="date"
            :placeholder="item.endPlaceholder || '结束日期'"
            :format="item.dateFormat || 'YYYY-MM-DD'"
            :value-format="item.valueFormat || 'YYYY-MM-DD'"
            style="width: 140px"
            @update:model-value="(val) => updateItemValue(index, [item.value ? item.value[0] : null, val])"
          />
        </template>

        <!-- 日期比较（>/</介于） -->
        <template v-else-if="item.type === 'date-compare'">
          <el-select
            :model-value="item.value?.op || ''"
            placeholder="选择"
            style="width: 90px"
            @update:model-value="(val) => updateItemValue(index, { op: val, date: '', range: [] })"
          >
            <el-option v-for="opt in item.operatorOptions || []" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>

          <el-date-picker
            v-if="item.value?.op === 'between'"
            :model-value="item.value?.range || []"
            type="daterange"
            range-separator="至"
            :start-placeholder="item.startPlaceholder || '开始日期'"
            :end-placeholder="item.endPlaceholder || '结束日期'"
            :format="item.dateFormat || 'YYYY-MM-DD'"
            :value-format="item.valueFormat || 'YYYY-MM-DD'"
            :style="{ width: item.width || '260px' }"
            @update:model-value="(val) => updateItemValue(index, { ...(item.value || {}), range: val || [] })"
          />

          <el-date-picker
            v-else-if="item.value?.op"
            :model-value="item.value?.date || ''"
            type="date"
            :placeholder="item.placeholder || '选择日期'"
            :format="item.dateFormat || 'YYYY-MM-DD'"
            :value-format="item.valueFormat || 'YYYY-MM-DD'"
            :style="{ width: item.singleWidth || '180px' }"
            @update:model-value="(val) => updateItemValue(index, { ...(item.value || {}), date: val || '' })"
          />
        </template>

        <!-- 日期选择（单个） -->
        <el-date-picker
          v-else-if="item.type === 'date'"
          :model-value="item.value"
          :type="item.dateType || 'month'"
          :placeholder="props.showLabels ? '请选择' : item.label"
          :start-placeholder="item.startPlaceholder || '开始日期'"
          :end-placeholder="item.endPlaceholder || '结束日期'"
          :format="item.dateFormat || 'YYYY-MM'"
          :value-format="item.valueFormat || 'YYYY-MM'"
          :style="{ width: item.width || '160px' }"
          @update:model-value="(val) => updateItemValue(index, val)"
        />

        <!-- 输入框 -->
        <el-input
          v-else-if="item.type === 'input'"
          :model-value="item.value"
          :placeholder="props.showLabels ? '请输入' : item.label"
          clearable
          style="width: 140px"
          @update:model-value="(val) => updateItemValue(index, val)"
        >
          <template #prefix>
            <el-icon v-if="item.icon"><component :is="item.icon" /></el-icon>
          </template>
        </el-input>

        <!-- 默认：标签展示（兼容旧版） -->
        <div v-else class="filter-item">
          {{ item.label }}：{{ item.value }}
        </div>
        </div>
      </template>
    </div>

    <div class="filter-panel__actions">
      <template v-for="action in actions" :key="action.label">
        <el-button
          :type="action.type === 'primary' ? 'primary' : action.type === 'success' ? 'success' : 'default'"
          :icon="action.icon"
          @click="action.label === '重置' ? handleReset() : handleAction(action)"
        >
          {{ action.label }}
        </el-button>
      </template>
    </div>
  </section>
</template>

<style scoped>
.filter-panel {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  padding: 16px 32px;
  margin-top: -16px;
  background: #ffffff;
  border: 1px solid #e1e5ec;
  border-radius: 8px;
}

.filter-panel__items,
.filter-panel__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.filter-panel__actions {
  margin-left: auto;
}

.filter-panel__field {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-panel__label {
  font-size: 14px;
  font-weight: 600;
  color: #626b7c;
  white-space: nowrap;
}

.filter-item {
  padding: 8px 12px;
  border-radius: 4px;
  background: #f7f8fa;
  color: #626b7c;
  border: 1px solid #e1e5ec;
  font-size: 13px;
  font-weight: 500;
}
</style>
