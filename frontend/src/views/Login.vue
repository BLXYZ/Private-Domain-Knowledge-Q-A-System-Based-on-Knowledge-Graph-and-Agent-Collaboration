<template>
  <div class="login-container">
    <div class="background-effects">
      <div class="floating-shape shape1"></div>
      <div class="floating-shape shape2"></div>
      <div class="floating-shape shape3"></div>
      <div class="floating-shape shape4"></div>
      <div class="particles">
        <span v-for="i in 20" :key="i" class="particle" :style="getParticleStyle(i)"></span>
      </div>
    </div>

    <div class="login-card">
      <div class="login-header">
        <div class="logo-area">
          <div class="logo-icon">🤖</div>
          <div class="logo-text">
            <h1>知识图谱与智能体协同</h1>
            <h2>私域知识问答系统</h2>
          </div>
        </div>
        <p class="subtitle">基于大语言模型的智能知识库问答平台</p>
      </div>

      <el-tabs v-model="activeTab" class="login-tabs" animated>
        <el-tab-pane>
          <template #label>
            <span class="tab-label">
              <el-icon><User /></el-icon>
              登录
            </span>
          </template>
          <el-form :model="loginForm" :rules="loginRules" ref="loginFormRef" class="login-form">
            <el-form-item prop="loginType">
              <el-radio-group v-model="loginForm.loginType" size="large" class="role-selector">
                <el-radio-button label="普通用户">
                  <span class="radio-content">
                    <span class="radio-icon">👤</span>
                    <span>普通用户</span>
                  </span>
                </el-radio-button>
                <el-radio-button label="管理员">
                  <span class="radio-content">
                    <span class="radio-icon">🔐</span>
                    <span>管理员</span>
                  </span>
                </el-radio-button>
              </el-radio-group>
            </el-form-item>

            <el-form-item prop="username">
              <div class="input-wrapper">
                <el-icon class="input-icon"><User /></el-icon>
                <el-input
                  v-model="loginForm.username"
                  placeholder="请输入用户名"
                  size="large"
                  clearable
                  class="custom-input"
                />
              </div>
            </el-form-item>

            <el-form-item prop="password">
              <div class="input-wrapper">
                <el-icon class="input-icon"><Lock /></el-icon>
                <el-input
                  v-model="loginForm.password"
                  type="password"
                  placeholder="请输入密码"
                  size="large"
                  show-password
                  class="custom-input"
                />
              </div>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                size="large"
                @click="handleLogin"
                :loading="loading"
                class="login-button"
              >
                <span v-if="!loading">🚀 立即登录</span>
                <span v-else>登录中...</span>
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <el-tab-pane>
          <template #label>
            <span class="tab-label">
              <el-icon><Edit /></el-icon>
              注册
            </span>
          </template>
          <el-alert
            title="普通用户可以自行注册账号，管理员账号需要由系统管理员创建"
            type="info"
            :closable="false"
            show-icon
            class="register-tip"
          />

          <el-form :model="registerForm" :rules="registerRules" ref="registerFormRef" class="login-form">
            <el-form-item prop="username">
              <div class="input-wrapper">
                <el-icon class="input-icon"><User /></el-icon>
                <el-input
                  v-model="registerForm.username"
                  placeholder="请输入用户名 (3-20个字符)"
                  size="large"
                  clearable
                  class="custom-input"
                />
              </div>
            </el-form-item>

            <el-form-item prop="password">
              <div class="input-wrapper">
                <el-icon class="input-icon"><Lock /></el-icon>
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  placeholder="请输入密码 (至少6位)"
                  size="large"
                  show-password
                  class="custom-input"
                />
              </div>
            </el-form-item>

            <el-form-item prop="confirmPassword">
              <div class="input-wrapper">
                <el-icon class="input-icon"><Lock /></el-icon>
                <el-input
                  v-model="registerForm.confirmPassword"
                  type="password"
                  placeholder="请确认密码"
                  size="large"
                  show-password
                  class="custom-input"
                />
              </div>
            </el-form-item>

            <el-form-item>
              <el-button
                type="success"
                size="large"
                @click="handleRegister"
                :loading="loading"
                class="login-button register-btn"
              >
                <span v-if="!loading">✨ 创建账号</span>
                <span v-else>注册中...</span>
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>
      </el-tabs>

      <div class="login-footer">
        <div class="feature-list">
          <div class="feature-item">
            <span class="feature-icon">📚</span>
            <span class="feature-text">知识库管理</span>
          </div>
          <div class="feature-item">
            <span class="feature-icon">🔍</span>
            <span class="feature-text">混合检索</span>
          </div>
          <div class="feature-item">
            <span class="feature-icon">🤖</span>
            <span class="feature-text">智能问答</span>
          </div>
          <div class="feature-item">
            <span class="feature-icon">🧠</span>
            <span class="feature-text">长期记忆</span>
          </div>
        </div>
      </div>
    </div>

    <div class="version-info">
      <span>Knowledge Graph Q&A System v1.0</span>
    </div>
  </div>
