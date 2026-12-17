<template>
  <el-card>
    <template #header>我的课表</template>
    <el-table :data="rows" border>
      <el-table-column prop="period" label="节次" width="80" />
      <el-table-column v-for="d in days" :key="d.value" :label="d.label">
        <template #default="{ row }">
          <div v-for="c in getCell(d.value, row.period)" :key="c.id" class="cell-course">
            {{ c.name }}
          </div>
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { getCourses } from '../api/course'

const courses = ref([])
const days = [
  { value: 1, label: '周一' },
  { value: 2, label: '周二' },
  { value: 3, label: '周三' },
  { value: 4, label: '周四' },
  { value: 5, label: '周五' },
]
const periods = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

const rows = computed(() => periods.map((p) => ({ period: `第${p}节` })))

const getCell = (weekday, periodLabel) => {
  const period = Number(periodLabel.replace(/\D/g, ''))
  const result = []
  courses.value.forEach((c) => {
    ;(c.schedules || []).forEach((s) => {
      if (s.weekday === weekday && period >= s.start_period && period <= s.end_period) {
        result.push({ id: `${c.id}-${s.id}`, name: c.name })
      }
    })
  })
  return result
}

onMounted(async () => {
  courses.value = await getCourses()
})
</script>

<style scoped>
.cell-course {
  background: #e6f4ff;
  color: #409eff;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
  margin-bottom: 4px;
}
</style>