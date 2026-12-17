<template>
  <el-container style="padding: 20px">
    <el-card style="width: 100%">
      <template #header>
        <div class="header-bar">
          <span>AI 对话</span>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <div class="chat-layout">
        <div class="chat-sidebar">
          <el-button type="primary" style="width: 100%" @click="handleCreate">
            新建对话
          </el-button>
          <el-menu :default-active="String(activeId)" @select="selectConv">
            <el-menu-item
              v-for="c in conversations"
              :key="c.id"
              :index="String(c.id)"
            >
              {{ c.title || `对话 ${c.id}` }}
            </el-menu-item>
          </el-menu>
        </div>

        <div class="chat-main">
          <div class="messages">
            <div
              v-for="m in messages"
              :key="m.id"
              :class="['msg', m.role]"
            >
              <div class="bubble">{{ m.content }}</div>
            </div>
          </div>

          <div class="input-area">
            <el-input
              v-model="input"
              placeholder="输入问题，回车发送"
              @keyup.enter="handleSend"
            />
            <el-button type="primary" @click="handleSend">发送</el-button>
          </div>
        </div>
      </div>
    </el-card>
  </el-container>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  getConversations,
  createConversation,
  getConversationDetail,
  sendMessage,
} from '../api/chat'

const route = useRoute()
const conversations = ref([])
const activeId = ref(null)
const messages = ref([])
const input = ref('')

const loadConversations = async () => {
  conversations.value = await getConversations()
}

const selectConv = async (id) => {
  activeId.value = Number(id)
  const detail = await getConversationDetail(id)
  messages.value = detail.messages || []
}

const handleCreate = async () => {
  try {
    const conv = await createConversation({
      course: route.query.course ? Number(route.query.course) : null,
      title: '新对话',
    })
    await loadConversations()
    await selectConv(conv.id)
  } catch (e) {
    ElMessage.error('创建对话失败')
  }
}

const handleSend = async () => {
  if (!activeId.value) {
    ElMessage.warning('请先创建或选择对话')
    return
  }
  if (!input.value.trim()) return
  const text = input.value
  input.value = ''
  messages.value.push({ id: Date.now(), role: 'user', content: text })

  try {
    const res = await sendMessage(activeId.value, text)
    messages.value.push(res.reply)
  } catch (e) {
    ElMessage.error('AI 回复失败')
  }
}

onMounted(async () => {
  await loadConversations()
  if (conversations.value.length) {
    await selectConv(conversations.value[0].id)
  }
})
</script>

<style scoped>
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.chat-layout {
  display: flex;
  gap: 20px;
  height: 600px;
}
.chat-sidebar {
  width: 220px;
  border-right: 1px solid #eee;
  padding-right: 10px;
}
.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  background: #fafafa;
  border: 1px solid #eee;
}
.msg {
  display: flex;
  margin-bottom: 10px;
}
.msg.user {
  justify-content: flex-end;
}
.bubble {
  max-width: 70%;
  padding: 8px 12px;
  border-radius: 8px;
  background: #e6f4ff;
}
.msg.assistant .bubble {
  background: #f0f0f0;
}
.input-area {
  display: flex;
  gap: 10px;
  margin-top: 10px;
}
</style>