</template>

<script>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Edit } from '@element-plus/icons-vue'
import { authAPI } from '../api'

export default {
  name: 'Login',
  components: { User, Lock, Edit },
  setup() {
    const router = useRouter()
    const activeTab = ref('login')
    const loading = ref(false)
    const loginFormRef = ref(null)
    const registerFormRef = ref(null)

    const loginForm = reactive({
      loginType: '普通用户',
      username: '',
      password: ''
    })

    const registerForm = reactive({
      username: '',
      password: '',
      confirmPassword: ''
    })

    const loginRules = {
      loginType: [{ required: true, message: '请选择登录类型', trigger: 'change' }],
      username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
      password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
    }

    const registerRules = {
      username: [
        { required: true, message: '请输入用户名', trigger: 'blur' },
        { min: 3, max: 20, message: '用户名长度在 3 到 20 个字符', trigger: 'blur' }
      ],
      password: [
        { required: true, message: '请输入密码', trigger: 'blur' },
        { min: 6, message: '密码长度至少为 6 位', trigger: 'blur' }
      ],
      confirmPassword: [
        { required: true, message: '请确认密码', trigger: 'blur' },
        {
          validator: (rule, value, callback) => {
            if (value !== registerForm.password) {
              callback(new Error('两次输入的密码不一致'))
            } else {
              callback()
            }
          },
          trigger: 'blur'
        }
      ]
    }

    const getParticleStyle = (index) => {
      const size = Math.random() * 6 + 2
      const left = Math.random() * 100
      const delay = Math.random() * 20
      const duration = Math.random() * 20 + 15
      return {
        width: `${size}px`,
        height: `${size}px`,
        left: `${left}%`,
        animationDelay: `${delay}s`,
        animationDuration: `${duration}s`
      }
    }

    const handleLogin = async () => {
      if (!loginFormRef.value) return

      await loginFormRef.value.validate(async (valid) => {
        if (!valid) return

        loading.value = true
        try {
          const response = await authAPI.login(loginForm.username, loginForm.password)
          const { session_id, user } = response.data

          if (user.role === 'admin' && loginForm.loginType !== '管理员') {
            ElMessage.error('登录类型不匹配！请选择管理员登录')
            loading.value = false
            return
          }

          if (user.role === 'user' && loginForm.loginType !== '普通用户') {
            ElMessage.error('登录类型不匹配！请选择普通用户登录')
            loading.value = false
            return
          }

          localStorage.setItem('session_id', session_id)
          localStorage.setItem('user_role', user.role)
          localStorage.setItem('username', user.username)
          localStorage.setItem('user_id', user.id)

          ElMessage.success('登录成功！')

          if (user.role === 'admin') {
            router.push('/admin')
          } else {
            router.push('/user')
          }
        } catch (error) {
          ElMessage.error(error.response?.data?.detail || '登录失败')
        } finally {
          loading.value = false
        }
      })
    }

    const handleRegister = async () => {
      if (!registerFormRef.value) return

      await registerFormRef.value.validate(async (valid) => {
        if (!valid) return

        loading.value = true
        try {
          await authAPI.register(registerForm.username, registerForm.password)
          ElMessage.success('注册成功！请使用您的账号登录')
          activeTab.value = 'login'
          registerForm.username = ''
          registerForm.password = ''
          registerForm.confirmPassword = ''
        } catch (error) {
          ElMessage.error(error.response?.data?.detail || '注册失败')
        } finally {
          loading.value = false
        }
      })
    }

    return {
      activeTab,
      loading,
      loginFormRef,
      registerFormRef,
      loginForm,
      registerForm,
      loginRules,
      registerRules,
      handleLogin,
      handleRegister,
      getParticleStyle
    }
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
  padding: 20px;
  position: relative;
  overflow: hidden;
}

.background-effects {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}

.floating-shape {
  position: absolute;
  border-radius: 50%;
  opacity: 0.1;
  animation: float 20s ease-in-out infinite;
}

.shape1 {
  width: 400px;
  height: 400px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  top: -100px;
  right: -100px;
  animation-delay: 0s;
}

.shape2 {
  width: 300px;
  height: 300px;
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  bottom: -50px;
  left: -50px;
  animation-delay: -5s;
}

.shape3 {
  width: 200px;
  height: 200px;
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  top: 50%;
  left: 10%;
  animation-delay: -10s;
}

.shape4 {
  width: 150px;
  height: 150px;
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  bottom: 30%;
  right: 15%;
  animation-delay: -15s;
}

@keyframes float {
  0%, 100% {
    transform: translate(0, 0) rotate(0deg);
  }
  25% {
    transform: translate(30px, 30px) rotate(90deg);
  }
  50% {
    transform: translate(0, 60px) rotate(180deg);
  }
  75% {
    transform: translate(-30px, 30px) rotate(270deg);
  }
}

.particles {
  position: absolute;
  width: 100%;
  height: 100%;
}

.particle {
  position: absolute;
  background: rgba(255, 255, 255, 0.6);
  border-radius: 50%;
  animation: particleFloat linear infinite;
}

@keyframes particleFloat {
  0% {
    transform: translateY(100vh) scale(0);
    opacity: 0;
  }
  10% {
    opacity: 1;
  }
  90% {
    opacity: 1;
  }
  100% {
    transform: translateY(-100vh) scale(1);
    opacity: 0;
  }
}

.login-card {
  background: rgba(255, 255, 255, 0.95);
  border-radius: 24px;
  box-shadow: 0 25px 80px rgba(0, 0, 0, 0.4),
              0 0 0 1px rgba(255, 255, 255, 0.1) inset;
  width: 100%;
  max-width: 480px;
  padding: 40px;
  position: relative;
  z-index: 10;
  backdrop-filter: blur(20px);
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.logo-area {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
  margin-bottom: 12px;
}

.logo-icon {
  font-size: 48px;
  animation: bounce 2s ease-in-out infinite;
}

@keyframes bounce {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-10px);
  }
}

