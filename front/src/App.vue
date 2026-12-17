<template>
  <div class="app-layout" v-if="showLayout">
    <aside class="sidebar">
      <div class="logo">智能教务平台</div>
      <el-menu
        :default-active="$route.path"
        router
        background-color="#1f2d3d"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
      >
        <el-menu-item index="/courses">我的课程</el-menu-item>
        <el-menu-item index="/all-courses">全部课程</el-menu-item>
        <el-menu-item index="/timetable">我的课表</el-menu-item>
        <el-menu-item v-if="userStore.userInfo?.role === 'teacher'" index="/teacher-manage">
          课程管理
        </el-menu-item>
        <el-menu-item index="/messages"><span>我的消息</span><el-badge v-if="messageStore.unread > 0" :value="messageStore.unread" style="margin-left: 8px"/></el-menu-item>
      </el-menu>
      <div class="logout-area">
        <el-button type="danger" plain style="width: 100%" @click="handleLogout">
          退出登录
        </el-button>
      </div>
    </aside>

    <div class="main-container">
      <header class="top-bar">
        <span>欢迎，{{ userStore.userInfo?.username }}</span>
        <el-tag>{{ userStore.userInfo?.role === 'teacher' ? '教师' : '学生' }}</el-tag>
      </header>
      <main class="content-area">
        <router-view />
      </main>
    </div>

    <AiAssistant />
  </div>

  <router-view v-else />
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from './stores/user'
import AiAssistant from './components/AiAssistant.vue'
import { useMessageStore } from './stores/message'
const messageStore = useMessageStore()

onMounted(async () => {
  if (userStore.access && !userStore.userInfo) {
    await userStore.fetchMe()
  }
  if (userStore.access) {
    messageStore.refreshUnread()
    setInterval(() => messageStore.refreshUnread(), 15000)
  }
})

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const showLayout = computed(() => {
  return !['/login', '/register'].includes(route.path)
})

const handleLogout = () => {
  userStore.logout()
  router.push('/login')
}

onMounted(async () => {
  if (userStore.access && !userStore.userInfo) {
    await userStore.fetchMe()
  }
})
</script>

<style>
html, body, #app {
  margin: 0;
  padding: 0;
  height: 100%;
}
.app-layout {
  display: flex;
  height: 100vh;
}
.sidebar {
  width: 210px;
  background: #1f2d3d;
  display: flex;
  flex-direction: column;
}
.logo {
  color: #fff;
  font-size: 18px;
  font-weight: bold;
  padding: 20px 16px;
  border-bottom: 1px solid #334155;
}
.sidebar .el-menu {
  border-right: none;
  flex: 1;
}
.logout-area {
  padding: 16px;
}
.main-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f5f7fa;
}
.top-bar {
  height: 50px;
  background: #fff;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}
.content-area {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}
</style>