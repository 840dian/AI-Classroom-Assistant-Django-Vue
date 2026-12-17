<template>
  <div class="ai-wrapper">
    <div v-if="open" class="chat-panel">
      <div class="chat-header">
        <span>AI 教务助手</span>
        <el-button link @click="open = false">×</el-button>
      </div>
      <div class="chat-body" ref="bodyRef">
        <div v-if="!activeId" class="empty-tip">
          点击下方按钮开始对话
        </div>
        <div
          v-for="m in messages"
          :key="m.id"
          :class="['msg-row', m.role]"
        >
          <div class="bubble">{{ m.content }}</div>
        </div>
      </div>
      <div class="chat-footer">
        <el-button
          v-if="!activeId"
          type="primary"
          style="width: 100%"
          @click="startConversation"
        >
          新建对话
        </el-button>
        <template v-else>
          <el-input
            v-model="input"
            placeholder="问点什么..."
            @keyup.enter="handleSend"
          />
          <el-button type="primary" @click="handleSend">发送</el-button>
        </template>
      </div>
    </div>

    <div class="float-btn" @click="toggle">
      AI
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { createConversation, sendMessage, getConversationDetail } from '../api/chat'

const open = ref(false)
const activeId = ref(null)
const messages = ref([])
const input = ref('')
const bodyRef = ref(null)

const scrollBottom = async () => {
  await nextTick()
  if (bodyRef.value) {
    bodyRef.value.scrollTop = bodyRef.value.scrollHeight
  }
}

const toggle = () => {
  open.value = !open.value
}

const startConversation = async () => {
  try {
    const conv = await createConversation({ title: 'AI 助手会话' })
    activeId.value = conv.id
    messages.value = []
  } catch (e) {
    ElMessage.error('创建对话失败')
  }
}

const handleSend = async () => {
  const text = input.value.trim()
  if (!text || !activeId.value) return
  input.value = ''
  messages.value.push({ id: Date.now(), role: 'user', content: text })
  scrollBottom()

  try {
    const res = await sendMessage(activeId.value, text)
    messages.value.push(res.reply)
    scrollBottom()
  } catch (e) {
    ElMessage.error('AI 回复失败')
  }
}
</script>

<style scoped>
.ai-wrapper {
  position: fixed;
  right: 24px;
  bottom: 24px;
  z-index: 999;
}
.float-btn {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: #409eff;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  margin-left: auto;
}
.chat-panel {
  width: 360px;
  height: 500px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 6px 24px rgba(0, 0, 0, 0.15);
  display: flex;
  flex-direction: column;
  margin-bottom: 12px;
  overflow: hidden;
}
.chat-header {
  height: 44px;
  background: #409eff;
  color: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 12px;
}
.chat-body {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  background: #fafafa;
}
.empty-tip {
  text-align: center;
  color: #999;
  margin-top: 40px;
}
.msg-row {
  display: flex;
  margin-bottom: 8px;
}
.msg-row.user {
  justify-content: flex-end;
}
.bubble {
  max-width: 75%;
  padding: 8px 10px;
  border-radius: 8px;
  background: #e6f4ff;
  font-size: 13px;
  white-space: pre-wrap;
}
.msg-row.assistant .bubble {
  background: #f0f0f0;
}
.chat-footer {
  display: flex;
  gap: 8px;
  padding: 10px;
  border-top: 1px solid #eee;
}
</style>