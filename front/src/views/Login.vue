<template>
  <div class="login-wrapper">
    <el-card class="login-card">
      <h2>登录</h2>
      <el-form :model="form" label-width="70px">
        <el-form-item label="工号/学号">
          <el-input v-model="form.student_no" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" />
        </el-form-item>
        <el-button type="primary" style="width: 100%" @click="handleLogin">
          登录
        </el-button>
        <div class="tip">
          没有账号？<router-link to="/register">去注册</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'

const router = useRouter()
const userStore = useUserStore()
const form = reactive({ student_no: '', password: '' })

const handleLogin = async () => {
  if (!form.student_no || !form.password) {
    ElMessage.warning('请输入工号和密码')
    return
  }
  try {
    await userStore.login(form)
    ElMessage.success('登录成功')
    router.push('/courses')
  } catch (e) {
    ElMessage.error('登录失败，请检查工号密码')
  }
}
</script>

<style scoped>
.login-wrapper {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f2f3f5;
}
.login-card {
  width: 380px;
}
.tip {
  margin-top: 10px;
  text-align: center;
  font-size: 13px;
}
</style>