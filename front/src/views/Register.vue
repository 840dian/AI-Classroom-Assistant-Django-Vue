<template>
  <div class="login-wrapper">
    <el-card class="login-card">
      <h2>注册</h2>
      <el-form :model="form" label-width="70px">
        <el-form-item label="用户名">
          <el-input v-model="form.username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="学生" value="student" />
            <el-option label="老师" value="teacher" />
          </el-select>
        </el-form-item>
        <el-form-item label="学号/工号">
          <el-input v-model="form.student_no" />
        </el-form-item>
        <el-button type="primary" style="width: 100%" @click="handleRegister">
          注册
        </el-button>
        <div class="tip">
          已有账号？<router-link to="/login">去登录</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { register } from '../api/user'

const router = useRouter()
const form = reactive({ username: '', password: '', role: 'student', student_no:'', })

const handleRegister = async () => {
  if (!form.username || !form.password) {
    ElMessage.warning('请填写用户名和密码')
    return
  }
  try {
    await register(form)
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (e) {
    ElMessage.error('注册失败，用户名可能已存在')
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