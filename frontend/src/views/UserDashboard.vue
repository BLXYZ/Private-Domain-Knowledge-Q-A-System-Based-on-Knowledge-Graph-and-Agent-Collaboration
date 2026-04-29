<template> 
  <div class="user-dashboard"> 
    <el-container> 
      <el-header class="header"> 
        <div class="header-content"> 
          <h2>👤 用户端 - 基于知识图谱与智能体协同的私域知识问答系统</h2> 
          <div class="user-info"> 
            <span>欢迎，{{ username }}</span> 
            <el-button type="danger" size="small" @click="handleLogout">登出</el-button> 
          </div> 
        </div> 
      </el-header> 
      <el-main> 
        <el-tabs v-model="activeTab" type="card" @tab-change="handleTabSelect"> 
          <el-tab-pane label="智能问答" name="chat"> 
            <el-card> 
              <template #header> 
                <div class="card-header"> 
                  <span>🤖 具备溯源能力的智能助手</span> 
                </div> 
              </template> 
              <div class="chat-config"> 
                <el-form :inline="true" size="default"> 
                  <el-form-item label="选择模型"> 
                    <el-select v-model="chatConfig.model" placeholder="请选择模型" style="width: 400px;"> 
                      <el-option-group label="在线模型"> 
                        <!-- 修复：兼容 name 和 model_name 字段 -->
                        <el-option v-for="model in onlineModels" :key="model.name || model.model_name" :label="model.display_name" :value="model.name || model.model_name"> 
                          <span class="model-label"> 
                            {{ model.display_name }} 
                            <el-tag size="small" type="info">在线</el-tag> 
                          </span> 
                        </el-option> 
                      </el-option-group> 
                      <el-option-group label="LoRA微调模型"> 
                        <el-option v-for="model in finetunedModels" :key="model.model_name || model.name" :label="model.display_name" :value="model.model_name || model.name"> 
                          <span class="model-label"> 
                            {{ model.display_name }} 
                            <el-tag size="small" type="success">LoRA</el-tag> 
                            <el-tag size="small" :type="getModelVersionType(model.version)"> 
                              v{{ model.version }} 
                            </el-tag> 
                          </span> 
                        </el-option> 
                      </el-option-group> 
                    </el-select> 
                  </el-form-item> 
                  <el-form-item label="系统提示词"> 
                    <el-input v-model="chatConfig.sysPrompt" style="width: 400px;" /> 
                  </el-form-item> 
                  <el-form-item label="历史消息"> 
                    <el-slider v-model="chatConfig.historyLen" :min="0" :max="10" style="width: 200px;" /> 
                  </el-form-item> 
                  <el-form-item label="Temperature"> 
                    <el-slider v-model="chatConfig.temperature" :min="0.01" :max="2.0" :step="0.01" style="width: 200px;" /> 
                  </el-form-item> 
                  <el-form-item label="Top P"> 
                    <el-slider v-model="chatConfig.topP" :min="0.01" :max="1.0" :step="0.01" style="width: 200px;" /> 
                  </el-form-item> 
                  <el-form-item label="Max Tokens"> 
                    <el-slider v-model="chatConfig.maxTokens" :min="64" :max="4096" :step="8" style="width: 200px;" /> 
                  </el-form-item> 
                </el-form> 
              </div> 
              <div class="chat-container"> 
                <div class="chat-messages" ref="chatMessagesRef"> 
                  <div v-for="(message, index) in messages" :key="index" :class="['message', message.role]"> 
                    <div class="message-content"> 
                      <div class="message-role">{{ message.role === 'user' ? '我' : 'AI助手' }}</div> 
                      <div v-if="message.thinking && message.thinking.length > 0" class="message-thinking"> 
                        <div class="thinking-header"> 
                          <el-icon class="thinking-icon"><Loading /></el-icon> 
                          <span>思考过程</span> 
                          <el-button size="small" text @click="message.showThinking = !message.showThinking" class="thinking-toggle" > 
                            {{ message.showThinking ? '收起' : '展开' }} 
                          </el-button> 
                        </div> 
                        <el-collapse-transition> 
                          <div v-show="message.showThinking" class="thinking-content"> 
                            <pre class="thinking-text">{{ message.thinking }}</pre> 
                          </div> 
                        </el-collapse-transition> 
                      </div> 
                      <div class="message-text">{{ message.content }}</div> 
                      <div v-if="message.sources && message.sources.length > 0" class="message-sources"> 
                        <div class="sources-title">📚 参考来源：</div> 
                        <div v-for="(source, idx) in message.sources" :key="idx" class="source-item"> 
                          {{ source }} 
                        </div> 
                      </div> 
                    </div> 
                  </div> 
                </div> 
                <div class="chat-input"> 
                  <el-form @submit.prevent="handleSend"> 
                    <el-row :gutter="10"> 
                      <el-col :span="4"> 
                        <el-upload ref="uploadRef" :auto-upload="false" :show-file-list="true" :limit="5" :on-change="handleFileChange" :on-remove="handleFileRemove" multiple > 
                          <el-button type="primary" :icon="Upload">上传文件</el-button> 
                          <template #tip> 
                            <div class="el-upload__tip">支持上传文档文件，智能体会优先使用文档内容回答</div> 
                          </template> 
                        </el-upload> 
                      </el-col> 
                      <el-col :span="16"> 
                        <el-input v-model="query" placeholder="请输入您的问题..." size="large" clearable @keyup.enter="handleSend" /> 
                      </el-col> 
                      <el-col :span="4"> 
                        <el-button type="primary" size="large" @click="handleSend" :loading="loading" style="width: 100%;">发送</el-button> 
                      </el-col> 
                    </el-row> 
                  </el-form> 
                </div> 
              </div> 
            </el-card> 
          </el-tab-pane> 
          
          <el-tab-pane label="知识源预览" name="preview"> 
            <el-card> 
              <template #header> 
                <div class="card-header"> <span>📄 知识源内容预览</span> <el-button type="primary" size="small" @click="loadKBList">刷新知识库列表</el-button></div> 
              </template> 
              <el-form :inline="true" size="default"> 
                <el-form-item label="选择知识库"><el-select v-model="previewKB" placeholder="请选择知识库" @change="loadFileList" style="width: 200px;"><el-option v-for="kb in kbList" :key="kb" :label="kb" :value="kb" /></el-select></el-form-item> 
                <el-form-item label="选择文件"><el-select v-model="previewFile" placeholder="请选择文件" style="width: 200px;"><el-option v-for="file in fileList" :key="file.file_name" :label="file.file_name" :value="file.file_name" /></el-select></el-form-item> 
                <el-form-item><el-button type="primary" @click="handlePreviewFile">预览文件内容</el-button></el-form-item> 
              </el-form> 
              <el-table :data="fileList" style="width: 100%" border><el-table-column prop="file_name" label="文件名" /><el-table-column prop="file_size" label="文件大小" /><el-table-column prop="upload_time" label="上传时间" /></el-table> 
              <div class="preview-content"><h3>文件内容预览</h3><el-input v-model="filePreview" type="textarea" :rows="40" placeholder="请选择文件并点击预览" readonly /></div> 
            </el-card> 
          </el-tab-pane> 
          
          <el-tab-pane label="知识图谱" name="graph" > 
            <el-card> 
              <template #header> <div class="card-header"> <span>🔗 知识关联可视化</span> <el-button type="primary" size="small" @click="loadKBList">刷新列表</el-button></div></template> 
              <el-form :inline="true" size="default"> 
                <el-form-item label="选择知识库" style="width: 400px;"><el-select v-model="graphKB" placeholder="请选择知识库"><el-option v-for="kb in kbList" :key="kb" :label="kb" :value="kb" /></el-select></el-form-item> 
                <el-form-item><el-button type="primary" @click="handleShowGraph">生成并查看图谱</el-button></el-form-item> 
              </el-form> 
              <div v-if="graphImage" class="graph-content"><el-image :src="graphImage" fit="contain" /></div> 
              <div v-else class="graph-placeholder"><el-empty description="请选择知识库并生成图谱" /></div> 
              <el-alert v-if="graphMessage" :title="graphMessage" :type="graphMessageType" :closable="false" style="margin-top: 20px;" /> 
            </el-card> 
          </el-tab-pane> 
          
          <el-tab-pane label="记忆管理" name="memory"> 
            <el-card> 
              <template #header> <div class="card-header"> <span>🧠 我的记忆</span> <el-button type="primary" size="small" @click="loadMemories">刷新</el-button></div></template> 
              <el-table :data="memories" style="width: 100%" border> 
                <el-table-column prop="id" label="ID" width="80" /><el-table-column prop="memory" label="记忆内容" /><el-table-column prop="timestamp" label="创建时间" width="180" /> 
                <el-table-column label="操作" width="150"><template #default="{ row }"><el-button size="small" type="danger" @click="handleDeleteMemory(row)">删除</el-button></template></el-table-column> 
              </el-table> 
            </el-card> 
          </el-tab-pane> 
          
          <el-tab-pane label="一致性测试" name="test"> 
            <el-card> 
              <template #header> <div class="card-header"> <span>🧪 模型回答一致性测试</span></div></template> 
              <el-alert title="ℹ️ 说明：测试模型回答的质量和一致性，包括忠实度、相关性等维度的评估。" type="info" :closable="false" show-icon style="margin-bottom: 25px;" /> 
              <el-card shadow="never" style="margin-bottom: 25px; background: linear-gradient(135deg, #f5f7fa 0%, #e4e8eb 100%);"> 
                <el-form :model="testForm" label-width="120px" style="max-width: 900px;"> 
                  <el-form-item label="选择知识库"><el-select v-model="testForm.kbName" placeholder="请选择知识库" style="width: 100%;" size="large"><el-option v-for="kb in kbList" :key="kb" :label="kb" :value="kb" /></el-select></el-form-item> 
                  <el-form-item label="测试问题"><el-input v-model="testForm.query" type="textarea" :rows="4" placeholder="请输入要测试的问题" size="large" /></el-form-item> 
                  <el-form-item><el-button type="primary" @click="handleTestAndAnalyze" :loading="testLoading" size="large" style="width: 200px;">🚀 开始测试</el-button><el-button @click="resetTestForm" size="large" style="width: 150px;">🔄 重置</el-button></el-form-item> 
                </el-form> 
              </el-card> 
              <div v-if="testResult" class="test-result"> 
                <el-divider content-position="left"><span style="font-size: 18px; font-weight: bold; color: #667eea;">📊 测试结果</span></el-divider> 
                <el-row :gutter="20" style="margin-bottom: 20px;">
                  <el-col :span="14"><el-card shadow="hover" class="result-card"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">📋 测试信息</span></div></template><div class="result-item"><span class="result-label">知识库：</span><el-tag type="primary" size="large" style="width: 220px; display: inline-block;">{{ testResult.kb_name }}</el-tag></div><div class="result-item"><span class="result-label">测试问题：</span><span class="result-value">{{ testResult.query }}</span></div></el-card></el-col>
                  <el-col :span="10"><el-card shadow="hover" class="result-card"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">📈 评估分数</span></div></template><div class="score-item"><span class="score-label">忠实度：</span><el-progress :percentage="testResult.scores.faithfulness_score * 100" :color="getScoreColor(testResult.scores.faithfulness_score)" :stroke-width="18" :text-inside="true" /></div><div class="score-item"><span class="score-label">相关性：</span><el-progress :percentage="testResult.scores.relevance_score * 100" :color="getScoreColor(testResult.scores.relevance_score)" :stroke-width="18" :text-inside="true" /></div></el-card></el-col> 
                </el-row> 
                <el-card shadow="hover" class="result-card" style="margin-bottom: 20px;"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">🤖 AI回答</span></div></template><div class="result-answer">{{ testResult.answer }}</div></el-card> 
                <el-row :gutter="20" style="margin-bottom: 20px;"> 
                  <el-col :span="12"><el-card v-if="testResult.contexts && testResult.contexts.length > 0" shadow="hover" class="result-card"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">📚 参考文档</span></div></template><div v-for="(context, idx) in testResult.contexts" :key="idx" class="context-item"><el-tag type="info" size="small">文档{{ idx + 1 }}</el-tag><div style="margin-top: 5px;">{{ context }}</div></div></el-card></el-col> 
                  <el-col :span="12"><el-card v-if="testResult.scores" shadow="hover" class="result-card"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">💡 评估理由</span></div></template><div class="score-reason"><div class="reason-item"><el-tag type="success" size="small">忠实度理由</el-tag><div style="margin-top: 5px;">{{ testResult.scores.faithfulness_reason }}</div></div><div class="reason-item" style="margin-top: 15px;"><el-tag type="warning" size="small">相关性理由</el-tag><div style="margin-top: 5px;">{{ testResult.scores.relevance_reason }}</div></div></div></el-card></el-col> 
                </el-row> 
                <el-card v-if="testResult.scores" shadow="hover" class="result-card radar-card"><template #header><div class="result-card-header"><span style="font-weight: bold; color: #667eea;">📊 评估雷达图</span></div></template><div ref="radarChartRef" style="width: 100%; height: 450px;"></div></el-card> 
              </div> 
              <el-empty v-else description="请填写测试信息并开始测试" :image-size="200" /> 
            </el-card> 
          </el-tab-pane> 
        </el-tabs> 
      </el-main> 
    </el-container> 
  </div> 
