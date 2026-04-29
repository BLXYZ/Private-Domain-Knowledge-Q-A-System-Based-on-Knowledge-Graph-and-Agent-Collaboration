#!/usr/bin/env python3
"""
模型下载脚本
使用 ModelScope 下载基础模型到本地缓存目录
"""

cache_dir = "./models/cache"

#模型下载 - 使用更小的模型
from modelscope import snapshot_download
model_dir = snapshot_download('Qwen/Qwen2.5-0.5B-Instruct', cache_dir=cache_dir)


print(122222222222222222222)