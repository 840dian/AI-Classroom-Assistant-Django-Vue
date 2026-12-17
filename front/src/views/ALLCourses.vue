<template>
  <el-card>
    <template #header>
      <div class="header-bar">
        <span>全部开放课程</span>
        <div class="filters">
          <el-input
            v-model="keyword"
            placeholder="搜索课程名称或代码"
            clearable
            style="width: 220px; margin-right: 10px"
          />
          <el-select v-model="openFilter" style="width: 150px">
            <el-option label="全部课程" value="all" />
            <el-option label="开放抢课" value="open" />
            <el-option label="仅邀请码" value="closed" />
          </el-select>
        </div>
      </div>
    </template>

    <el-table :data="filteredCourses" v-loading="loading" empty-text="暂无匹配课程">
      <el-table-column prop="name" label="课程名称" />
      <el-table-column prop="code" label="课程代码" width="120" />

      <el-table-column label="教师" width="180">
        <template #default="{ row }">
          <span>{{ row.teacher_name }}</span>
          <el-button
            v-if="userStore.userInfo?.role === 'student'"
            size="small"
            @click="openContact(row)"
            style="margin-left: 6px"
          >
            联系老师
          </el-button>
        </template>
      </el-table-column>

      <el-table-column prop="description" label="简介" />
      <el-table-column label="时间段" width="220">
        <template #default="{ row }">
          <div v-for="s in row.schedules" :key="s.id">
            周{{ weekdayLabel(s.weekday) }} 第{{ s.start_period }}-{{ s.end_period }}节
          </div>
        </template>
      </el-table-column>
      <el-table-column label="选课方式" width="110">
        <template #default="{ row }">
          <el-tag :type="row.is_open ? 'success' : 'info'">
            {{ row.is_open ? '开放抢课' : '需邀请码' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="260">
        <template #default="{ row }">
          <el-button size="small" type="primary" @click="openAsk(row)">
            问 AI 课程内容
          </el-button>
          <template v-if="userStore.userInfo?.role === 'student'">
            <el-button
              v-if="row.is_open"
              size="small"
              type="success"
              @click="handleJoinOpen(row)"
            >
              直接选课
            </el-button>
            <el-button v-else size="small" @click="openInviteDialog(row)">
              输入邀请码
            </el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <!-- AI 问答弹窗 -->
    <el-dialog v-model="askVisible" :title="`咨询《${currentCourse?.name}》`" width="500px">
      <el-input
        v-model="question"
        type="textarea"
        :rows="3"
        placeholder="比如：这门课主要讲什么？"
      />
      <div v-if="answer" style="margin-top: 12px; white-space: pre-wrap">
        {{ answer }}
      </div>
      <template #footer>
        <el-button @click="askVisible = false">关闭</el-button>
        <el-button type="primary" :loading="asking" @click="handleAsk">提问</el-button>
      </template>
    </el-dialog>

    <!-- 邀请码弹窗 -->
    <el-dialog v-model="inviteVisible" title="输入邀请码加入课程" width="420px">
      <el-form label-width="90px">
        <el-form-item label="课程">
          <span>{{ currentCourse?.name }}</span>
        </el-form-item>
        <el-form-item label="邀请码">
          <el-input v-model="inviteCode" placeholder="请输入教师提供的邀请码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="inviteVisible = false">取消</el-button>
        <el-button type="primary" :loading="joining" @click="handleJoinByCode">
          加入课程
        </el-button>
      </template>
    </el-dialog>
  </el-card>

  <!-- 聊天弹窗放到 card 外面，teleported 保证层级，增加 m 安全判断 -->
  <el-dialog
    v-model="contactVisible"
    :title="`联系 ${contactTarget?.teacher_name}`"
    width="480px"
    teleported
  >
    <div
      ref="msgBoxRef"
      style="height: 260px; overflow-y: auto; border: 1px solid #eee; padding: 10px; background: #fafafa"
    >
      <!-- 用 template 包住 v-if，避免和 v-for 在同一元素（Vue3 v-if 优先级更高会导致 m 未定义） -->
      <template v-for="m in contactMessages" :key="m.id">
        <div
          v-if="m"
          style="margin-bottom: 8px"
          :style="{ textAlign: Number(m.sender) === Number(userStore.userInfo?.id) ? 'right' : 'left' }"
        >
          <span
            :style="{
              background: Number(m.sender) === Number(userStore.userInfo?.id) ? '#e6f4ff' : '#f0f0f0',
              padding: '4px 8px',
              borderRadius: '6px',
              display: 'inline-block'
            }"
          >
            {{ m.content }}
          </span>
        </div>
      </template>
    </div>
    <div style="display: flex; gap: 8px; margin-top: 10px">
      <el-input v-model="contactInput" placeholder="输入消息" @keyup.enter="sendContact" />
      <el-button type="primary" @click="sendContact">发送</el-button>
    </div>
  </el-dialog>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { getAllCourses, askCourse, askCourseStream, joinCourse } from '../api/course'
import { useUserStore } from '../stores/user'
import { sendDirectMessage, getDirectHistory } from '../api/chat'

const userStore = useUserStore()

// 聊天相关
const contactVisible = ref(false)
const contactTarget = ref(null)
const contactMessages = ref([])
const contactInput = ref('')
const msgBoxRef = ref(null)

const scrollToBottom = () => {
  nextTick(() => {
    if (msgBoxRef.value) {
      msgBoxRef.value.scrollTop = msgBoxRef.value.scrollHeight
    }
  })
}

const openContact = async (course) => {
  console.log('openContact 触发，course:', course)
  console.log('teacher id:', course.teacher)
  if (!course.teacher) {
    ElMessage.warning('该课程没有关联教师，无法发起聊天')
    return
  }
  contactTarget.value = course
  contactVisible.value = true
  try {
    const res = await getDirectHistory(course.teacher)
    console.log('历史返回结果：', res)
    // 数组校验 + 过滤空元素，防止 undefined 报错
    contactMessages.value = (Array.isArray(res) ? res : []).filter(Boolean)
    scrollToBottom()
  } catch (err) {
    console.error('加载聊天记录失败：', err)
    ElMessage.error('加载聊天记录失败')
  }
}

const sendContact = async () => {
  const text = contactInput.value.trim()
  if (!text || !contactTarget.value) return
  try {
    await sendDirectMessage({
      receiver_id: contactTarget.value.teacher,
      course_id: contactTarget.value.id,
      content: text
    })
    contactInput.value = ''
    const res = await getDirectHistory(contactTarget.value.teacher)
    contactMessages.value = (Array.isArray(res) ? res : []).filter(Boolean)
    scrollToBottom()
  } catch (err) {
    console.error('发送消息失败：', err)
    ElMessage.error('发送消息失败')
  }
}

// 课程列表
const courses = ref([])
const loading = ref(false)
const keyword = ref('')
const openFilter = ref('all')

// AI 提问
const askVisible = ref(false)
const currentCourse = ref(null)
const question = ref('')
const answer = ref('')
const asking = ref(false)

// 邀请码
const inviteVisible = ref(false)
const inviteCode = ref('')
const joining = ref(false)

const weekdayLabel = (d) => ['', '一', '二', '三', '四', '五', '六', '日'][d] || d

const filteredCourses = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  return courses.value.filter((c) => {
    const matchKw = !kw || c.name.toLowerCase().includes(kw) || c.code.toLowerCase().includes(kw)
    let matchFilter = true
    if (openFilter.value === 'open') matchFilter = c.is_open
    if (openFilter.value === 'closed') matchFilter = !c.is_open
    return matchKw && matchFilter
  })
})