</template> 

<script> 
import { ref, reactive, onMounted, nextTick, onUnmounted } from 'vue' 
import { useRouter } from 'vue-router' 
import { ElMessage, ElMessageBox } from 'element-plus' 
import { Loading, Upload } from '@element-plus/icons-vue' 
import { authAPI, chatAPI, kbAPI, configAPI } from '../api' 
import * as echarts from 'echarts' 

export default { 
  name: 'UserDashboard', 
  components: { Loading, Upload }, 
  setup() { 
    const router = useRouter() 
    const username = ref(localStorage.getItem('username') || '') 
    const activeTab = ref('chat') 
    const query = ref('') 
    const loading = ref(false) 
    const messages = ref([]) 
    const chatMessagesRef = ref(null) 
    const radarChartRef = ref(null) 
    const uploadedFiles = ref([]) 
    
    const chatConfig = reactive({ 
      model: '', sysPrompt: '你是一个严格的知识库问答机器人', historyLen: 1, temperature: 0.01, topP: 0.5, maxTokens: 2048 
    }) 
    
    const availableModels = ref([]) 
    const onlineModels = ref([]) 
    const finetunedModels = ref([]) 
    
    const getModelVersionType = (version) => { 
      if (version && version.startsWith("v1")) return "primary" 
      if (version && version.startsWith("v2")) return "success" 
      return "info" 
    } 
    
    const loadModels = async () => { 
      try { 
        const response = await configAPI.getAvailableModels() 
        let allModels = [] 
        if (response.data?.models) allModels = response.data.models 
        else if (response.data) allModels = response.data 
        else if (response.models) allModels = response.models 
        
        // 修复：字段互相兜底，确保 name 和 model_name 都有值
        allModels = allModels.map(m => {
          const name = m.name || m.model_name || ''
          return { ...m, name: name, model_name: name }
        })

        onlineModels.value = allModels.filter(m => m.model_type === 'online') 
        finetunedModels.value = allModels.filter(m => m.model_type === 'lora') 
        
        if (allModels.length > 0) { 
          chatConfig.model = allModels[0].name || '' 
        } 
      } catch (error) { 
        console.error('加载模型失败:', error) 
        ElMessage.error('加载模型失败') 
      } 
    } 
    
    const testLoading = ref(false) 
    const testResult = ref(null) 
    const kbList = ref([]) 
    const fileList = ref([]) 
    const previewKB = ref('') 
    const previewFile = ref('') 
    const filePreview = ref('') 
    const graphKB = ref('') 
    const graphImage = ref('') 
    const graphMessage = ref('') 
    const graphMessageType = ref('info') 
    const testForm = reactive({ kbName: '', query: '' }) 
    const memories = ref([]) 
    
    const loadMemories = async () => { 
      try { 
        const res = await chatAPI.listMemories() 
        if (res.data.success) memories.value = res.data.memories || [] 
      } catch (err) { ElMessage.error('加载记忆失败') } 
    } 
    
    const handleDeleteMemory = async (row) => { 
      try { 
        await ElMessageBox.confirm('确定删除？') 
        await chatAPI.deleteMemory(row.id) 
        ElMessage.success('删除成功') 
        loadMemories() 
      } catch (e) { if (e !== 'cancel') ElMessage.error('删除失败') } 
    } 
    
    const handleTabSelect = (tab) => { 
      activeTab.value = tab 
      if (tab === 'chat' || tab === 'preview' || tab === 'graph') loadKBList() 
      else if (tab === 'memory') loadMemories() 
    } 
    
    const loadKBList = async () => { 
      try { 
        const res = await kbAPI.listKBs() 
        const kbs = res.data.knowledgebases || [] 
        kbList.value = kbs.map(kb => typeof kb === 'string' ? kb : kb.kb_name) 
      } catch (err) { ElMessage.error('加载知识库失败') } 
    } 
    
    const loadFileList = async () => { 
      if (!previewKB.value) return ElMessage.warning('请选知识库') 
      try { 
        const res = await kbAPI.listFiles(previewKB.value) 
        fileList.value = res.data || [] 
      } catch (e) { ElMessage.error('加载文件失败') } 
    } 
    
    const handlePreviewFile = async () => { 
      if (!previewKB.value || !previewFile.value) return ElMessage.warning('请选择') 
      try { 
        const res = await kbAPI.previewFile(previewKB.value, previewFile.value) 
        filePreview.value = res.data.preview || '无内容' 
      } catch (e) { ElMessage.error('预览失败') } 
    } 
    
    const handleShowGraph = async () => { 
      if (!graphKB.value) return ElMessage.warning('请选知识库') 
      ElMessage.info('生成中...') 
      try { 
        const res = await kbAPI.getGraphImage(graphKB.value) 
        if (res.data.type?.startsWith('image/')) { 
          graphImage.value = URL.createObjectURL(res.data) 
          graphMessage.value = '✅ 图谱成功' 
          graphMessageType.value = 'success' 
        } 
      } catch (e) { 
        graphMessage.value = '❌ 生成失败' 
        graphMessageType.value = 'error' 
      } 
    } 
    
    const handleTestAndAnalyze = async () => { 
      if (!testForm.kbName || !testForm.query.trim()) return ElMessage.warning('请填写完整') 
      testLoading.value = true 
      try { 
        const res = await chatAPI.testAndAnalyze(testForm.kbName, testForm.query) 
        testResult.value = res 
        ElMessage.success('测试完成') 
        await nextTick() 
        renderRadarChart() 
      } catch (e) { ElMessage.error('测试失败') } 
      finally { testLoading.value = false } 
    } 
    
    const resetTestForm = () => { testForm.kbName = ''; testForm.query = ''; testResult.value = null } 
    
    const getScoreColor = (score) => score >= 80 ? 'success' : score >= 60 ? 'warning' : 'exception' 
    
    let radarChart = null 
    const renderRadarChart = () => { 
      if (!testResult.value || !radarChartRef.value) return 
      if (radarChart) radarChart.dispose() 
      radarChart = echarts.init(radarChartRef.value) 
      const f = testResult.value.scores.faithfulness_score * 100 
      const r = testResult.value.scores.relevance_score * 100 
      radarChart.setOption({ 
        title: { text: 'RAG评估雷达图', left: 'center' }, tooltip: { trigger: 'axis' }, 
        radar: { indicator: [{name:'忠实度',max:100},{name:'相关性',max:100},{name:'准确性',max:100},{name:'完整性',max:100},{name:'清晰度',max:100}] }, 
        series: [{ type: 'radar', data: [{ value: [f, r, (f+r)/2, Math.min(f+10,100), Math.min(r+10,100)] }] }] 
      }) 
      window.addEventListener('resize', () => radarChart.resize()) 
    } 
    
    const scrollToBottom = () => { 
      if (chatMessagesRef.value) chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight 
    } 
    
    const handleLogout = async () => { 
      try { 
        await ElMessageBox.confirm('确定登出？') 
        await authAPI.logout() 
        localStorage.clear() 
        ElMessage.success('已登出') 
        router.push('/login') 
      } catch (e) {} 
    } 
    
    const handleFileChange = (f, list) => uploadedFiles.value = list.map(x => x.raw) 
    const handleFileRemove = (f, list) => uploadedFiles.value = list.map(x => x.raw) 
    
    const handleSend = async () => { 
      if (!query.value.trim()) return ElMessage.warning('请输入问题') 
      const user = localStorage.getItem('username') 
      if (!user) return ElMessage.warning('请登录') 
      
      messages.value.push({ role: 'user', content: query.value }) 
      const q = query.value 
      query.value = '' 
      await nextTick() 
      scrollToBottom() 
      loading.value = true 
      
      try { 
        const ai = { role: 'assistant', content: '', thinking: '', sources: [], showThinking: false } 
        messages.value.push(ai) 
        await nextTick() 
        scrollToBottom() 
        
        const isLora = finetunedModels.value.some(m => m.model_name === chatConfig.model) 
        
        const payload = { 
          model: chatConfig.model, 
          sys_prompt: chatConfig.sysPrompt, 
          history_len: chatConfig.historyLen, 
          temperature: chatConfig.temperature, 
          top_p: chatConfig.topP, 
          max_tokens: chatConfig.maxTokens, 
          use_local_lora: isLora, 
          current_username: user 
        } 
        
        // 【核心修复】：防止 kbList 为空导致传 undefined 给后端接口报错无反应
        const currentKB = kbList.value.length > 0 ? kbList.value[0] : "default_kb"

        await chatAPI.chat( 
          currentKB, q, payload, uploadedFiles.value, 
          (think) => { 
            const idx = messages.value.length - 1 
            messages.value[idx].thinking += think 
            nextTick(scrollToBottom) 
          }, 
          (ans) => { 
            const idx = messages.value.length - 1 
            messages.value[idx].content += ans 
            nextTick(scrollToBottom) 
          } 
        ) 
        uploadedFiles.value = [] 
      } catch (e) { 
        console.error("发送失败详情:", e) 
        ElMessage.error(`发送失败: ${e.message || '请检查网络或知识库配置'}`) 
        messages.value.pop() 
      } finally { 
        loading.value = false 
      } 
    } 
    
    onMounted(async () => { 
      await loadModels(); 
      loadKBList() 
    }) 
    
    onUnmounted(() => { 
      if (radarChart) radarChart.dispose() 
    }) 
    
    return { 
      username, activeTab, query, loading, messages, chatMessagesRef, radarChartRef, 
      chatConfig, availableModels, onlineModels, finetunedModels, getModelVersionType, 
      kbList, fileList, previewKB, previewFile, filePreview, 
      graphKB, graphImage, graphMessage, graphMessageType, 
      testForm, testLoading, testResult, getScoreColor, renderRadarChart, handleTestAndAnalyze, resetTestForm, 
      handleSend, scrollToBottom, handleLogout, loadKBList, loadFileList, handlePreviewFile, handleShowGraph, 
      memories, loadMemories, handleDeleteMemory, uploadedFiles, handleFileChange, handleFileRemove, handleTabSelect, Upload 
    } 
  } 
} 
</script> 

