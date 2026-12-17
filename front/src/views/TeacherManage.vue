<template>
  <el-card>
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>教师课程管理</span>
        <el-button type="primary" @click="dialogVisible = true">新建课程</el-button>
      </div>
    </template>

    <el-table :data="courses">
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="code" label="课程代码" />
      <el-table-column prop="invite_code" label="邀请码" />
      <el-table-column label="开放抢课" width="160">
        <template #default="{ row }">
          <el-switch
            :model-value="row.is_open"
            @change="(val) => handleToggle(row, val)"
          />
          <div style="font-size: 12px; color: #999">
            {{ row.is_open ? '直接选课' : '需邀请码' }}
          </div>
        </template>
      </el-table-column>
      <el-table-column label="教材" width="180">
        <template #default="{ row }">
          <el-upload
            :show-file-list="false"
            :http-request="(opt) => handleUpload(row, opt)"
            accept=".pdf,.docx,.txt"
          >
            <el-button size="small">上传教材</el-button>
          </el-upload>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160">
        <template #default="{ row }">
          <el-button size="small" type="danger" @click="handleDelete(row)">
            删除课程
          </el-button>
          <el-button size="small" @click="goStudents(row)">学生</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" title="新建课程" width="600px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="课程代码">
          <el-input v-model="form.code" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="form.description" type="textarea" />
        </el-form-item>
        <el-form-item label="容量上限">
          <el-input-number v-model="form.max_students" :min="1" />
        </el-form-item>
        <el-form-item label="开放抢课">
          <el-switch v-model="form.is_open" />
          <span style="margin-left: 10px; font-size: 12px; color: #999">
            {{ form.is_open ? '学生可直接选课，无需邀请码' : '学生需输入邀请码加入' }}
          </span>
        </el-form-item>

        <el-divider>上课时间段（每段最多连续 3 节，且不能超过第 10 节）</el-divider>

        <div v-for="(slot, idx) in form.schedules" :key="idx" class="slot-row">
          <el-select v-model="slot.weekday" style="width: 100px">
            <el-option
              v-for="d in weekdayOptions"
              :key="d.value"
              :label="d.label"
              :value="d.value"
            />
          </el-select>

          <el-input-number
            v-model="slot.start_period"
            :min="1"
            :max="10"
            @change="() => adjustDuration(slot)"
          />
          <span>起</span>

          <el-input-number
            v-model="slot.duration"
            :min="1"
            :max="Math.min(3, 11 - slot.start_period)"
          />
          <span>节</span>

          <el-button
            type="danger"
            link
            :disabled="form.schedules.length <= 1"
            @click="form.schedules.splice(idx, 1)"
          >
            删除
          </el-button>
        </div>

        <el-button
          size="small"
          @click="form.schedules.push({ weekday: 1, start_period: 1, duration: 2 })"
        >
          添加时间段
        </el-button>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getCourses,
  createCourse,
  toggleCourseOpen,
  uploadMaterial,
  deleteCourse,
} from '../api/course'
import { useRouter } from 'vue-router'

const router = useRouter()
const goStudents = (row) => {
  router.push({ path: `/teacher/course/${row.id}/students`, query: { name: row.name } })
}

const weekdayOptions = [
  { value: 1, label: '周一' },
  { value: 2, label: '周二' },
  { value: 3, label: '周三' },
  { value: 4, label: '周四' },
  { value: 5, label: '周五' },
  { value: 6, label: '周六' },
  { value: 7, label: '周日' },
]

const courses = ref([])
const dialogVisible = ref(false)
const form = reactive({
  name: '',
  code: '',
  description: '',
  max_students: 50,
  is_open: true,
  schedules: [{ weekday: 1, start_period: 1, duration: 2 }],
})

const resetForm = () => {
  form.name = ''
  form.code = ''
  form.description = ''
  form.max_students = 50
  form.is_open = true
  form.schedules = [{ weekday: 1, start_period: 1, duration: 2 }]
}

const load = async () => {
  courses.value = await getCourses()
}

const adjustDuration = (slot) => {
  const maxDuration = Math.min(3, 11 - slot.start_period)
  if (slot.duration > maxDuration) {
    slot.duration = maxDuration
  }
}

const validateSchedules = () => {
  if (!form.schedules.length) {
    ElMessage.warning('至少需要添加一个上课时间段')
    return false
  }
  for (const s of form.schedules) {
    if (s.start_period < 1 || s.start_period > 10) {
      ElMessage.warning('开始节次必须在 1-10 之间')
      return false
    }
    if (s.duration < 1 || s.duration > 3) {
      ElMessage.warning('持续节数必须在 1-3 之间')
      return false
    }
    if (s.start_period + s.duration - 1 > 10) {
      ElMessage.warning(`周${s.weekday} 的课程超过了第 10 节`)
      return false
    }
  }
  return true
}

const handleCreate = async () => {
  if (!form.name.trim()) {
    ElMessage.warning('请填写课程名称')
    return
  }
  if (!form.code.trim()) {
    ElMessage.warning('请填写课程代码')
    return
  }
  if (!validateSchedules()) return

  try {
    await createCourse({
      name: form.name,
      code: form.code,
      description: form.description,
      max_students: form.max_students,
      is_open: form.is_open,
      schedules: form.schedules,
    })
    ElMessage.success('创建成功')
    dialogVisible.value = false
    resetForm()
    load()
  } catch (e) {
    const detail = e?.response?.data
    ElMessage.error(detail ? JSON.stringify(detail) : '创建失败，检查课程代码是否重复')
  }
}

const handleToggle = async (row, val) => {
  try {
    await toggleCourseOpen(row.id, val)
    row.is_open = val
    ElMessage.success(val ? '已开放抢课（无需邀请码）' : '已关闭抢课（需邀请码）')
  } catch (e) {
    ElMessage.error('更新失败')
  }
}

const handleUpload = async (row, option) => {
  const formData = new FormData()
  formData.append('file', option.file)
  formData.append('title', option.file.name)
  try {
    await uploadMaterial(row.id, formData)
    ElMessage.success('教材上传成功')
  } catch (e) {
    ElMessage.error('上传失败')
  }
}

const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定删除课程《${row.name}》吗？相关时间段、教材、选课记录也会一起删除。`,
      '删除确认',
      { type: 'warning' }
    )
    await deleteCourse(row.id)
    ElMessage.success('删除成功')
    load()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.detail || '删除失败')
    }
  }
}

onMounted(load)
</script>

<style scoped>
.slot-row {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}
</style>