<template>
  <el-container style="padding: 20px">
    <el-card style="width: 100%">
      <template #header>
        <div class="header-bar">
          <span>AI 摘要任务</span>
          <el-button @click="$router.back()">返回</el-button>
        </div>
      </template>

      <el-form label-width="90px">
        <el-form-item label="课程ID">
          <el-input v-model="courseId" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input
            v-model="prompt"
            type="textarea"
            :rows="4"
            placeholder="输入需要总结的内容"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">
            提交任务
          </el-button>
        </el-form-item>
      </el-form>

      <el-divider />

      <div v-if="task">
        <el-tag :type="statusType">{{ task.status }}</el-tag>
        <div style="margin-top: 10px; white-space: pre-wrap">
          {{ task.result || '等待结果...' }}
        </div>
      </div>
    </el-card>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { createSummary, getSummary } from '../api/ai'

const route = useRoute()
const courseId = ref(route.query.course || '')
const prompt = ref('')
const submitting = ref(false)
const task = ref(null)
let timer = null

const statusType = computed(() => {
  const s = task.value?.status
  if (s === 'done') return 'success'
  if (s === 'failed') return 'danger'
  if (s === 'running') return 'warning'
  return 'info'
})

const poll = async (id) => {
  try {
    const data = await getSummary(id)
    task.value = data
    if (data.status === 'done' || data.status === 'failed') {
      clearInterval(timer)
      timer = null
    }
  } catch (e) {
    // ignore
  }
}

const handleSubmit = async () => {
  if (!courseId.value || !prompt.value) {
    ElMessage.warning('请填写课程ID和内容')
    return
  }
  submitting.value = true
  try {
    const data = await createSummary({
      course: Number(courseId.value),
      prompt: prompt.value,
    })
    task.value = data
    ElMessage.success('任务已提交')
    if (timer) clearInterval(timer)
    timer = setInterval(() => poll(data.id), 3000)
  } catch (e) {
    ElMessage.error('提交失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  // 可留空
})
</script>

<style scoped>
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>