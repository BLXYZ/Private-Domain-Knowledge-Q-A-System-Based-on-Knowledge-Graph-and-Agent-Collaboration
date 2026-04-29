import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.request.use(config => {
  const sessionId = localStorage.getItem('session_id')
  if (sessionId) {
    config.headers['session-id'] = sessionId
  }
  return config
})

api.interceptors.response.use(
  response => response,
  error => {
    if (error.response && error.response.status === 401) {
      localStorage.removeItem('session_id')
      localStorage.removeItem('user_role')
      localStorage.removeItem('username')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  login: (username, password) => api.post('/user/login', { username, password }),
  logout: () => api.post('/user/logout'),
  register: (username, password) => api.post('/user/register_public', { username, password }),
  getCurrentUser: () => api.get('/user/me')
}

export const userAPI = {
  listUsers: () => api.get('/user/list'),
  updateUserRole: (userId, newRole) => api.post('/user/update_role', { user_id: userId, new_role: newRole }),
  deleteUser: (userId) => api.delete(`/user/delete/${userId}`),
  listSessions: () => api.get('/user/sessions'),
  forceLogoutUser: (userId) => api.post(`/user/force_logout_user/${userId}`)
}

export const kbAPI = {
  listKBs: () => api.get('/knowledgebase/list_kbs'),
  createKB: (kbName, kbInfo) => api.post('/knowledgebase/create_kb', { kb_name: kbName, kb_info: kbInfo }),
  deleteKB: (kbName) => api.delete('/knowledgebase/delete_kb', { params: { kb_name: kbName } }),
  listFiles: (kbName) => api.get(`/knowledgebase/list_files/${kbName}`),
  previewFile: (kbName, fileName) => api.get('/knowledgebase/preview_file/', { params: { kb_name: kbName, file_name: fileName } }),
  deleteFile: (kbName, fileName) => api.delete('/knowledgebase/delete_file', { params: { kb_name: kbName, file_name: fileName } }),
  uploadDocs: (kbName, files, chunkSize, chunkOverlap) => {
    const formData = new FormData()
    formData.append('kb_name', kbName)
    files.forEach(file => {
      formData.append('files', file)
    })
    formData.append('chunk_size', chunkSize)
    formData.append('chunk_overlap', chunkOverlap)
    return api.post('/knowledgebase/upload_docs', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
  },
  getStats: () => api.get('/knowledgebase/stats'),
  getGraphImage: (kbName) => api.get('/knowledgebase/get_graph_image', { params: { kb_name: kbName }, responseType: 'blob' })
}

export const chatAPI = {
  chat: async (kbName, query, config, files, onThinking, onAnswer) => {
    const sessionId = localStorage.getItem('session_id')
    const username = localStorage.getItem('username')
    const formData = new FormData()
    formData.append('query', query)
    formData.append('sys_prompt', config.sysPrompt || config.sys_prompt || "你是一个严格的知识库问答机器人")
    formData.append('history_len', config.historyLen || config.history_len || 1)
    formData.append('temperature', config.temperature || 0.01)
    formData.append('max_tokens', config.maxTokens || config.max_tokens || 2048)
    formData.append('model_name', config.model || 'gpt-3.5-turbo')
    formData.append('current_username', username || '')
    formData.append('session_id', sessionId || 'default_session')
    
    if (files && files.length > 0) {
      files.forEach(file => {
        formData.append('files', file)
      })
    }
    
    const response = await fetch('/api/chat/agent_chat', {
      method: 'POST',
      headers: {
        'session-id': sessionId
      },
      body: formData
    })
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }
    
    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    
    let fullAnswer = ''
    let fullThinking = ''
    
    console.log('开始读取流式响应...')
    
    while (true) {
      const { done, value } = await reader.read()
      if (done) {
        console.log('流式响应读取完成')
        break
      }
      
      const chunk = decoder.decode(value, { stream: true })
      console.log('收到数据块:', chunk)
      const lines = chunk.split('\n').filter(line => line.trim())
      
      for (const line of lines) {
        try {
          const data = JSON.parse(line)
          console.log('解析到的数据:', data)
          if (data.type === 'thinking' && data.content) {
            fullThinking += data.content
            if (onThinking) {
              console.log('调用 onThinking 回调，内容:', data.content)
              onThinking(data.content)
            }
          } else if (data.type === 'answer' && data.content) {
            fullAnswer += data.content
            if (onAnswer) {
              console.log('调用 onAnswer 回调，内容:', data.content)
              onAnswer(data.content)
            }
          }
        } catch (e) {
          console.error('解析响应失败:', e, '原始内容:', line)
        }
      }
    }
    
    return {
      data: {
        answer: fullAnswer,
        thinking: fullThinking
      }
    }
  },
  
  testAndAnalyze: async (kbName, query) => {
    const sessionId = localStorage.getItem('session_id')
    const response = await api.post('/eval/test_and_analyze', {
      kb_name: kbName,
      query: query
    }, {
      headers: {
        'session-id': sessionId
      }
    })
    return response.data
  },
  
  deleteMemory: (memoryId) => {
    const sessionId = localStorage.getItem('session_id')
    return api.delete(`/chat/delete_memory/${memoryId}`, {
      headers: {
        'session-id': sessionId
      }
    })
  },
  
  listMemories: () => {
    const sessionId = localStorage.getItem('session_id')
    return api.get('/chat/list_memories', {
      headers: {
        'session-id': sessionId
      }
    })
  },
  
  listAllMemories: () => {
    const sessionId = localStorage.getItem('session_id')
    return api.get('/chat/list_all_memories', {
      headers: {
        'session-id': sessionId
      }
    })
  },
  
  deleteMemoryAdmin: (memoryId) => {
    const sessionId = localStorage.getItem('session_id')
    return api.delete(`/chat/delete_memory_admin/${memoryId}`, {
      headers: {
        'session-id': sessionId
      }
    })
  }
}

// ====================== 这里只保留一个，修复完成！======================
export const configAPI = {
  getAvailableModels: async () => {
    try {
      const res = await api.get("/api/config/models");
      return res.data;
    } catch (error) {
      console.error("获取模型列表失败:", error);
      return { models: [] };
    }
  },
  addModel: async (modelName) => {
    try {
      const res = await api.post("/api/config/models", null, {
        params: { model_name: modelName }
      });
      return res.data;
    } catch (error) {
      console.error("添加模型失败:", error);
      return { success: false, message: error.response?.data?.message || error.message };
    }
  },
  deleteModel: async (modelName) => {
    try {
      const res = await api.delete("/api/config/models", {
        params: { model_name: modelName }
      });
      return res.data;
    } catch (error) {
      console.error("删除模型失败:", error);
      return { success: false, message: error.response?.data?.message || error.message };
    }
  }
};

export default api