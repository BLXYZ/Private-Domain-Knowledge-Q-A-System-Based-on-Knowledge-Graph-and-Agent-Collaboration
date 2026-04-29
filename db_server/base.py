import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Boolean, Enum, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import enum
# 导入 URI 和 目录路径
from configs.setting import SOLALCHEMY_DATABASE_URI, SOLALCHEMY_DATABASE

# 1. 动态创建数据库目录 (使用配置文件里的路径)
if "sqlite" in SOLALCHEMY_DATABASE_URI:
    # 只有 SQLite 需要本地文件目录，MySQL 不需要
    # 这里的 SOLALCHEMY_DATABASE 对应 configs/setting.py 里的 "./db_server/data/"
    os.makedirs(SOLALCHEMY_DATABASE, exist_ok=True)

# 2. 创建数据库引擎
# check_same_thread=False 是 SQLite 在多线程环境下的必要参数
engine = create_engine(
    SOLALCHEMY_DATABASE_URI, 
    echo=False,
    connect_args={"check_same_thread": False} if "sqlite" in SOLALCHEMY_DATABASE_URI else {}
)

# 声明基类
Base = declarative_base()

# --------------------------
# 知识库表
# --------------------------
class KnowledgeBases(Base):
    __tablename__ = "knowledge_bases"
    id = Column(Integer, primary_key=True, autoincrement=True, comment="知识ID")
    kb_name = Column(String(50), comment="知识名称")
    kb_info = Column(String(150), comment="知识库简介")

    def __repr__(self):
        return f"KnowledgeBases(id={self.id}, kb_name='{self.kb_name}', kb_info='{self.kb_info}')"

# --------------------------
# 文件信息表
# --------------------------
class KBFiles(Base):
    __tablename__ = "kb_files"
    id = Column(Integer, primary_key=True, autoincrement=True, comment="文件ID")
    kb_name = Column(String(50), comment="所属知识库名称")
    file_name = Column(String(200), comment="文件名")
    file_path = Column(String(500), comment="文件路径")
    file_size = Column(Integer, comment="文件大小，单位字节")
    # 【修正】使用 lambda 确保时间是实时的
    upload_time = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"), comment="上传时间")

    def __repr__(self):
        return f"KBFiles(id={self.id}, kb_name='{self.kb_name}', file_name='{self.file_name}')"

class ChatHistory(Base):
    __tablename__ = "chat_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), index=True, comment="用户名")
    session_id = Column(String(100), index=True)
    role = Column(String(20))
    content = Column(String(4000))
    timestamp = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

class LongTermMemory(Base):
    __tablename__ = "long_term_memory"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), index=True, comment="用户名")
    memory = Column(String(4000))
    timestamp = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    def __repr__(self):
        return f"LongTermMemory(id={self.id}, username='{self.username}', memory='{self.memory[:50]}...')"

class UserRole(enum.Enum):
    USER = "user"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True, comment="用户ID")
    username = Column(String(50), unique=True, nullable=False, comment="用户名")
    password_hash = Column(String(255), nullable=False, comment="密码哈希")
    password_plain = Column(String(255), nullable=True, comment="明文密码（管理员可查看）")
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False, comment="用户角色")
    is_active = Column(Boolean, default=True, comment="是否激活")
    created_at = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"), comment="创建时间")

    def __repr__(self):
        return f"User(id={self.id}, username='{self.username}', role='{self.role.value}')"

class UserSession(Base):
    __tablename__ = "sessions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    user_id = Column(Integer, nullable=False)
    username = Column(String(50), nullable=False)
    role = Column(String(20), nullable=False)
    created_at = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    expires_at = Column(String(50), nullable=False)

    def __repr__(self):
        return f"UserSession(id={self.id}, session_id='{self.session_id}', user_id={self.user_id})"

class FinetuneStatus(enum.Enum):
    TRAINING = "training"
    READY = "ready"
    FAILED = "failed"

class LoraModel(Base):
    __tablename__ = "lora_models"
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), unique=True, nullable=False, comment="LoRA模型名称")
    display_name = Column(String(150), nullable=False, comment="显示名称")
    base_model = Column(String(100), nullable=False, comment="基础模型")
    lora_path = Column(String(200), nullable=False, comment="LoRA适配器路径")
    kb_name = Column(String(50), nullable=False, comment="关联知识库")
    version = Column(String(20), nullable=False, comment="版本号")
    status = Column(Enum(FinetuneStatus), default=FinetuneStatus.TRAINING, comment="状态")
    lora_r = Column(Integer, nullable=False, default=8, comment="LoRA秩")
    lora_alpha = Column(Integer, nullable=False, default=16, comment="LoRA alpha")
    lora_dropout = Column(Float, nullable=False, default=0.05, comment="LoRA dropout")
    target_modules = Column(String(200), nullable=False, default="q_proj,v_proj,k_proj,o_proj", comment="目标模块")
    created_at = Column(String(50), default=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"), comment="创建时间")
    is_active = Column(Boolean, default=False, comment="是否为当前激活模型")
    training_progress = Column(String(500), comment="训练进度")

    def __repr__(self):
        return f"LoraModel(id={self.id}, model_name='{self.model_name}', kb_name='{self.kb_name}')"

# --------------------------
# 创建表 & 会话管理
# --------------------------
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
session = Session()

def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()