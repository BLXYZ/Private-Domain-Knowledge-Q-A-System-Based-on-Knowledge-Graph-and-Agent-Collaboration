# Vue 前端项目

基于 Vue 3 + Element Plus 的知识图谱与智能体协同问答系统前端

## 功能特性

### 登录页面 (/login)
- 用户登录（支持普通用户和管理员）
- 普通用户注册
- 登录类型选择
- 自动跳转到对应界面

### 普通用户界面 (/user)
- 智能问答功能
- 知识库选择
- 对话历史记录
- 参考来源显示

### 管理员界面 (/admin)
- 用户管理（查看、修改角色、删除）
- 会话管理（查看在线状态、强制登出）
- 知识库管理（创建、删除、上传文档）

## 安装依赖

```bash
cd frontend
npm install
```

## 运行开发服务器

```bash
npm run dev
```

前端将在 http://localhost:3000 启动

## 构建生产版本

```bash
npm run build
```

## 技术栈

- Vue 3
- Vue Router
- Element Plus
- Axios
- Vite

## API 代理

前端通过 Vite 代理将 `/api` 请求转发到后端 `http://127.0.0.1:8000`

## 注意事项

1. 确保后端服务已启动（app_server.py）
2. 前端默认端口为 3000，可在 vite.config.js 中修改
3. 登录信息存储在 localStorage 中