.logo-text h1 {
  font-size: 18px;
  color: #1a1a2e;
  margin: 0;
  font-weight: 600;
  line-height: 1.3;
}

.logo-text h2 {
  font-size: 22px;
  color: #667eea;
  margin: 4px 0 0 0;
  font-weight: 700;
}

.subtitle {
  color: #666;
  font-size: 13px;
  margin: 0;
}

.login-tabs {
  margin-bottom: 20px;
}

:deep(.el-tabs__header) {
  margin-bottom: 20px;
}

:deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background: linear-gradient(90deg, transparent, #ddd, transparent);
}

:deep(.el-tabs__item) {
  font-size: 16px;
  font-weight: 500;
  color: #666;
  height: 50px;
  line-height: 50px;
}

:deep(.el-tabs__item.is-active) {
  color: #667eea;
  font-weight: 600;
}

:deep(.el-tabs__active-bar) {
  height: 3px;
  background: linear-gradient(90deg, #667eea, #764ba2);
  border-radius: 3px;
}

.tab-label {
  display: flex;
  align-items: center;
  gap: 6px;
}

.login-form {
  padding: 10px 0;
}

.role-selector {
  width: 100%;
  display: flex;
}

.role-selector :deep(.el-radio-group) {
  width: 100%;
  display: flex;
  gap: 10px;
}

.role-selector :deep(.el-radio-button) {
  flex: 1;
}

.role-selector :deep(.el-radio-button__inner) {
  width: 100%;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  border-radius: 10px;
  border: 2px solid #e8e8e8;
  background: #fafafa;
  transition: all 0.3s ease;
}

.role-selector :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-color: #667eea;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.radio-content {
  display: flex;
  align-items: center;
  gap: 6px;
}

