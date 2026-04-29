import os

# ==============================
# 核心敏感信息 (直接写在这里)
# ==============================
# 你的 SiliconFlow Key
api_key = "sk-talrfpdubittuoctscpxqyuhotkkqgcmuxrxxlmmhkqpzlxd" 
base_url = "https://api.siliconflow.cn/v1"

# ==============================
# 数据库配置
# ==============================
# 直接定义数据库连接字符串
SOLALCHEMY_DATABASE_URI = 'sqlite:///db_server/data/info.db'

# 旧变量保留以免报错（如果其他地方用了）
SOLALCHEMY_DATABASE = "./db_server/data/"

# ==============================
# 路径配置 (保持不变)
# ==============================
KB_DIR = './knowledgebases'
FILE_STORAGE_DIR = './data'
TEMP_FILE_STORAGE_DIR = './temp/data'
MEDIA_DIR = './temp/medias'

# ==============================
# 模型配置 (保持不变)
# ==============================
embedding_model_path = './models/AI-ModelScope/bge-large-zh-v1___5'
chat_model_name = 'Qwen/Qwen2.5-7B-Instruct'

AVAILABLE_MODELS = ['Qwen/Qwen2.5-7B-Instruct', 'Qwen/Qwen2.5-72B-Instruct', 'Qwen/Qwen3.5-4B', 'zai-org/GLM-4.6']

TIME_OUT = 60