<style scoped> 
.user-dashboard { min-height: 100vh; background: #f5f7fa; font-size: 16px; } 
.header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 0; box-shadow: 0 2px 12px rgba(0,0,0,0.1); } 
.header-content { display: flex; justify-content: space-between; align-items: center; height: 70px; padding: 0 30px; } 
.header-content h2 { margin: 0; font-size: 22px; font-weight: 500; } 
.user-info { display: flex; align-items: center; gap: 20px; } 
.user-info span { font-size: 16px; } 
.el-main { padding: 30px; font-size: 16px; } 
.card-header { font-size: 20px; font-weight: bold; color: #333; } 
.chat-config { margin-bottom: 20px; padding: 20px; background: #f9f9f9; border-radius: 12px; } 
.chat-messages { flex: 1; overflow-y: auto; padding: 20px; background: #f9f9f9; border-radius: 12px; margin-bottom: 20px; min-height: 800px; max-height: 800px; } 
.message { margin-bottom: 20px; display: flex; } 
.message.user { justify-content: flex-end; } 
.message.assistant { justify-content: flex-start; } 
.message-content { max-width: 70%; padding: 16px 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); } 
.message.user .message-content { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; } 
.message.assistant .message-content { background: white; color: #333; } 
.message-role { font-size: 14px; font-weight: bold; margin-bottom: 10px; opacity: 0.9; } 
.message-text { font-size: 16px; line-height: 1.8; white-space: pre-wrap; word-break: break-word; } 
.message-thinking { margin: 15px 0; background: rgba(102,126,234,0.1); border: 1px solid rgba(102,126,234,0.3); border-radius: 8px; padding: 12px; } 
.thinking-header { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; color: #667eea; font-weight: 600; font-size: 14px; } 
.thinking-icon { animation: rotate 2s linear infinite; } 
@keyframes rotate { from { transform: rotate(0deg); } to { transform: rotate(360deg); } } 
.thinking-toggle { margin-left: auto; color: #667eea; } 
.thinking-content { background: rgba(255,255,255,0.8); border-radius: 6px; padding: 12px; margin-top: 8px; } 
.thinking-text { margin: 0; font-size: 13px; line-height: 1.6; color: #555; white-space: pre-wrap; word-break: break-word; font-family: 'Courier New', monospace; } 
.message-sources { margin-top: 15px; padding-top: 15px; border-top: 1px solid rgba(255,255,255,0.2); } 
.message.assistant .message-sources { border-top-color: #eee; } 
.sources-title { font-size: 14px; font-weight: bold; margin-bottom: 10px; } 
.source-item { font-size: 14px; padding: 8px 12px; background: rgba(255,255,255,0.1); border-radius: 6px; margin-bottom: 6px; } 
.message.user .source-item { background: rgba(255,255,255,0.2); } 
.chat-input { padding: 0 20px 20px; } 
.preview-content { margin-top: 20px; } 
.graph-content { margin-top: 20px; text-align: center; } 
.graph-placeholder { margin-top: 60px; } 
.test-result { margin-top: 20px; } 
.result-answer { background: #f9f9f9; padding: 20px; border-radius: 12px; white-space: pre-wrap; word-break: break-word; line-height: 1.8; font-size: 16px; } 
.result-card { border-radius: 12px; transition: all 0.3s ease; } 
.result-card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); } 
</style>