const load = async () => {
  loading.value = true
  try {
    courses.value = await getAllCourses()
  } catch (e) {
    ElMessage.error('加载课程列表失败')
  } finally {
    loading.value = false
  }
}

const openAsk = (row) => {
  currentCourse.value = row
  question.value = ''
  answer.value = ''
  askVisible.value = true
}

const handleAsk = async () => {
  if (!question.value.trim()) {
    ElMessage.warning('请输入问题')
    return
  }
  asking.value = true
  answer.value = ''
  try {
    await askCourseStream(
      {
        course_id: currentCourse.value.id,
        question: question.value,
      },
      (chunk) => {
        answer.value += chunk
      },
      (fromCache) => {
        if (fromCache) {
          // 命中缓存加个标记，方便用户知道
        }
      },
      (err) => {
        ElMessage.error('AI 回答出错：' + err)
      }
    )
  } catch (e) {
    // 网络/鉴权层失败时降级走同步接口
    try {
      const res = await askCourse({
        course_id: currentCourse.value.id,
        question: question.value,
      })
      answer.value = res.answer
    } catch (_) {
      ElMessage.error('AI 提问失败')
    }
  } finally {
    asking.value = false
  }
}

const handleJoinOpen = async (row) => {
  try {
    await joinCourse({ course_id: row.id })
    ElMessage.success('选课成功')
    load()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '选课失败')
  }
}

const openInviteDialog = (row) => {
  currentCourse.value = row
  inviteCode.value = ''
  inviteVisible.value = true
}

const handleJoinByCode = async () => {
  if (!inviteCode.value.trim()) {
    ElMessage.warning('请输入邀请码')
    return
  }
  joining.value = true
  try {
    await joinCourse({ course_id: currentCourse.value.id, invite_code: inviteCode.value })
    ElMessage.success('加入成功')
    inviteVisible.value = false
    load()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '邀请码校验失败')
  } finally {
    joining.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.filters {
  display: flex;
  align-items: center;
}
</style>
