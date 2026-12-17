<template>
  <el-card>
    <template #header>
      <div class="header-bar">
        <span>课程学生：{{ courseName }}</span>
        <el-button @click="$router.back()">返回</el-button>
      </div>
    </template>

    <el-table :data="students" empty-text="暂无学生">
      <el-table-column prop="student_no" label="学号" width="140" />
      <el-table-column prop="username" label="姓名" />
      <el-table-column prop="email" label="邮箱" />
      <el-table-column label="操作" width="220">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="openChat(row)">
            联系学生
          </el-button>
          <el-button size="small" type="danger" @click="handleRemove(row)">
            移除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="chatVisible" :title="`与 ${target?.username} 对话`" width="520px">
      <div class="chat-box">
        <div v-for="m in messages" :key="m.id" :class="['msg', m.sender === userStore.userInfo?.id ? 'me' : 'other']">
          <div class="bubble">{{ m.content }}</div>
        </div>
      </div>
      <div style="display: flex; gap: 8px; margin-top: 12px">
        <el-input v-model="input" placeholder="输入消息" @keyup.enter="handleSend" />
        <el-button type="primary" @click="handleSend">发送</el-button>
      </div>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCourseStudents, removeCourseStudent } from '../api/course'
import { sendDirectMessage, getDirectHistory } from '../api/chat'
import { useUserStore } from '../stores/user'

const route = useRoute()
const userStore = useUserStore()
const courseId = route.params.id
const courseName = ref(route.query.name || `课程 ${courseId}`)
const students = ref([])

const chatVisible = ref(false)
const target = ref(null)
const messages = ref([])
const input = ref('')

const load = async () => {
  try {
    students.value = await getCourseStudents(courseId)
  } catch (e) {
    ElMessage.error('加载学生失败')
  }
}

const handleRemove = async (row) => {
  try {
    await ElMessageBox.confirm(`确定将 ${row.username} 移出课程吗？`, '确认', { type: 'warning' })
    await removeCourseStudent(courseId, row.id)
    ElMessage.success('已移除')
    load()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('移除失败')
  }
}

const openChat = async (row) => {
  target.value = row
  chatVisible.value = true
  messages.value = await getDirectHistory(row.id)
}

const handleSend = async () => {
  const text = input.value.trim()
  if (!text) return
  await sendDirectMessage({
    receiver_id: target.value.id,
    content: text,
    course_id: Number(courseId),
  })
  input.value = ''
  messages.value = await getDirectHistory(target.value.id)
}

onMounted(load)
</script>

<style scoped>
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.chat-box {
  height: 300px;
  overflow-y: auto;
  border: 1px solid #eee;
  padding: 10px;
  background: #fafafa;
}
.msg {
  display: flex;
  margin-bottom: 8px;
}
.msg.me {
  justify-content: flex-end;
}
.bubble {
  max-width: 70%;
  padding: 6px 10px;
  border-radius: 8px;
  background: #e6f4ff;
}
.msg.other .bubble {
  background: #f0f0f0;
}
</style>