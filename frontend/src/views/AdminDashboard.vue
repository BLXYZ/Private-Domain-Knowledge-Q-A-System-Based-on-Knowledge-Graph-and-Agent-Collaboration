<template>
  <div class="admin-dashboard">
    <el-container>
      <el-header class="header">
        <div class="header-content">
          <h2>👨‍💼 管理员端 - 系统管理平台</h2>
          <div class="user-info">
            <span>欢迎，{{ username }}</span>
            <el-button type="danger" size="small" @click="handleLogout">登出</el-button>
          </div>
        </div>
      </el-header>
      
      <el-container>
        <el-aside width="200px" class="sidebar">
          <el-menu
            :default-active="activeTab"
            @select="handleTabSelect"
            class="sidebar-menu"
          >
            <el-menu-item index="users">
              <el-icon><User /></el-icon>
              <span>用户管理</span>
            </el-menu-item>
            <el-menu-item index="knowledge">
              <el-icon><Document /></el-icon>
              <span>知识库管理</span>
            </el-menu-item>
            <el-menu-item index="preview">
              <el-icon><View /></el-icon>
              <span>知识源预览</span>
            </el-menu-item>
            <el-menu-item index="graph">
              <el-icon><Share /></el-icon>
              <span>知识图谱</span>
            </el-menu-item>
            <el-menu-item index="monitor">
              <el-icon><DataAnalysis /></el-icon>
              <span>系统监控</span>
            </el-menu-item>
            <el-menu-item index="memory">
              <el-icon><Document /></el-icon>
              <span>记忆管理</span>
            </el-menu-item>
            <el-menu-item index="config">
              <el-icon><Setting /></el-icon>
              <span>系统配置</span>
            </el-menu-item>
            <el-menu-item index="finetune">
              <el-icon><MagicStick /></el-icon>
              <span>模型微调</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        
        <el-main>
          <div v-show="activeTab === 'users'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>👥 用户与权限管理</span>
                  <el-button type="primary" size="small" @click="loadUsers">刷新</el-button>
                </div>
              </template>
              
              <el-alert title="ℹ️ 说明：管理员可以查看所有用户（包括密码）、修改用户角色、删除用户。普通用户请自行注册。" type="info" :closable="false" show-icon style="margin-bottom: 20px;" />
              
              <el-table :data="users" style="width: 100%" border>
                <el-table-column prop="id" label="ID" width="80" />
                <el-table-column prop="username" label="用户名" width="150" />
                <el-table-column prop="password" label="密码" width="150" />
                <el-table-column prop="role" label="角色" width="100">
                  <template #default="{ row }">
                    <el-tag :type="row.role === 'admin' ? 'danger' : 'success'">
                      {{ row.role === 'admin' ? '管理员' : '普通用户' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="is_active" label="状态" width="100">
                  <template #default="{ row }">
                    <el-tag :type="row.is_active ? 'success' : 'info'">
                      {{ row.is_active ? '激活' : '禁用' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="created_at" label="创建时间" width="180" />
                <el-table-column label="操作" width="200">
                  <template #default="{ row }">
                    <el-button size="small" @click="showUpdateRoleDialog(row)">修改角色</el-button>
                    <el-button size="small" type="danger" @click="handleDeleteUser(row.id)" :disabled="row.id === currentUserId">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>
          </div>
          
          <div v-show="activeTab === 'knowledge'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>🗂️ 知识库管理</span>
                  <el-button type="primary" size="small" @click="loadKBs">刷新</el-button>
                </div>
              </template>
              
              <el-form :model="kbForm" :rules="kbRules" ref="kbFormRef" label-width="100px" style="max-width: 600px; margin-bottom: 30px;">
                <el-form-item label="知识库名称" prop="kbName">
                  <el-input v-model="kbForm.kbName" placeholder="请输入知识库名称" />
                </el-form-item>
                <el-form-item label="知识库描述" prop="kbInfo">
                  <el-input v-model="kbForm.kbInfo" type="textarea" placeholder="请输入知识库描述" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="handleCreateKB">创建知识库</el-button>
                  <el-button @click="handleDeleteKB" type="danger">删除知识库</el-button>
                </el-form-item>
              </el-form>
              
              <el-divider />
              
              <div style="margin-bottom: 20px;">
                <h3>上传文档</h3>
                <el-form :model="uploadForm" label-width="120px">
                  <el-form-item label="选择知识库">
                    <el-select v-model="uploadForm.kbName" placeholder="请选择知识库" style="width: 100%;">
                      <el-option v-for="kb in kbList" :key="kb.kb_name" :label="kb.kb_name" :value="kb.kb_name" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="选择文件">
                    <el-upload
                      v-model:file-list="uploadForm.files"
                      :auto-upload="false"
                      multiple
                      :limit="10"
                    >
                      <el-button type="primary">选择文件</el-button>
                    </el-upload>
                  </el-form-item>
                  <el-form-item label="Chunk Size">
                    <el-input-number v-model="uploadForm.chunkSize" :min="1" :max="800" :step="1" />
                  </el-form-item>
                  <el-form-item label="Chunk Overlap">
                    <el-input-number v-model="uploadForm.chunkOverlap" :min="0" :max="400" :step="1" />
                  </el-form-item>
                  <el-form-item>
                    <el-button type="primary" @click="handleUpload" :loading="uploadLoading">上传并向量化</el-button>
                  </el-form-item>
                </el-form>
              </div>
              
              <el-divider />
              
              <div>
                <h3>知识库列表</h3>
                <el-table :data="kbList" style="width: 100%" border>
                  <el-table-column prop="kb_name" label="知识库名称" />
                  <el-table-column prop="kb_info" label="描述" />
                </el-table>
              </div>
            </el-card>
          </div>
          
          <div v-show="activeTab === 'preview'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>📄 知识源内容审计</span>
                  <el-button type="primary" size="small" @click="loadKBList">刷新知识库列表</el-button>
                </div>
              </template>
              
              <el-form :inline="true" size="default">
                <el-form-item label="选择知识库">
                  <el-select v-model="previewKB" placeholder="请选择知识库" @change="loadFileList" style="width: 200px;">
                    <el-option v-for="kb in kbList" :key="kb.kb_name" :label="kb.kb_name" :value="kb.kb_name" />
                  </el-select>
                </el-form-item>
                <el-form-item label="选择文件">
                  <el-select v-model="previewFile" placeholder="请选择文件" style="width: 250px;">
                    <el-option v-for="file in fileList" :key="file.file_name" :label="file.file_name" :value="file.file_name" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="handlePreviewFile">预览文件内容</el-button>
                  <el-button type="danger" @click="handleDeleteFile">删除选中文件</el-button>
                </el-form-item>
              </el-form>
              
              <el-table :data="fileList" style="width: 100%" border>
                <el-table-column prop="file_name" label="文件名" />
                <el-table-column prop="file_size" label="文件大小" />
                <el-table-column prop="upload_time" label="上传时间" />
              </el-table>
              
              <div class="preview-content">
                <h3>文件内容预览</h3>
                <el-input
                  v-model="filePreview"
                  type="textarea"
                  :rows="40"
                  placeholder="请选择文件并点击预览"
                  readonly
                />
              </div>
            </el-card>
          </div>
          
          <div v-show="activeTab === 'graph'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>🔗 知识关联可视化</span>
                  <el-button type="primary" size="small" @click="loadKBList">刷新列表</el-button>
                </div>
              </template>
              
              <el-form :inline="true" size="default">
                <el-form-item label="选择知识库">
                  <el-select v-model="graphKB" placeholder="请选择知识库" style="width: 200px;">
                    <el-option v-for="kb in kbList" :key="kb.kb_name" :label="kb.kb_name" :value="kb.kb_name" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="handleShowGraph">生成并查看图谱</el-button>
                </el-form-item>
              </el-form>
              
              <div v-if="graphImage" class="graph-content">
                <el-image :src="graphImage" fit="contain" />
              </div>
              <div v-else class="graph-placeholder">
                <el-empty description="请选择知识库并生成图谱" />
              </div>
              
              <el-alert v-if="graphMessage" :title="graphMessage" :type="graphMessageType" :closable="false" style="margin-top: 20px;" />
            </el-card>
          </div>
          
          <div v-show="activeTab === 'monitor'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>📊 系统使用统计</span>
                  <el-button type="primary" size="small" @click="handleRefreshStats">刷新统计</el-button>
                </div>
              </template>
              
              <div v-if="statsData" class="stats-container">
                <el-row :gutter="20">
                  <el-col :span="12">
                    <div class="stat-card">
                      <div class="stat-icon">📚</div>
                      <div class="stat-value">{{ statsData['知识库总数'] }}</div>
                      <div class="stat-label">知识库总数</div>
                    </div>
                  </el-col>
                  <el-col :span="12">
                    <div class="stat-card">
                      <div class="stat-icon">📄</div>
                      <div class="stat-value">{{ statsData['文件总数'] }}</div>
                      <div class="stat-label">文件总数</div>
                    </div>
                  </el-col>
                </el-row>
                
                <el-row :gutter="20">
                  <el-col :span="12">
                    <div class="stat-card">
                      <div class="stat-icon">📝</div>
                      <div class="stat-value">{{ statsData['简介总字数'] }}</div>
                      <div class="stat-label">简介总字数</div>
                    </div>
                  </el-col>
                  <el-col :span="12">
                    <div class="stat-card">
                      <div class="stat-icon">🔢</div>
                      <div class="stat-value">{{ statsData['向量库条目数'] }}</div>
                      <div class="stat-label">向量库条目数</div>
                    </div>
                  </el-col>
                </el-row>
              </div>
              
              <el-empty v-else description="点击刷新按钮加载统计数据" />
              
              <el-alert v-if="statsMessage" :title="statsMessage" :type="statsMessageType" :closable="false" style="margin-top: 20px;" />
            </el-card>
          </div>
          
          <div v-show="activeTab === 'memory'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>🧠 记忆管理</span>
                  <el-button type="primary" size="small" @click="loadAllMemories">刷新</el-button>
                </div>
              </template>
              
              <el-alert title="ℹ️ 说明：管理员可以查看所有用户的长期记忆，并可以删除任意记忆。" type="info" :closable="false" show-icon style="margin-bottom: 20px;" />
              
              <el-form :inline="true" size="default" style="margin-bottom: 20px;">
                <el-form-item label="选择用户">
                  <el-select v-model="selectedUsername" placeholder="请选择用户" @change="loadUserMemories" style="width: 200px;">
                    <el-option v-for="user in users" :key="user.id" :label="user.username" :value="user.username" />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="loadUserMemories">查看记忆</el-button>
                </el-form-item>
              </el-form>
              
              <el-table :data="userMemories" style="width: 100%" border v-if="selectedUsername">
                <el-table-column prop="id" label="ID" width="80" />
                <el-table-column prop="memory" label="记忆内容" />
                <el-table-column prop="timestamp" label="创建时间" width="180" />
                <el-table-column label="操作" width="150">
                  <template #default="{ row }">
                    <el-button size="small" type="danger" @click="handleDeleteMemoryAdmin(row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
              
              <el-empty v-else description="请先选择要查看的用户" />
            </el-card>
          </div>
          
          <div v-show="activeTab === 'config'" class="tab-content">
            <el-card>
              <template #header>
                <div class="card-header">
                  <span>⚙️ 系统配置</span>
                </div>
              </template>
              
              <el-tabs v-model="configTab" type="card">
                <el-tab-pane label="模型管理" name="models">
                  <div class="config-section">
                    <h3>📋 当前可用模型</h3>
                    <el-table :data="models" style="width: 100%" border>
                      <el-table-column label="模型类型" width="100">
                        <template #default="{ row }">
                          <el-tag :type="row.model_type === 'online' ? 'success' : 'warning'">
                            {{ row.model_type === 'online' ? '在线' : 'LoRA微调' }}
                          </el-tag>
                        </template>
                      </el-table-column>
                      <el-table-column label="模型名称" min-width="200">
                        <template #default="{ row }">
                          <span style="font-weight: 500;">{{ row.display_name }}</span>
                        </template>
                      </el-table-column>
                      <el-table-column label="基础模型" min-width="180">
                        <template #default="{ row }">
                          <span style="color: #666;">{{ row.base_model }}</span>
                        </template>
                      </el-table-column>
                      <el-table-column label="关联知识库" width="150">
                        <template #default="{ row }">
                          <span v-if="row.kb_name">{{ row.kb_name }}</span>
                          <span v-else style="color: #999;">-</span>
                        </template>
                      </el-table-column>
                      <el-table-column label="状态" width="80">
                        <template #default="{ row }">
                          <el-tag v-if="row.is_active" type="success" size="small">已激活</el-tag>
                          <el-tag v-else type="info" size="small">未激活</el-tag>
                        </template>
                      </el-table-column>
                      <el-table-column label="操作" width="100">
                        <template #default="{ row }">
                          <el-button v-if="row.model_type === 'online'" size="small" type="danger" @click="handleDeleteModel(row.model_name)">删除</el-button>
                          <el-button v-else size="small" type="primary" @click="handleActivateLoraModel(row)">激活</el-button>
                        </template>
                      </el-table-column>
                    </el-table>
                    
                    <el-divider />
                    
                    <h3>➕ 添加新模型</h3>
                    <el-form :inline="true" size="default">
                      <el-form-item label="模型名称">
                        <el-input v-model="newModelName" placeholder="请输入模型名称，例如：Qwen/Qwen2.5-7B-Instruct" style="width: 400px;" />
                      </el-form-item>
                      <el-form-item>
                        <el-button type="primary" @click="handleAddModel">添加模型</el-button>
                      </el-form-item>
                    </el-form>
                  </div>
                </el-tab-pane>
                
                <el-tab-pane label="API Key管理" name="apikeys">
                  <div class="config-section">
                    <h3>🔑 当前API Keys</h3>
                    <el-table :data="apiKeys" style="width: 100%" border>
                      <el-table-column prop="name" label="API名称" />
                      <el-table-column prop="key" label="API Key" :formatter="(row) => maskApiKey(row.key)" />
                      <el-table-column prop="baseUrl" label="Base URL" />
                      <el-table-column label="操作" width="150">
                        <template #default="{ row }">
                          <el-button size="small" type="danger" @click="handleDeleteApiKey(row)">删除</el-button>
                        </template>
                      </el-table-column>
                    </el-table>
                    
                    <el-divider />
                    
                    <h3>➕ 添加新API Key</h3>
                    <el-form :model="newApiKeyForm" label-width="120px" style="max-width: 600px;">
                      <el-form-item label="API名称">
                        <el-input v-model="newApiKeyForm.name" placeholder="请输入API名称" />
                      </el-form-item>
                      <el-form-item label="API Key">
                        <el-input v-model="newApiKeyForm.key" type="password" show-password placeholder="请输入API Key" />
                      </el-form-item>
                      <el-form-item label="Base URL">
                        <el-input v-model="newApiKeyForm.baseUrl" placeholder="请输入Base URL" />
                      </el-form-item>
                      <el-form-item>
                        <el-button type="primary" @click="handleAddApiKey">添加API Key</el-button>
                        <el-button @click="resetApiKeyForm">重置</el-button>
                      </el-form-item>
                    </el-form>
                  </div>
                </el-tab-pane>
              </el-tabs>
              
              <el-alert title="ℹ️ 注意：修改配置后需要重启后端服务才能生效。" type="warning" :closable="false" show-icon />
            </el-card>
          </div>
          
          <div v-show="activeTab === 'finetune'" class="tab-content">
                <el-card>
                  <template #header>
                    <div class="card-header">
                      <span>🧠 模型微调管理</span>
                    </div>
                  </template>
                  
                  <el-divider>已微调的模型</el-divider>
                  <el-table :data="loraModels" border>
                    <el-table-column prop="display_name" label="模型名称" />
                    <el-table-column prop="kb_name" label="知识库" />
                    <el-table-column prop="version" label="版本" />
                    <el-table-column prop="status" label="状态">
                      <template #default="{ row }">
                        <el-tag :type="row.status === 'ready' ? 'success' : 'warning'" size="small">
                          {{ row.status === 'ready' ? '就绪' : '训练中' }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column prop="created_at" label="创建时间" />
                    <el-table-column prop="is_active" label="状态">
                      <template #default="{ row }">
                        <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                          {{ row.is_active ? '已激活' : '未激活' }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column label="操作" width="200">
                      <template #default="{ row }">
                        <el-button 
                          size="small" 
                          @click="handleActivateLoraModel(row)"
                          :disabled="row.status !== 'ready' || row.is_active">
                          激活
                        </el-button>
                        <el-button 
                          size="small" 
                          type="danger" 
                          @click="handleDeleteLoraModel(row)">
                          删除
                        </el-button>
                      </template>
                    </el-table-column>
                  </el-table>
                  
                  <el-divider>创建新微调模型</el-divider>
                  <el-form :model="finetuneForm" label-width="140px">
                    <el-form-item label="选择知识库">
                      <el-select v-model="finetuneForm.kbName" placeholder="请选择要微调的知识库">
                        <el-option 
                          v-for="kb in kbList" 
                          :key="kb.kb_name" 
                          :label="kb.kb_name" 
                          :value="kb.kb_name" />
                      </el-select>
                    </el-form-item>
                    
                    <el-form-item label="模型名称">
                      <el-input 
                        v-model="finetuneForm.modelName" 
                        placeholder="例如：product-manual-v1.0" />
                    </el-form-item>
                    
                    <el-divider>训练参数</el-divider>
                    
                    <el-form-item label="训练轮数">
                      <el-input-number 
                        v-model="finetuneForm.epochs" 
                        :min="1" 
                        :max="10" 
                        :step="1" />
                      <span class="param-hint">建议3-5轮</span>
                    </el-form-item>
                    
                    <el-form-item label="学习率">
                      <el-input-number 
                        v-model="finetuneForm.learningRate" 
                        :min="1e-5" 
                        :max="1e-3" 
                        :step="1e-5" />
                      <span class="param-hint">建议2e-4</span>
                    </el-form-item>
                    
                    <el-divider>LoRA参数</el-divider>
                    
                    <el-form-item label="LoRA秩 (r)">
                      <el-input-number 
                        v-model="finetuneForm.loraR" 
                        :min="4" 
                        :max="64" 
                        :step="4" />
                      <span class="param-hint">越小参数越少，建议8-16</span>
                    </el-form-item>
                    
                    <el-form-item label="LoRA Alpha">
                      <el-input-number 
                        v-model="finetuneForm.loraAlpha" 
                        :min="8" 
                        :max="64" 
                        :step="8" />
                      <span class="param-hint">建议16-32</span>
                    </el-form-item>
                    
                    <el-form-item label="LoRA Dropout">
                      <el-input-number 
                        v-model="finetuneForm.loraDropout" 
                        :min="0.0" 
                        :max="0.2" 
                        :step="0.01" />
                      <span class="param-hint">建议0.05-0.1</span>
                    </el-form-item>
                    
                    <el-form-item>
                      <el-button 
                        type="primary" 
                        @click="handleStartFinetune"
                        :loading="training">
                        开始LoRA微调
                      </el-button>
                    </el-form-item>
                  </el-form>
                  
                  <el-divider v-if="trainingProgress">训练进度</el-divider>
                  <div v-if="trainingProgress" class="training-progress">
                    <el-progress 
                      :percentage="trainingProgress.percentage" 
                      :status="trainingProgress.status" />
                    <p>{{ trainingProgress.message }}</p>
                  </div>
                </el-card>
              </div>
        </el-main>
      </el-container>
    </el-container>
    
    <el-dialog v-model="updateRoleDialogVisible" title="修改用户角色" width="400px">
      <el-form :model="updateRoleForm" label-width="80px">
        <el-form-item label="用户ID">
          <el-input v-model="updateRoleForm.userId" disabled />
        </el-form-item>
        <el-form-item label="新角色">
          <el-radio-group v-model="updateRoleForm.newRole">
            <el-radio value="user">普通用户</el-radio>
            <el-radio value="admin">管理员</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="updateRoleDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleUpdateRole">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { User, Document, View, Share, DataAnalysis, Setting, MagicStick } from '@element-plus/icons-vue'
import { authAPI, userAPI, kbAPI, chatAPI, configAPI } from '../api'

export default {
  name: 'AdminDashboard',
  components: { User, Document, View, Share, DataAnalysis, Setting, MagicStick },
  setup() {
    const router = useRouter()
    const username = ref(localStorage.getItem('username') || '')
    const activeTab = ref('users')
    const currentUserId = ref(null)
    
    const users = ref([])
    const kbList = ref([])
    const fileList = ref([])
    
    const kbFormRef = ref(null)
    const kbForm = reactive({
      kbName: '',
      kbInfo: ''
    })
    
    const kbRules = {
      kbName: [{ required: true, message: '请输入知识库名称', trigger: 'blur' }],
      kbInfo: [{ required: true, message: '请输入知识库描述', trigger: 'blur' }]
    }
    
    const uploadForm = reactive({
      kbName: '',
      files: [],
      chunkSize: 128,
      chunkOverlap: 20
    })
    
    const uploadLoading = ref(false)
    
    const updateRoleDialogVisible = ref(false)
    const updateRoleForm = reactive({
      userId: null,
      newRole: 'user'
    })
    
    const previewKB = ref('')
    const previewFile = ref('')
    const filePreview = ref('')
    
    const graphKB = ref('')
    const graphImage = ref('')
    const graphMessage = ref('')
    const graphMessageType = ref('info')
    
    const statsData = ref(null)
    const statsMessage = ref('')
    const statsMessageType = ref('info')
    
    const configTab = ref('models')
    const models = ref([])
    
    const finetuneTab = ref('lora_models')
    const loraModels = ref([])
    const finetuneForm = reactive({
      kbName: '',
      modelName: '',
      epochs: 3,
      learningRate: 2e-4,
      loraR: 8,
      loraAlpha: 16,
      loraDropout: 0.05
    })
    const training = ref(false)
    const trainingProgress = ref(null)
    const newModelName = ref('')
    let refreshTimer = null
    
    const apiKeys = ref([
      { name: '默认API', key: 'sk-xxxxxxxxxxxxxxxxxxxx', baseUrl: 'https://api.siliconflow.cn/v1' }
    ])
    const newApiKeyForm = reactive({
      name: '',
      key: '',
      baseUrl: ''
    })
    
    const allMemories = ref([])
    const selectedUsername = ref('')
    const userMemories = ref([])
    
    const loadAllMemories = async () => {
      try {
        const response = await chatAPI.listAllMemories()
        if (response.data.success) {
          allMemories.value = response.data.memories || []
        }
      } catch (error) {
        console.error('加载所有记忆失败:', error)
        ElMessage.error('加载记忆失败')
      }
    }
    
    const loadUserMemories = async () => {
      if (!selectedUsername.value) {
        ElMessage.warning('请先选择用户')
        return
      }
      
      try {
        const response = await chatAPI.listAllMemories()
        if (response.data.success) {
          const allMems = response.data.memories || []
          userMemories.value = allMems.filter(m => m.username === selectedUsername.value)
        }
      } catch (error) {
        console.error('加载用户记忆失败:', error)
        ElMessage.error('加载用户记忆失败')
      }
    }
    
    const handleDeleteMemoryAdmin = async (row) => {
      try {
        await ElMessageBox.confirm(`确定要删除用户 ${row.username} 的这条记忆吗？`, '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await chatAPI.deleteMemoryAdmin(row.id)
        ElMessage.success('记忆删除成功')
        loadUserMemories()
      } catch (error) {
        if (error !== 'cancel') {
          ElMessage.error('删除记忆失败')
        }
      }
    }
    
    const loadUsers = async () => {
      try {
        const response = await userAPI.listUsers()
        users.value = response.data.users || []
        
        const currentUser = await authAPI.getCurrentUser()
        currentUserId.value = currentUser.data.id
      } catch (error) {
        ElMessage.error('加载用户列表失败')
      }
    }
    
    const loadKBs = async () => {
      console.log('Admin loadKBs 被调用')
      try {
        const response = await kbAPI.listKBs()
        console.log('管理员知识库列表响应:', response.data)
        const kbs = response.data.knowledgebases || []
        
        // 保留完整的知识库对象，用于表格显示
        kbList.value = kbs.map(kb => {
          if (typeof kb === 'string') {
            return { kb_name: kb, kb_info: '' }
          } else if (kb && kb.kb_name) {
            return { kb_name: kb.kb_name, kb_info: kb.kb_info || '' }
          } else {
            return kb
          }
        })
        console.log('管理员处理后的知识库列表:', kbList.value)
      } catch (error) {
        console.error('管理员加载知识库列表失败:', error)
        ElMessage.error('加载知识库列表失败')
      }
    }
    
    const loadKBList = async () => {
      await loadKBs()
    }
    
    const loadFileList = async () => {
      if (!previewKB.value) return
      
      try {
        const response = await kbAPI.listFiles(previewKB.value)
        fileList.value = response.data || []
      } catch (error) {
        ElMessage.error('加载文件列表失败')
      }
    }
    
    const handlePreviewFile = async () => {
      if (!previewKB.value || !previewFile.value) {
        ElMessage.warning('请选择知识库和文件')
        return
      }
      
      try {
        const response = await kbAPI.previewFile(previewKB.value, previewFile.value)
        filePreview.value = response.data.preview || '文件内容为空'
      } catch (error) {
        ElMessage.error('预览文件失败')
      }
    }
    
    const handleDeleteFile = async () => {
      if (!previewKB.value || !previewFile.value) {
        ElMessage.warning('请选择知识库和文件')
        return
      }
      
      try {
        await ElMessageBox.confirm('确定要删除该文件吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await kbAPI.deleteFile(previewKB.value, previewFile.value)
        ElMessage.success('文件删除成功')
        loadFileList()
      } catch (error) {
        if (error !== 'cancel') {
          ElMessage.error('删除文件失败')
        }
      }
    }
    
    const handleDeleteUser = async (userId) => {
      try {
        await ElMessageBox.confirm('确定要删除该用户吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await userAPI.deleteUser(userId)
        ElMessage.success('用户删除成功')
        loadUsers()
      } catch (error) {
        if (error !== 'cancel') {
          ElMessage.error('删除用户失败')
        }
      }
    }
    
    const showUpdateRoleDialog = (user) => {
      updateRoleForm.userId = user.id
      updateRoleForm.newRole = user.role
      updateRoleDialogVisible.value = true
    }
    
    const handleUpdateRole = async () => {
      try {
        await userAPI.updateUserRole(updateRoleForm.userId, updateRoleForm.newRole)
        ElMessage.success('角色更新成功')
        updateRoleDialogVisible.value = false
        loadUsers()
      } catch (error) {
        ElMessage.error('更新角色失败')
      }
    }
    
    const handleCreateKB = async () => {
      if (!kbFormRef.value) return
      
      await kbFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          await kbAPI.createKB(kbForm.kbName, kbForm.kbInfo)
          ElMessage.success('知识库创建成功')
          kbForm.kbName = ''
          kbForm.kbInfo = ''
          loadKBs()
        } catch (error) {
          ElMessage.error('创建知识库失败')
        }
      })
    }
    
    const handleDeleteKB = async () => {
      if (!kbForm.kbName) {
        ElMessage.warning('请输入要删除的知识库名称')
        return
      }
      
      try {
        await ElMessageBox.confirm('确定要删除该知识库吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await kbAPI.deleteKB(kbForm.kbName)
        ElMessage.success('知识库删除成功')
        kbForm.kbName = ''
        loadKBs()
      } catch (error) {
        if (error !== 'cancel') {
          ElMessage.error('删除知识库失败')
        }
      }
    }
    
    const handleUpload = async () => {
      if (!uploadForm.kbName) {
        ElMessage.warning('请选择知识库')
        return
      }
      
      if (uploadForm.files.length === 0) {
        ElMessage.warning('请选择文件')
        return
      }
      
      uploadLoading.value = true
      try {
        await kbAPI.uploadDocs(
          uploadForm.kbName,
          uploadForm.files.map(f => f.raw),
          uploadForm.chunkSize,
          uploadForm.chunkOverlap
        )
        ElMessage.success('上传成功')
        uploadForm.files = []
      } catch (error) {
        ElMessage.error('上传失败')
      } finally {
        uploadLoading.value = false
      }
    }
    
    const handleShowGraph = async () => {
      if (!graphKB.value) {
        ElMessage.warning('请选择知识库')
        return
      }
      
      try {
        const response = await fetch(`/api/knowledgebase/get_graph_image?kb_name=${graphKB.value}`)
        const blob = await response.blob()
        
        if (response.ok && blob.type.startsWith('image/')) {
          graphImage.value = URL.createObjectURL(blob)
          graphMessage.value = '✅ 图谱加载成功'
          graphMessageType.value = 'success'
        } else {
          const text = await blob.text()
          graphMessage.value = `❌ 加载失败: ${text.substring(0, 100)}`
          graphMessageType.value = 'error'
        }
      } catch (error) {
        graphMessage.value = `❌ 请求错误: ${error.message}`
        graphMessageType.value = 'error'
      }
    }
    
    const handleRefreshStats = async () => {
      try {
        const response = await kbAPI.getStats()
        
        if (response.data.success) {
          statsData.value = response.data.stats
          statsMessage.value = '✅ 统计数据加载成功'
          statsMessageType.value = 'success'
        } else {
          statsMessage.value = '❌ 加载统计数据失败'
          statsMessageType.value = 'error'
        }
      } catch (error) {
        statsMessage.value = `❌ 请求错误: ${error.message}`
        statsMessageType.value = 'error'
      }
    }
    
    const handleAddModel = async () => {
      if (!newModelName.value.trim()) {
        ElMessage.warning('请输入模型名称')
        return
      }

      try {
        const result = await configAPI.addModel(newModelName.value.trim())
        if (result.success) {
          ElMessage.success(result.message)
          await loadModels()
          newModelName.value = ''
        } else {
          ElMessage.error(result.message)
        }
      } catch (error) {
        ElMessage.error('添加模型失败：' + error.message)
      }
    }

    const handleDeleteModel = async (modelName) => {
      try {
        const result = await configAPI.deleteModel(modelName)
        if (result.success) {
          ElMessage.success(result.message)
          await loadModels()
        } else {
          ElMessage.error(result.message)
        }
      } catch (error) {
        ElMessage.error('删除模型失败：' + error.message)
      }
    }
    
    const handleAddApiKey = () => {
      if (!newApiKeyForm.name.trim() || !newApiKeyForm.key.trim()) {
        ElMessage.warning('请填写完整的API信息')
        return
      }
      
      apiKeys.value.push({
        name: newApiKeyForm.name,
        key: newApiKeyForm.key,
        baseUrl: newApiKeyForm.baseUrl
      })
      
      resetApiKeyForm()
      ElMessage.success('API Key添加成功')
    }
    
    const handleDeleteApiKey = (apiKey) => {
      const index = apiKeys.value.findIndex(k => k.name === apiKey.name)
      if (index > -1) {
        apiKeys.value.splice(index, 1)
        ElMessage.success('API Key删除成功')
      }
    }
    
    const resetApiKeyForm = () => {
      newApiKeyForm.name = ''
      newApiKeyForm.key = ''
      newApiKeyForm.baseUrl = ''
    }
    
    const maskApiKey = (key) => {
      if (!key) return ''
      return key.substring(0, 8) + '****'
    }
    
    const handleTabSelect = (index) => {
      activeTab.value = index
      console.log('切换到标签页:', index)
      
      if (index === 'users') {
        loadUsers()
      } else if (index === 'knowledge') {
        loadKBs()
      } else if (index === 'preview') {
        loadKBs()
      } else if (index === 'graph') {
        loadKBs()
      } else if (index === 'monitor') {
        handleRefreshStats()
      } else if (index === 'memory') {
        loadUsers()
      } else if (index === 'finetune') {
        console.log('加载微调页面')
        loadLoraModels()
      } else if (index === 'config') {
        console.log('加载配置页面，当前模型数量:', models.value.length)
        console.log('当前模型列表:', models.value)
      }
    }
    
    const loadConfig = () => {
      
    }
    
    const handleLogout = async () => {
      try {
        await ElMessageBox.confirm('确定要登出吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await authAPI.logout()
        localStorage.removeItem('session_id')
        localStorage.removeItem('user_role')
        localStorage.removeItem('username')
        
        ElMessage.success('已登出')
        router.push('/login')
      } catch (error) {
        if (error !== 'cancel') {
          console.error('登出失败:', error)
        }
      }
    }
    
    const handleStartFinetune = async () => {
      if (!finetuneForm.kbName || !finetuneForm.modelName) {
        ElMessage.warning('请填写完整信息')
        return
      }
      
      training.value = true
      try {
        const formData = new FormData()
        formData.append('kbName', finetuneForm.kbName)
        formData.append('modelName', finetuneForm.modelName)
        formData.append('epochs', finetuneForm.epochs)
        formData.append('learningRate', finetuneForm.learningRate)
        formData.append('loraR', finetuneForm.loraR)
        formData.append('loraAlpha', finetuneForm.loraAlpha)
        formData.append('loraDropout', finetuneForm.loraDropout)
        
        const response = await fetch('/api/finetune/lora/start', {
          method: 'POST',
          body: formData
        })
        
        const result = await response.json()
        ElMessage.success('LoRA微调任务已提交，预计30-60分钟完成')
        await loadLoraModels()
        
        // 启动自动刷新
        startAutoRefresh()
      } catch (error) {
        ElMessage.error('LoRA微调失败：' + error.message)
      } finally {
        training.value = false
      }
    }
    
    const startAutoRefresh = () => {
      // 清除之前的定时器
      if (refreshTimer) {
        clearInterval(refreshTimer)
      }
      
      // 每10秒刷新一次模型列表
      refreshTimer = setInterval(() => {
        loadLoraModels()
      }, 10000)
    }
    
    const stopAutoRefresh = () => {
      if (refreshTimer) {
        clearInterval(refreshTimer)
        refreshTimer = null
      }
      loadModels()
    }
    
    const handleActivateLoraModel = async (model) => {
      try {
        const formData = new FormData()
        formData.append('model_id', model.id)
        
        await fetch('/api/finetune/lora/set_active', {
          method: 'POST',
          body: formData
        })
        
        ElMessage.success(`已激活模型：${model.display_name}`)
        await loadLoraModels()
        await loadModels()
      } catch (error) {
        ElMessage.error('模型激活失败：' + error.message)
      }
    }
    
    const handleDeleteLoraModel = async (model) => {
      try {
        await ElMessageBox.confirm('确定要删除该LoRA模型吗？', '提示', {
          confirmButtonText: '确定',
          cancelButtonText: '取消',
          type: 'warning'
        })
        
        await fetch(`/api/finetune/lora/delete/${model.id}`, {
          method: 'DELETE'
        })
        
        ElMessage.success('LoRA模型删除成功')
        await loadLoraModels()
        await loadModels()
      } catch (error) {
        if (error !== 'cancel') {
          ElMessage.error('删除失败：' + error.message)
        }
      }
    }
    
    const loadLoraModels = async () => {
      try {
        const response = await fetch('/api/finetune/lora/list')
        const result = await response.json()
        loraModels.value = result.models || []
        
        // 检查是否所有训练都已完成
        const trainingModels = loraModels.value.filter(m => m.status === 'training')
        if (trainingModels.length === 0) {
          stopAutoRefresh()
        }
      } catch (error) {
        ElMessage.error('加载LoRA模型失败：' + error.message)
      }
    }
    
    onMounted(() => {
      loadUsers()
      loadKBs()
      loadLoraModels()
      loadModels()
    })

    const loadModels = async () => {
      try {
        const response = await configAPI.getAvailableModels()
        if (response && response.models) {
          models.value = response.models
        }
      } catch (error) {
        console.error('加载模型列表失败:', error)
      }
    }

    return {
      username,
      activeTab,
      currentUserId,
      users,
      kbList,
      fileList,
      kbFormRef,
      kbForm,
      kbRules,
      uploadForm,
      uploadLoading,
      updateRoleDialogVisible,
      updateRoleForm,
      previewKB,
      previewFile,
      filePreview,
      graphKB,
      graphImage,
      graphMessage,
      graphMessageType,
      statsData,
      statsMessage,
      statsMessageType,
      configTab,
      models,
      newModelName,
      apiKeys,
      newApiKeyForm,
      maskApiKey,
      loadUsers,
      loadKBs,
      loadKBList,
      loadFileList,
      handlePreviewFile,
      handleDeleteFile,
      handleDeleteUser,
      showUpdateRoleDialog,
      handleUpdateRole,
      handleCreateKB,
      handleDeleteKB,
      handleUpload,
      handleShowGraph,
      handleRefreshStats,
      handleAddModel,
      handleDeleteModel,
      handleAddApiKey,
      handleDeleteApiKey,
      resetApiKeyForm,
      handleTabSelect,
      handleLogout,
      allMemories,
      selectedUsername,
      userMemories,
      loadAllMemories,
      loadUserMemories,
      handleDeleteMemoryAdmin,
      finetuneTab,
      loraModels,
      finetuneForm,
      training,
      trainingProgress,
      handleStartFinetune,
      handleDeleteLoraModel,
      handleActivateLoraModel,
      startAutoRefresh,
      stopAutoRefresh
    }
  }
}
</script>

<style scoped>
.admin-dashboard {
  min-height: 100vh;
  background: #f5f7fa;
  font-size: 16px;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 0;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 70px;
  padding: 0 30px;
}

.header-content h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 500;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 20px;
}

.user-info span {
  font-size: 16px;
}

.sidebar {
  background: white;
  box-shadow: 2px 0 8px rgba(0, 0, 0, 0.1);
}

.sidebar-menu {
  border: none;
  height: 100%;
}

.el-main {
  padding: 30px;
  font-size: 16px;
}

.tab-content {
  max-width: 1600px;
  margin: 0 auto;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 20px;
  font-weight: bold;
  color: #333;
}

.el-card {
  margin-bottom: 30px;
}

.el-divider {
  margin: 30px 0;
}

h3 {
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 15px;
  color: #333;
}

.preview-content {
  margin-top: 20px;
}

.preview-content h3 {
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 15px;
  color: #333;
}

.graph-content {
  margin-top: 20px;
  text-align: center;
}

.graph-placeholder {
  margin-top: 60px;
}

.stats-container {
  margin-top: 20px;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 30px;
  border-radius: 12px;
  text-align: center;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
  margin-bottom: 20px;
}

.stat-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  margin-bottom: 5px;
}

.stat-label {
  font-size: 16px;
  opacity: 0.9;
}

.config-section {
  padding: 20px 0;
}

.config-section h3 {
  font-size: 18px;
  font-weight: bold;
  margin-bottom: 15px;
  color: #333;
}

.el-form-item__label {
  font-size: 16px;
  font-weight: 500;
}

.el-select,
.el-input,
.el-input-number {
  font-size: 16px;
}

.el-button {
  font-size: 16px;
  padding: 12px 24px;
}

.el-table {
  font-size: 16px;
}

.el-table th,
.el-table td {
  padding: 12px;
}

.el-alert {
  font-size: 16px;
  padding: 16px;
}

.el-empty {
  font-size: 16px;
  padding: 40px;
}
</style>