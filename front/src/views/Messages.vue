<template>
  <el-card>
    <template #header>消息中心</template>

    <div class="msg-layout">
      <div class="conv-list">
        <div class="conv-title">最近消息</div>
        <div
          v-for="c in conversations"
          :key="c.user_id"
          :class="['conv-item', activeId === c.user_id ? 'active' : '']"
          @click="openConversation(c)"
        >
          <div class="avatar">{{ c.username?.slice(0, 1) }}</div>
          <div class="conv-info">
            <div class="conv-name">
              {{ c.username }}
              <el-tag size="small">{{ c.role === 'teacher' ? '教师' : '学生' }}</el-tag>
              <el-badge v-if="c.unread > 0" :value="c.unread" />
            </div>
            <div class="conv-last">{{ c.last_message }}</div>
          </div>
          <el-button
            link
            type="danger"
            size="small"
            @click.stop="handleDelete(c)"
          >
            删除
          </el-button>
        </div>
        <div v-if="!conversations.length" class="empty">暂无消息</div>
      </div>

      <div class="chat-panel">
        <div v-if="!activeId" class="empty-chat">
          <div>选择左侧联系人开始聊天</div>
        </div>
        <template v-else>
          <div class="chat-header">
            与 {{ activeUser?.username }} 的对话
          </div>
          <div class="chat-body" ref="bodyRef">
            <div
              v-for="m in messages"
              :key="m.id"
              :class="['msg', m.sender === userStore.userInfo?.id ? 'me' : 'other']"
            >
              <div class="bubble">{{ m.content }}</div>
            </div>
          </div>
          <div class="chat-footer">
            <el-input
              v-model="input"
              placeholder="输入消息，回车发送"
              @keyup.enter="handleSend"
            />
            <el-button type="primary" :loading="sending" @click="handleSend">
              发送
            </el-button>
          </div>
        </template>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, nextTick, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getDirectConversations,
  getDirectHistory,
  sendDirectMessage,
  deleteDirectConversation,
} from '../api/chat'
import { useUserStore } from '../stores/user'
import { useMessageStore } from '../stores/message'

const userStore = useUserStore()
const messageStore = useMessageStore()

const conversations = ref([])
const activeId = ref(null)
const activeUser = ref(null)
const messages = ref([])
const input = ref('')
const sending = ref(false)
const bodyRef = ref(null)

let timer = null

const scrollBottom = async () => {
  await nextTick()
  if (bodyRef.value) bodyRef.value.scrollTop = bodyRef.value.scrollHeight
}

const loadConversations = async () => {
  conversations.value = await getDirectConversations()
  messageStore.refreshUnread()
}

const openConversation = async (c) => {
  activeId.value = c.user_id
  activeUser.value = c
  input.value = ''
  messages.value = await getDirectHistory(c.user_id)
  c.unread = 0
  messageStore.refreshUnread()
  scrollBottom()
}

const handleSend = async () => {
  const text = input.value.trim()
  if (!text || !activeId.value) return
  sending.value = true
  try {
    await sendDirectMessage({
      receiver_id: activeId.value,
      content: text,
    })
    input.value = ''
    messages.value = await getDirectHistory(activeId.value)
    scrollBottom()
    loadConversations()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '发送失败')
  } finally {
    sending.value = false
  }
}

const handleDelete = async (c) => {
  try {
    await ElMessageBox.confirm(`确定删除与 ${c.username} 的会话吗？`, '确认', {
      type: 'warning',
    })
    await deleteDirectConversation(c.user_id)
    if (activeId.value === c.user_id) {
      activeId.value = null
      activeUser.value = null
      messages.value = []
    }
    ElMessage.success('已删除')
    loadConversations()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

onMounted(async () => {
  await loadConversations()
  timer = setInterval(() => {
    loadConversations()
    if (activeId.value) {
      getDirectHistory(activeId.value).then((data) => {
        if (data.length !== messages.value.length) {
          messages.value = data
          scrollBottom()
        }
      })
    }
  }, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.msg-layout {
  display: flex;
  height: 600px;
  border: 1px solid #eee;
}
.conv-list {
  width: 280px;
  border-right: 1px solid #eee;
  overflow-y: auto;
}
.conv-title {
  padding: 12px;
  font-weight: bold;
  border-bottom: 1px solid #eee;
}
.conv-item {
  display: flex;
  align-items: center;
  padding: 10px;
  cursor: pointer;
  border-bottom: 1px solid #f5f5f5;
}
.conv-item.active,
.conv-item:hover {
  background: #f0f7ff;
}
.avatar {
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 10px;
  font-weight: bold;
}
.conv-info {
  flex: 1;
  min-width: 0;
}
.conv-name {
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 6px;
}
.conv-last {
  font-size: 12px;
  color: #999;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
}
.empty-chat {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #999;
}
.chat-header {
  padding: 12px;
  border-bottom: 1px solid #eee;
  font-weight: bold;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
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
  white-space: pre-wrap;
}
.msg.other .bubble {
  background: #f0f0f0;
}
.chat-footer {
  display: flex;
  gap: 8px;
  padding: 10px;
  border-top: 1px solid #eee;
}
.empty {
  text-align: center;
  color: #999;
  margin-top: 40px;
}
</style>