<template>
  <el-card>
    <template #header>
      <div class="header-bar">
        <span>我的课程</span>
        <div v-if="userStore.userInfo?.role !== 'teacher'">
          <el-input
            v-model="inviteCode"
            placeholder="输入邀请码加入课程"
            style="width: 200px; margin-right: 10px"
          />
          <el-button @click="handleJoin">加入课程</el-button>
        </div>
      </div>
    </template>

    <el-table :data="courses" v-loading="loading" empty-text="暂无课程">
      <el-table-column prop="name" label="名称" />
      <el-table-column prop="code" label="课程代码" width="120" />
      <el-table-column prop="description" label="简介" />
      <el-table-column prop="teacher_name" label="老师" />
      <el-table-column prop="invite_code" label="邀请码" width="120" />
      <el-table-column prop="student_count" label="人数" width="80" />
      <el-table-column label="操作" width="260">
        <template #default="{ row }">
          <el-button size="small" @click="goDetail(row.id)">详情</el-button>
          <el-button size="small" type="primary" @click="goSummary(row.id)">
            AI摘要
          </el-button>
          <el-button
            v-if="userStore.userInfo?.role === 'student'"
            size="small"
            type="danger"
            @click="handleLeave(row)"
          >
            退课
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCourses, joinCourse, leaveCourse } from '../api/course'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()
const courses = ref([])
const loading = ref(false)
const inviteCode = ref('')

const loadCourses = async () => {
  loading.value = true
  try {
    courses.value = await getCourses()
  } catch (e) {
    ElMessage.error('加载课程失败')
  } finally {
    loading.value = false
  }
}

const handleJoin = async () => {
  if (!inviteCode.value) {
    ElMessage.warning('请输入邀请码')
    return
  }
  try {
    await joinCourse(inviteCode.value)
    ElMessage.success('加入成功')
    inviteCode.value = ''
    loadCourses()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '加入失败')
  }
}

const handleLeave = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定退出课程《${row.name}》吗？`,
      '退课确认',
      { type: 'warning' }
    )
    await leaveCourse(row.id)
    ElMessage.success('已退课')
    loadCourses()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.detail || '退课失败')
    }
  }
}

const goDetail = (id) => router.push(`/courses/${id}`)
const goSummary = (id) => router.push({ path: '/ai/summary', query: { course: id } })

onMounted(loadCourses)
</script>

<style scoped>
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>