.radio-icon {
  font-size: 18px;
}

.input-wrapper {
  position: relative;
  width: 100%;
}

.input-icon {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 18px;
  color: #999;
  z-index: 1;
  transition: color 0.3s;
}

.input-wrapper :deep(.el-input__wrapper) {
  padding-left: 42px;
  height: 48px;
  border-radius: 12px;
  border: 2px solid #e8e8e8;
  background: #fafafa;
  transition: all 0.3s ease;
  box-shadow: none !important;
}

.input-wrapper :deep(.el-input__wrapper:hover) {
  border-color: #ccc;
}

.input-wrapper :deep(.el-input__wrapper.is-focus) {
  border-color: #667eea;
  background: #fff;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1) !important;
}

.input-wrapper :deep(.el-input__wrapper.is-focus) + .input-icon,
.input-wrapper :deep(.el-input__inner:focus) ~ .input-icon {
  color: #667eea;
}

.input-wrapper :deep(.el-input__inner) {
  font-size: 15px;
}

.register-tip {
  margin-bottom: 20px;
  border-radius: 10px;
  background: linear-gradient(135deg, rgba(102, 126, 234, 0.1), rgba(118, 75, 162, 0.1));
  border: 1px solid rgba(102, 126, 234, 0.2);
}

.register-tip :deep(.el-alert__title) {
  font-size: 13px;
}

.login-button {
  width: 100%;
  height: 50px;
  font-size: 16px;
  font-weight: 600;
  border-radius: 12px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  transition: all 0.3s ease;
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.login-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(102, 126, 234, 0.5);
}

.login-button:active {
  transform: translateY(0);
}

.register-btn {
  background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
  box-shadow: 0 4px 15px rgba(67, 233, 123, 0.4);
}

.register-btn:hover {
  box-shadow: 0 8px 25px rgba(67, 233, 123, 0.5);
}

.login-footer {
  margin-top: 25px;
  padding-top: 20px;
  border-top: 1px solid rgba(102, 126, 234, 0.1);
}

.feature-list {
  display: flex;
  justify-content: space-around;
  gap: 10px;
}

.feature-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px;
  border-radius: 10px;
  transition: all 0.3s ease;
  cursor: default;
}

.feature-item:hover {
  background: rgba(102, 126, 234, 0.05);
  transform: translateY(-3px);
}

.feature-icon {
  font-size: 24px;
}

.feature-text {
  font-size: 11px;
  color: #666;
  font-weight: 500;
}

.version-info {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  color: rgba(255, 255, 255, 0.4);
  font-size: 12px;
  z-index: 10;
}

:deep(.el-form-item) {
  margin-bottom: 20px;
}

:deep(.el-form-item__error) {
  font-size: 12px;
  padding-top: 4px;
}
</style>
