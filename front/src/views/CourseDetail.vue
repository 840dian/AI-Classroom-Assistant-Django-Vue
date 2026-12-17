<template>
  <el-container style="padding: 20px">
    <el-card style="width: 100%">
      <template #header>
        <div class="header-bar">
          <span>课程详情</span>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <el-descriptions v-if="course" :column="2" border>
        <el-descriptions-item label="名称">{{ course.name }}</el-descriptions-item>
        <el-descriptions-item label="课程代码">{{ course.code }}</el-descriptions-item>
        <el-descriptions-item label="老师">{{ course.teacher_name }}</el-descriptions-item>
        <el-descriptions-item label="邀请码">{{ course.invite_code }}</el-descriptions-item>
        <el-descriptions-item label="简介" :span="2">{{ course.description }}</el-descriptions-item>
        <el-descriptions-item label="人数">{{ course.student_count }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ course.created_at }}</el-descriptions-item>
      </el-descriptions>

      <div style="margin-top: 20px; display: flex; gap: 10px">
        <el-button type="primary" @click="goSummary">AI 摘要</el-button>
        <el-button @click="goChat">AI 对话</el-button>
        <el-button
          v-if="userStore.userInfo?.role === 'student'"
          type="success"
          @click="openContactTeacher"
        >
          联系老师
        </el-button>
      </div>
    </el-card>

    <!-- 联系老师私信弹窗 -->
    <el-dialog
      v-model="contactVisible"
      :title="`联系老师：${course?.teacher_name || ''}`"
      width="520px"
    >
      <div class="chat-box" ref="chatBoxRef">
        <div
          v-for="m in messages"
          :key="m.id"
          :class="['msg', m.sender === userStore.userInfo?.id ? 'me' : 'other']"
        >
          <div class="bubble">{{ m.content }}</div>
        </div>
        <div v-if="!messages.length" class="empty-tip">暂无消息，发送第一条吧</div>
      </div>

      <div style="display: flex; gap: 8px; margin-top: 12px">
        <el-input
          v-model="input"
          placeholder="输入消息，回车发送"
          @keyup.enter="handleSend"
        />
        <el-button type="primary" :loading="sending" @click="handleSend">发送</el-button>
      </div>
    </el-dialog>
  </el-container>
</template>

<script setup>
import { ref, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { getCourseDetail } from '../api/course'
import { sendDirectMessage, getDirectHistory } from '../api/chat'
import { useUserStore } from '../stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const course = ref(null)

const contactVisible = ref(false)
const messages = ref([])
const input = ref('')
const sending = ref(false)
const chatBoxRef = ref(null)

const scrollBottom = async () => {
  await nextTick()
  if (chatBoxRef.value) {
    chatBoxRef.value.scrollTop = chatBoxRef.value.scrollHeight
  }
}

const loadHistory = async () => {
  if (!course.value) return
  try {
    messages.value = await getDirectHistory(course.value.teacher)
    scrollBottom()
  } catch (e) {
    ElMessage.error('加载聊天记录失败')
  }
}

const openContactTeacher = async () => {
  if (!course.value) return
  contactVisible.value = true
  input.value = ''
  await loadHistory()
}

const handleSend = async () => {
  const text = input.value.trim()
  if (!text) return
  if (!course.value) return

  sending.value = true
  try {
    await sendDirectMessage({
      receiver_id: course.value.teacher,
      course_id: course.value.id,
      content: text,
    })
    input.value = ''
    await loadHistory()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '发送失败')
  } finally {
    sending.value = false
  }
}

const goSummary = () => {
  router.push({ path: '/ai/summary', query: { course: route.params.id } })
}
const goChat = () => {
  router.push({ path: '/chat', query: { course: route.params.id } })
}

onMounted(async () => {
  try {
    course.value = await getCourseDetail(route.params.id)
  } catch (e) {
    ElMessage.error('加载课程详情失败')
  }
})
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
.empty-tip {
  text-align: center;
  color: #999;
  margin-top: 100px;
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
  white-space: pre-wrap;
}
.msg.other .bubble {
  background: #f0f0f0;
}
</style>